# Victoria monitor

AI assistants: read AGENTS.md first.
Run: `cp env.example .env`, set DB_PASSWORD, then `docker compose up -d --build`. Open http://localhost:8000.
LAN access: set BIND to the host's LAN IP. There is no login, so never expose it to the internet.
Logs: `docker compose logs -f app`. Source health: `/api/health`. Resource use: `docker stats`.
Backup: `docker compose exec -T db pg_dump -U postgres --clean --if-exists vic > backup.sql`
Restore: `docker compose stop app; docker compose exec -T db psql -U postgres vic < backup.sql; docker compose start app`
Aircraft categories: add verified rows to aircraft.csv, then rebuild.

## Configuration (.env)
DB_PASSWORD: required, letters and numbers. BIND: address to listen on. OPENSKY_CLIENT_ID and OPENSKY_CLIENT_SECRET: optional, allow 60 s updates. STORE_AIRCRAFT_HISTORY: 1 saves positions.

## Not built yet
VicEmergency XML, DEECA ArcGIS services, station deduplication and pages, analytics, playback, incident filters, location search, flight trails, proximity analysis, WebSockets, schema migrations, React/TypeScript.
