import asyncio, csv, json, logging, os, time
from contextlib import asynccontextmanager
import asyncpg, httpx
from fastapi import FastAPI
from fastapi.responses import FileResponse

log = logging.getLogger("vic"); logging.basicConfig(level=logging.INFO)
logging.getLogger("httpx").setLevel(logging.WARNING)
FEED = "https://emergency.vic.gov.au/public/events-geojson.json"
GA = "https://services.ga.gov.au/gis/rest/services/Emergency_Management_Facilities/MapServer"
SKY = "https://opensky-network.org/api/states/all"
TOKEN = "https://auth.opensky-network.org/auth/realms/opensky-network/protocol/openid-connect/token"
BOX = dict(lamin=-39.2, lamax=-33.9, lomin=140.9, lomax=150.1)
CID, SECRET = os.getenv("OPENSKY_CLIENT_ID"), os.getenv("OPENSKY_CLIENT_SECRET")
KEEP_AIR = os.getenv("STORE_AIRCRAFT_HISTORY") == "1"
EVERY = {"incidents": 60, "stations": 604800, "aircraft": 60 if CID else 450}
SCHEMA = """
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE TABLE IF NOT EXISTS item(kind text, key text, source text, props jsonb, geom geometry(Geometry,4326),
  first_seen timestamptz DEFAULT now(), last_seen timestamptz DEFAULT now(), current boolean DEFAULT true,
  PRIMARY KEY(kind,key));
CREATE TABLE IF NOT EXISTS history(kind text, key text, observed timestamptz DEFAULT now(), props jsonb, geom geometry);
CREATE TABLE IF NOT EXISTS source(name text PRIMARY KEY, ok timestamptz, tried timestamptz, error text);
"""
db = None
try:
    KNOWN = {r["icao24"].lower(): r["category"] for r in csv.DictReader(open("aircraft.csv"))}
except FileNotFoundError:
    KNOWN = {}

async def incidents(c):
    r = await c.get(FEED); r.raise_for_status()
    for f in r.json()["features"]:
        p = f["properties"]
        p.get("cap", {}).pop("contact", None)  # staff email addresses
        p.pop("webBody", None)
        yield f"{p.get('sourceFeed')}:{p.get('sourceId')}", p.get("sourceOrg"), p, f.get("geometry")

async def stations(c):
    meta = (await c.get(GA, params={"f": "json"})).raise_for_status().json()
    for layer in meta["layers"]:
        if layer.get("subLayerIds"): continue
        offset = 0
        while True:
            d = (await c.get(f"{GA}/{layer['id']}/query", params=dict(
                where="1=1", outFields="*", f="geojson", outSR=4326, inSR=4326,
                geometry="140.9,-39.2,150.1,-33.9", geometryType="esriGeometryEnvelope",
                resultOffset=offset))).raise_for_status().json()
            if "error" in d: raise RuntimeError(d["error"])
            for f in d["features"]:
                a = {k.lower(): v for k, v in f["properties"].items()}
                state = next((str(v).upper() for k, v in a.items() if "state" in k and v), "")
                if state and state not in ("VIC", "VICTORIA"): continue
                find = lambda w: next((v for k, v in a.items() if w in k and v), None)
                props = dict(name=find("name"), address=find("address"), type=layer["name"], raw=a)
                yield f"{layer['id']}:{a.get('objectid', f.get('id'))}", "Geoscience Australia", props, f["geometry"]
            offset += len(d["features"])
            if not d["features"] or not (d.get("exceededTransferLimit") or d.get("properties", {}).get("exceededTransferLimit")): break

async def aircraft(c):
    head = {}
    if CID:
        t = (await c.post(TOKEN, data=dict(grant_type="client_credentials", client_id=CID, client_secret=SECRET))).raise_for_status()
        head = {"Authorization": "Bearer " + t.json()["access_token"]}
    d = (await c.get(SKY, params={**BOX, "extended": 1}, headers=head)).raise_for_status().json()
    for s in d.get("states") or []:
        if s[5] is None or s[6] is None: continue
        cat = KNOWN.get(s[0]) or ("Helicopter" if len(s) > 17 and s[17] == 8 else "Unknown")
        props = dict(icao24=s[0], callsign=(s[1] or "").strip(), altitude_m=s[7], on_ground=s[8], speed_ms=s[9],
                     heading=s[10], vertical_ms=s[11], last_contact=s[4], position_time=s[3], category=cat)
        yield s[0], "OpenSky", props, {"type": "Point", "coordinates": [s[5], s[6]]}

async def store(kind, rows):
    async with db.acquire() as con, con.transaction():
        await con.execute("UPDATE item SET current=false WHERE kind=$1", kind)
        for key, src, props, geom in rows:
            p, g = json.dumps(props, sort_keys=True), json.dumps(geom) if geom else None
            changed = await con.fetchval(
                "SELECT NOT EXISTS(SELECT 1 FROM item WHERE kind=$1 AND key=$2 AND props=$3::jsonb AND ST_AsGeoJSON(geom) IS NOT DISTINCT FROM ST_AsGeoJSON(ST_GeomFromGeoJSON($4::text)))", kind, key, p, g)
            await con.execute("""INSERT INTO item(kind,key,source,props,geom) VALUES($1,$2,$3,$4::jsonb,ST_GeomFromGeoJSON($5::text))
              ON CONFLICT(kind,key) DO UPDATE SET props=excluded.props, geom=excluded.geom, last_seen=now(), current=true""", kind, key, src, p, g)
            if changed and (kind == "incidents" or (kind == "aircraft" and KEEP_AIR)):
                await con.execute("INSERT INTO history(kind,key,props,geom) VALUES($1,$2,$3::jsonb,ST_GeomFromGeoJSON($4::text))", kind, key, p, g)

async def worker(kind, fetch):
    fails = 0
    async with httpx.AsyncClient(timeout=30, headers={"User-Agent": "vic-intel-homelab"}) as c:
        while True:
            try:
                await store(kind, [r async for r in fetch(c)])
                fails, err = 0, None
            except Exception as e:
                fails, err = fails + 1, f"{type(e).__name__}: {e}"[:300]
                log.warning("%s failed: %s", kind, err)
            await db.execute("""INSERT INTO source VALUES($1, CASE WHEN $2::text IS NULL THEN now() END, now(), $2)
              ON CONFLICT(name) DO UPDATE SET ok=COALESCE(excluded.ok,source.ok), tried=now(), error=$2""", kind, err)
            await asyncio.sleep(min(EVERY[kind] * 2 ** fails, max(3600, EVERY[kind])) if kind != "stations" or not fails else min(60 * 2 ** fails, 3600))

@asynccontextmanager
async def life(app):
    global db
    db = await asyncpg.create_pool(os.environ["DATABASE_URL"])
    await db.execute(SCHEMA)
    tasks = [asyncio.create_task(worker(k, f)) for k, f in [("incidents", incidents), ("stations", stations), ("aircraft", aircraft)]]
    yield
    for t in tasks: t.cancel()

app = FastAPI(lifespan=life)

@app.get("/")
def index(): return FileResponse("static/index.html")

@app.get("/api/items/{kind}")
async def items(kind: str):
    rows = await db.fetch("""SELECT key,source,props,first_seen,last_seen,ST_AsGeoJSON(geom) g FROM item
      WHERE kind=$1 AND current AND (kind<>'aircraft' OR last_seen > now() - interval '15 minutes')""", kind)
    return {"type": "FeatureCollection", "features": [{"type": "Feature", "geometry": json.loads(r["g"]) if r["g"] else None,
        "properties": {**json.loads(r["props"]), "data_source": r["source"], "first_seen": r["first_seen"].isoformat(),
                       "collected": r["last_seen"].isoformat()}} for r in rows]}

@app.get("/api/health")
async def health():
    rows = await db.fetch("SELECT * FROM source")
    return {r["name"]: {"last_success": r["ok"], "error": r["error"],
        "state": "unavailable" if not r["ok"] else "stale" if time.time() - r["ok"].timestamp() > EVERY[r["name"]] * 3 else
                 "failing" if r["error"] else "live"} for r in rows}
