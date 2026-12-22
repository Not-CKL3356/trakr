# Handoff notes for AI assistants. Read this and README.md before changing anything.

## Project
Self-hosted Victorian emergency and aviation monitor, to be deployed later on the owner's Proxmox (Dell T40).
Must run without the HPE server. Full spec: SPEC.md (ask the owner to add it if missing).

## Layout
app.py (FastAPI, three ingestion workers, PostGIS schema, API), static/index.html (MapLibre map),
compose.yaml, Dockerfile, aircraft.csv (verified aircraft categories only).

## State
Written by Claude. Only a Python syntax check has passed. The app and Docker build have never run.
The VicEmergency feed format was read from the live feed. Geoscience Australia and OpenSky code is from memory: verify it.

## Rules
- Never invent data, vehicle positions, availability or dispatch links. No radio interception, no scraping commercial trackers.
- Never say an integration works until it has been run against the real provider. Say what you ran.
- Never commit .env or credentials. No paid services without the owner's approval.
- An incident missing from the feed is not proof it was resolved.
- Do not store feed email addresses. Do not expose the app to the internet (no login).
- Do not rewrite the stack or restructure files unless the owner asks. One task per branch and pull request.
- Do not delete data volumes or touch Proxmox/Portainer without the owner's approval.

## Known problems
- If OpenSky fails, old aircraft positions stay on the map and look current. Stale ones must be marked or hidden.
- Station state filtering assumes a field name containing "state".
- No automated tests or schema migrations.

## Tasks, in order
1. Run `docker compose up -d --build`; fix startup errors.
2. Check all three sources in /api/health and compare record counts and fields with each provider.
3. Fix stale aircraft.
4. Add tests using saved sample responses.
5. Add incident filters, then the VicEmergency XML and DEECA ArcGIS sources.
6. Station deduplication, analytics, then the rest of "Not built yet" in README.md.
After each task, update State and Known problems above.
