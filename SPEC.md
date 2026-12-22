# Victorian Emergency & Aviation Intelligence Platform: Master Specification v1.0
Retyped from the owner's original, with lists condensed. If the two differ, the original wins.

Self-hosted emergency monitoring, aviation tracking and geospatial intelligence platform covering all of Victoria. It unifies public emergency incidents, station locations, aircraft tracking and history in one interactive dashboard. It is an independent public-information platform, not an official dispatch system, and must never present estimates as verified operational information.

## 1. Objectives
Initial release: live Victorian incidents; station directory; live aircraft tracking; helicopter and firefighting aircraft identification; map and incident visualisation; historical incident and aircraft data subject to source licensing; analytics and reporting; modular ingestion; infrastructure monitoring; a foundation for future integrations. Use only publicly accessible information. No integrations needing unavailable agency access, restricted databases or unapproved subscriptions.

## 2. Data sources
### 2.1 VicEmergency
- https://emergency.vic.gov.au/public/events-geojson.json (primary)
- https://data.emergency.vic.gov.au/Show?pageId=getIncidentXML
- https://emergency.vic.gov.au/public/osom-geojson.json (fire and rescue GeoJSON)
- https://emergency.vic.gov.au/about-this-site (reference)

Retrieve incidents and warnings; extract coordinates, descriptions, categories, status, severity and timestamps; map them; detect changes; preserve previous observations where permitted; distinguish active, resolved and unknown; handle missing or malformed data. Not every incident has a precise location or all attributes. Use source identifiers.

### 2.2 Emergency-service GIS (use these, do not hand-build a station database)
- https://emap.ffm.vic.gov.au/arcgis/rest/services/ems_services/MapServer
- https://maps.ffm.vic.gov.au/arcgis/rest/services/ext_incidents_public/MapServer
- https://emap.ffm.vic.gov.au/arcgis/rest/services/Incidents_all/FeatureServer
- https://services.ga.gov.au/gis/rest/services/Emergency_Management_Facilities/MapServer (ambulance, metropolitan fire, rural fire, SES, police and other facilities)

Import station locations; preserve original organisation and facility classifications; store coordinates and addresses; agency filtering; station pages; identify duplicates; record source; refresh periodically. Station locations are never vehicle locations. Support CFA, FRV, Ambulance Victoria, VICSES, Victoria Police and other emergency-management organisations where available.

### 2.3 Aircraft
OpenSky Network (https://opensky-network.org/, docs https://openskynetwork.github.io/opensky-api/), GET https://opensky-network.org/api/states/all with a Victorian bounding box. OAuth2 client credentials from environment; anonymous access with reduced limits if unset.
Extract ICAO24, callsign, position, altitude, ground speed, heading, vertical speed, timestamps and available metadata. Map and update aircraft; keep position history subject to licence; detect aircraft leaving coverage; distinguish stale from live.
Keep a local metadata database. Categories: helicopter, fixed-wing, firefighting, water bomber, police, ambulance, search and rescue, commercial, general aviation, unknown. Classify only from real metadata and reliable identification, never from proximity to an incident. Not every helicopter appears in ADS-B.
Future adapters: Flightradar24 official API and ADS-B Exchange API (licence and subscription required), local ADS-B receiver. No scraping of commercial trackers.

## 3. Incident intelligence
Unified database: internal ID, provider ID, agency, category, description, location, latitude/longitude, area, status, severity if supplied, first and last observed, source, update history.
Categories: bushfire, grassfire, structure fire, vehicle accident, flood, storm, hazardous materials, rescue, medical (only where publicly disclosed), other, unknown.
Filter by organisation, category, region, status, severity, date, area. Never invent missing information.

## 4. Station intelligence
Searchable directory: name, organisation, address, coordinates, facility type, source, last verified. Map markers, search, organisation filter, nearby incidents, information panels, clustering. A station existing does not mean vehicles are available, staffed or present. No availability indicators.

## 5. Aircraft intelligence
Records: ICAO24, callsign, registration and type where known, category, position, altitude, speed, heading, vertical speed, last received, provider, freshness.
Features: live map, search, type filters, helicopter and firefighting filters, information panels, permitted history, flight trails, activity statistics, incident proximity analysis. Proximity is labelled analytical association, not evidence of response.

## 6. Map
MapLibre GL JS or similar. All Victoria initially visible; zoom and pan; separate toggleable layers; clustering; incident, station and aircraft markers; warning polygons; fire boundaries where supplied; location search; popups; selection panels; geographic filtering. Rotate aircraft by heading. Interpolate only with enough valid data and never imply it is measured GPS. Distinct symbols per agency and aircraft type.

## 7. History
Answer: fires per region; busiest areas; frequency by type; monthly counts; aircraft observed; aircraft activity around an incident; warning status changes. Keep attribution and timestamps, follow provider licence and retention terms, and do not claim completeness for periods not collected.

## 8. Radio (future, disabled)
No interception of emergency radio, no bypassing encryption or obtaining restricted dispatch traffic. Victorian operational radio is not a public audio API. Only an optional module for properly authorised audio: ingestion, speech-to-text, voice activity detection, AI summaries, incident, location and unit identification, searchable transcripts, audio-to-incident links (candidates: Faster-Whisper, Silero VAD, Ollama, PostgreSQL). Disabled until a lawful source exists. No fake recordings or pretended access.

## 9. Vehicle tracking (future)
CFA, FRV, AV and SES vehicle GPS is not public. No simulated tracking. Prepare an interface for official AVL feeds, authorised systems, user-owned trackers and licensed sources. Show no moving vehicles until one is connected.

## 10. Analytics
Active incidents; by category, organisation and region; warning counts; aircraft observed, by category; helicopter sightings; aircraft activity by region; trends; source availability and freshness. Charts and maps. No response times without reliable dispatch and arrival timestamps.

## 11. Architecture
React, TypeScript, MapLibre GL JS, a charting library; Python FastAPI with REST and WebSockets; PostgreSQL with PostGIS; Python workers for scheduled polling, normalisation, deduplication and error handling; Docker Compose with persistent volumes, health checks, central logging and environment configuration. Each provider has an independent adapter. The frontend never calls data providers directly; data flows through the backend.

## 12. Homelab
Dell PowerEdge T40: app, database, backend, frontend, collection. HPE StoreVirtual 4330: possible history, backups, archives, extra processing. Do not hardcode IPs or assume the HPE is available; the T40 must run it alone. Provide Docker Compose, persistent volumes, backup and restore, database migrations, configuration docs, health and resource monitoring.

## 13. Reliability
Every record: source, source ID, source timestamp if supplied, collection timestamp, last successful update, freshness, confidence or verification where relevant. Distinguish live, recent, stale, historical, derived and unknown. If a provider fails: keep permitted records, show it unavailable, never substitute fabricated data, retry with exponential backoff, log. Respect rate limits.

## 14. Security and privacy
Secrets in environment or a secrets mechanism, never committed or sent to the frontend; validate input; restrict database access; authentication if exposed beyond the LAN; no operationally sensitive data; follow licences; collect no unnecessary personal information.

## 15. Future integrations (not in initial release)
Official vehicle GPS (unavailable publicly); dispatch assignments (restricted); radio transcription (no public feed); Flightradar24 and ADS-B Exchange (need access); local ADS-B receiver; authorised recordings; other states' feeds; official agency integrations (need permission). Empty interfaces where appropriate, never fake integrations.

## 16. Phases
1. Foundation: structure, database, backend, configuration, Docker, logging, health checks.
2. Emergency intelligence: VicEmergency GeoJSON and XML, public GIS incidents, database, history, warnings.
3. Facilities: CFA, FRV, ambulance, SES, police, searchable directory.
4. Aviation: OpenSky, state collection, metadata, classification, markers, permitted history.
5. Analytics: incident and aircraft statistics, geographic and time-series analysis, playback.
6. Hardening: recovery, rate limiting, validation, backups, performance tests, documentation.

## 17. Acceptance criteria
1. Runs locally in Docker. 2. Real incident data. 3. Real facility locations. 4. Aircraft positions from a working provider. 5. All three on an interactive map. 6. Independent layers. 7. Searchable incidents and stations. 8. Permitted history recorded. 9. Stale or unavailable data identified. 10. No fabricated vehicle or dispatch data. 11. Works without the HPE server. 12. Installation and backup documented.

## Final instruction
Build a real, working project, not placeholder screens. Prioritise ingestion, accurate geography, a reliable backend and a maintainable database. Choose a cohesive, polished design, not a generic admin template. Keep it modular. No paid services without approval. Do not claim an integration works until tested against the real provider.
