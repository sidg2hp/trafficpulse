# TrafficPulse

Block a bus lane, dispatch an ambulance and compare the same five minutes of demand under two signal policies. Replay a recorded experiment instantly, run a fresh one with SUMO, or inspect simulated lane alerts from a separate camera exercise.

[Watch the local demo](docs/walkthrough.mp4)

![Corridor view with traffic queues and two signal policies](docs/dashboard.png)

[Open the local dashboard](http://127.0.0.1:8010) · [Experiments and limitations](BENCHMARKS.md) · [Raw paired runs](data/report.json)

## Start locally

Use Linux x86-64, Python 3.12 and Node 22 with npm. The SUMO and netconvert binaries come from the Python wheel. The Python environment must provide python3-venv and pip. Run the following from the repository root.

```sh
make setup
make test
make run
```

With uv, the equivalent setup is `uv venv --python 3.12 && uv pip install -r requirements.txt && npm --prefix web ci && npm --prefix web run build`. The Python path used by Make includes the SUMO binaries. Local reviews default to SQLite. For PostgreSQL, set DB_PASSWORD to a random alphanumeric value and run `docker compose up --build`. Use a separate test database when running tests with DATABASE_URL. The Compose database is internal and retains review history in a volume. Run `docker compose down` to stop it.

## Five-minute walkthrough

1. Select **Compare** to inspect completed trips, queues and emergency travel. Return to **Corridor**. Scrub the timeline and switch between controllers at the same instant. Space toggles playback and arrow keys seek when the page has focus.
2. Start a **New simulation**. Change the seed and demand. Enable a lane obstruction and send an ambulance. The browser requests two real SUMO runs. The server accepts one experiment at a time. A second request receives a busy response and can load the saved recording or retry.
3. Test a sensor outage. Inspect the queue forecast and compare the traffic left at the cutoff. A shorter ambulance journey can come at the cost of fewer completed trips.
4. Open **Review** and enter a reason for the fictional event. Approve a readable example, then try the unreadable plate. The latter stays ineligible. Decisions expire after 24 hours and remain scoped to a random tab identifier. Use fictional notes only.
5. Run `BROWSER_PATH=/path/to/chromium npm --prefix web run test:e2e` with the app running. It exercises a live run, interrupted request, replay, review and mobile layout. The browser test uses a fresh session.

## How it works

| Component | Responsibility |
| --- | --- |
| React, TypeScript and Canvas | Animate the paired trajectories on a schematic map, show queues and forecasts, and capture human decisions. |
| FastAPI | Validate bounded inputs, reject concurrent jobs, serve the saved run and record review history. |
| SUMO and TraCI | Build a fictional corridor with four main signals, an eastbound bus lane between J2 and J3 and a northern bypass. Run the same arrival file under both policies. |
| Traffic controller | Limit greens to 12–44 seconds, insert 3 seconds of amber and 2 of all-red and revert to fixed timing on sensor loss. These are simulation parameters. |
| OpenCV | Track synthetic lane occupancy and decode fictional plates. A separate offline detector measures performance on Bengaluru images. |
| PostgreSQL or SQLite | Serialise decisions, reject conflicting final decisions and replay an identical retry without creating another notice. |

The eastbound obstruction is a stopped shuttle scheduled at second 60 until second 180. Its insertion can be delayed by traffic. The ambulance follows the bypass when a blockage is active and the last observation shows more than five vehicles queued. On approach it can request priority on the relevant axis. When a request disappears, the controller returns to balancing queues. There is no connection to physical signals, real traffic enforcement or payments. The simulator contains no pedestrian behaviour or coordination between multiple emergency vehicles.

## Interface

```sh
curl -fsS http://127.0.0.1:8010/api/run -H 'Content-Type: application/json' \
  -d '{"seed":73,"demand":105,"outage":true,"policy":"pressure"}' > /tmp/corridor.json
```

The [OpenAPI UI](http://127.0.0.1:8010/docs) describes HTTP fields. The WebSocket at `/api/live` accepts the same JSON, sends a running state, streams frames after computation and finishes with a summary. The browser uses HTTP. The included replay uses seed 42 and 100% demand. Inputs are capped at 160% and 300 simulation seconds. A saved run contains two-second frame samples and independently accumulated one-second metrics.

## Release checks and limits

The local tests cover deterministic repeats, lane permissions, signal clearance, queue accounting, concurrent decisions, missing clips, plate changes and multiple targets. Browser checks use a production build. Transaction tests also run against native PostgreSQL 16. The [detection study](BENCHMARKS.md) measures a sample of 24 real validation frames separately from the synthetic controller experiments. The proposed Pune count archive was unavailable. No measured Pune demand is included.

The Dockerfile and Render blueprint package a single worker. The web app and API share an origin. Use TLS at the edge, enforce request limits and set a dedicated PostgreSQL DATABASE_URL before retaining reviews. SQLite on a free ephemeral host resets when the instance restarts. An authenticated gateway is required for any private deployment. Demo UUIDs isolate sessions. They do not authenticate staff. Never submit personal or vehicle information.

Before release, verify the container build and CI, run a fresh experiment on the free host from cold start, record time and memory, compare its saved parameters and metrics against the local version and check that replay still works after rejecting a live request. Use `APP_URL=https://your-service.example node web/check-run.mjs` to compare the deployed replay and fresh SUMO response with the checked-in seed, version, policy metrics and forecasts. The command prints request times. A live host check remains required. Roll back by restoring the previous tested image with its matching data files and checking `/health` and the browser walkthrough.

## Container smoke test

On pushes and pull requests, GitHub Actions builds the Compose stack and runs the browser scenario against the application container and a disposable PostgreSQL instance. The application has a 512 MiB memory limit with swap disabled during the check. The job summary records elapsed time from Compose startup to the first healthy response and peak application memory from the container control group. The database and image build are outside that memory limit. Hosted service cold starts and CPU quotas require a separate measurement.
