# TrafficPulse

[Open Eastway](https://trafficpulse-92jk.onrender.com) · [Watch the 21-second tour](docs/walkthrough.mp4) · [Phone view](docs/mobile.png) · [Benchmark report](BENCHMARKS.md) · [CI](https://github.com/sidg2hp/trafficpulse/actions/workflows/check.yml)

**What does an ambulance gain when a bus lane closes, and who waits longer?** TrafficPulse runs the same five minutes of arrivals twice on a fictional four-junction corridor. Change the signals, follow the queues and compare the trips that finish before the clock stops. A separate review desk lets you decide whether a synthetic lane alert has enough evidence for a simulated notice.

![Eastway at 01:38, with the bus lane blocked and both policy traces visible](docs/dashboard.png)

The demo opens a saved SUMO run. **New simulation** runs SUMO again on the server. The free host can take about a minute to wake. If it is unavailable, the video and [recorded experiment](data/replay.json) work independently.

## Read the corridor

| Control | What to look for |
| --- | --- |
| **Play**, the time ruler or the queue graph | Pause at 01:38 in the default recording. Select **Bus priority** and **Fixed time** in turn. The counter compares the two queues at the same instant. |
| **J1–J4** in the queue list | Select a row to centre that junction. The direction is the green phase. Amber and red queue bars indicate more than 7 and more than 15 waiting vehicles respectively. |
| Map tools | Toggle queue heat or place names, drag to pan, zoom and use the crosshair to fit the corridor again. |
| **Event timeline** | Jump to the first observed stop, the ambulance dispatch or the end of the disruption. A scheduled blockage may begin late if the shuttle cannot enter. |
| **Forecast** | Inspect estimates five and fifteen minutes beyond the end of the run. The forecast origin stays at 05:00 when you scrub. |
| **Compare** | Check ambulance time against completed, unfinished and waiting-to-enter counts. Download the full run as JSON. |

With page focus, **Space** toggles playback and **← / →** seek five seconds. With reduced motion enabled, playback starts paused.

<details>
<summary>See the end-of-run comparison</summary>

![Completed and unfinished trips, travel times and policy differences](docs/comparison.png)

</details>

### Run a controlled experiment

1. Choose **New simulation**, seed 73, 105% demand and **Max pressure**. Leave the lane closure and ambulance enabled.
2. Run it once with sensors available. Download the results. Repeat with **Disable sensors** selected. The controller uses fixed timing during the outage from 02:00 to 03:00.
3. Compare the same metric and policy across the two downloads. Within each download the two policies share an arrival file. Across experiments hold the seed, demand and routing constant.

One worker accepts one experiment at a time. HTTP 429 means the worker is busy. Retry, or open **Replay** and explicitly load the saved run. Check the requested inputs against the recording before interpreting a replay.

### Review a lane alert

Open **Review** and compare EV-01 and EV-02. Give a reason to flag, reject or approve the evidence. An unreadable plate cannot be approved. Identical retries reuse the decision and conflicting final decisions are rejected. Reviews are scoped to a random tab identifier and expire after 24 hours. The hosted SQLite file can disappear sooner on sleep or restart.

Use fictional notes only. These clips come from a separate camera experiment. Decisions do not control the signal simulation, issue real fines or identify road users.

## Run locally

Use Linux x86-64, Python 3.12 with venv and pip, Node 22, npm and Make. The Python wheels supply SUMO and netconvert. From the repository root run the following.

```sh
make setup
make test
make run
```

Open [the dashboard](http://127.0.0.1:8010) or [interactive API docs](http://127.0.0.1:8010/docs). For a web-only change run `npm --prefix web run build` and reload. Local reviews use `cases.sqlite` by default.

For a containerised application with PostgreSQL 16, export a fresh alphanumeric `DB_PASSWORD` and run `docker compose up --build` instead. The database is internal. `docker compose down` retains the named volume. Use a disposable database for tests.

## Request an experiment

```sh
curl -fsS http://127.0.0.1:8010/api/run \
  -H 'Content-Type: application/json' \
  -d '{"seed":73,"demand":105,"outage":true,"policy":"pressure"}' \
  > /tmp/corridor.json
```

| Field | Default | Accepted values |
| --- | --- | --- |
| seed | 42 | Integer 1–9999 |
| demand | 100 | Integer 40–160, expressed as a percentage |
| policy | priority | priority or pressure, always paired with fixed time |
| routing | adaptive | adaptive or fixed |
| incident, ambulance | true | Independent booleans |
| outage | false | Boolean |

The HTTP response includes the configuration, experiment ID, SUMO version and both runs. Frames sample trajectories every two seconds. Metrics use one-second observations. The optional WebSocket at `/api/live` accepts the same JSON and announces a running state. It sends frames **after** computation, then a summary. The browser uses HTTP.

## Implementation map

| Layer | Code and design decisions |
| --- | --- |
| React, TypeScript, Canvas | [Dashboard](web/src/App.tsx) and [map](web/src/Map.tsx) interpolate vehicle positions between sampled frames. Street geometry and icons are schematic. |
| FastAPI | [Routes and review transactions](pulse/api.py) validate input, limit concurrency and serve the recording and review history. |
| SUMO | [Network](pulse/network.py), [arrivals](pulse/demand.py) and [engine](pulse/engine.py) build a 1 km corridor, eastbound bus lane between J2 and J3 and northern bypass. The image compiles the network once and runs libsumo in process. |
| Signals | [Controller](pulse/controller.py) bounds adaptive greens to 12–44 seconds with 3 seconds of amber and 2 of all-red. Adaptive emergency routing uses the bypass during a blockage when the last queue exceeds five. |
| Forecast and vision | [Forecast](pulse/forecast.py) estimates queues. [OpenCV tracking](pulse/vision.py) evaluates lane occupancy and synthetic plates. The [Bengaluru study](pulse/bmd.py) evaluates a separate detector. |

## Evidence and limitations

In [24 paired comparisons](data/report.json), eight demand seeds were tested under three policy and route combinations. With adaptive routing, bus priority reduced ambulance travel by **20.50 seconds** on average relative to fixed time, with **5.38 fewer completed trips** per five minutes. The [study](BENCHMARKS.md) gives paired uncertainty intervals, forecast errors, definitions and the 24-frame Bengaluru detection check. These synthetic arrivals are uncalibrated. No Pune count data, pedestrian dynamics or multi-ambulance coordination are included.

Run `make report` to regenerate both the tracked report and default replay. Review the resulting diff before committing. To verify a running server and browser, use a Chromium executable in a second terminal.

```sh
APP_URL=http://127.0.0.1:8010 node web/check-run.mjs
BROWSER_PATH=/path/to/chromium npm --prefix web run test:e2e
```

[Tests](tests) cover determinism, lane permissions, clearance, queue accounting and concurrent decisions. [Browser checks](web/smoke.mjs) include interrupted runs, explicit replay, map toggles, review and mobile width. CI also exercises Compose with PostgreSQL and a 512 MiB application limit.

## Hosting and recovery

[Render](render.yaml) runs one Docker worker in Singapore with manual deploys. The first image exceeded 512 MiB. After switching to in-process simulation, four warm seed-42 requests matched the recording in 6.845–8.092 seconds on 29 December 2026. In a concurrency check one experiment completed and the other returned 429. These are short observations, not a service guarantee.

For persistent reviews supply a dedicated PostgreSQL `DATABASE_URL`. Otherwise `DB_PATH` selects SQLite. Terminate TLS at the edge and add authentication before any private use. Tab identifiers provide separation only. After deployment check `/health`, run the replay comparison against the hosted URL and repeat the walkthrough. Roll back the image and its matching data files together. [Free hosting limits](https://render.com/docs/free) include idle sleep and ephemeral local files.
