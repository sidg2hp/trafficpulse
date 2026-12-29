import { useState, useRef, useEffect, ReactNode } from "react";
import { createRoot } from "react-dom/client";
import {
  Ambulance,
  TriangleAlert,
  Map as MapIcon,
  RadioTower,
  ScanLine,
  ChartNoAxesCombined,
  ListRestart,
  Plus,
  X,
  Play,
  Pause,
  SkipBack,
  Activity,
  ChevronsRight,
  Clock3,
  ChevronRight,
  CheckCircle2,
  SlidersHorizontal,
  Download,
} from "lucide-react";
import {
  clock,
  Config,
  Result,
  Run,
  defaults,
  request,
  frameIndex,
  policies,
  total,
} from "./model";
import { MapView } from "./Map";
import { Review } from "./Review";
import "@fontsource-variable/public-sans/index.css";
import "@fontsource-variable/manrope/index.css";
import "./style.css";

function Modal({
  children,
  close,
}: {
  children: ReactNode;
  close: () => void;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    ref.current?.showModal();
  }, []);
  return (
    <dialog aria-label="Simulation settings" ref={ref} onCancel={close}>
      <button className="close" title="Close" onClick={close}>
        <X />
      </button>
      {children}
    </dialog>
  );
}
function configure(c: Config) {
  return [
    policies[c.policy],
    c.demand + "% demand",
    "Seed " + c.seed,
    c.incident ? "Lane blocked" : "No incident",
    c.ambulance ? "Ambulance · " + c.routing : "No ambulance",
    c.outage ? "Sensor outage" : "Sensors online",
  ].join(" / ");
}
function Setup({
  config,
  setConfig,
  submit,
  busy,
}: {
  config: Config;
  setConfig: (c: Config) => void;
  submit: () => void;
  busy: boolean;
}) {
  const toggle = (
    key: "incident" | "ambulance" | "outage",
    label: string,
    desc: string,
  ) => (
    <label className="option">
      <span>
        {label}
        <small>{desc}</small>
      </span>
      <input
        type="checkbox"
        checked={config[key]}
        onChange={(e) => setConfig({ ...config, [key]: e.target.checked })}
      />
    </label>
  );
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        submit();
      }}
    >
      <h2>New simulation</h2>
      <p>
        Test two signal plans against the same five minutes of arrivals on a
        fictional 1 km corridor.
      </p>
      <fieldset disabled={busy}>
        <label>
          Compare fixed time with
          <select
            value={config.policy}
            onChange={(e) => setConfig({ ...config, policy: e.target.value })}
          >
            <option value="priority">Bus priority</option>
            <option value="pressure">Max pressure</option>
          </select>
        </label>
        <div className="fields">
          <label>
            Traffic demand (%)
            <input
              type="number"
              min="40"
              max="160"
              required
              value={config.demand || ""}
              onChange={(e) =>
                setConfig({ ...config, demand: +e.target.value })
              }
            />
          </label>
          <label>
            Random seed
            <input
              type="number"
              min="1"
              max="9999"
              required
              value={config.seed || ""}
              onChange={(e) => setConfig({ ...config, seed: +e.target.value })}
            />
          </label>
        </div>
        {toggle(
          "incident",
          "Block the bus lane",
          "Eastbound from 01:00 to 03:00",
        )}
        {toggle(
          "outage",
          "Disable sensors",
          "Test fallback from 02:00 to 03:00",
        )}
        {toggle("ambulance", "Send an ambulance", "Dispatch at 01:20")}
        {config.ambulance && (
          <label>
            Emergency route
            <select
              value={config.routing}
              onChange={(e) =>
                setConfig({ ...config, routing: e.target.value })
              }
            >
              <option value="adaptive">Congestion-aware</option>
              <option value="fixed">Fixed</option>
            </select>
          </label>
        )}
        <button className="primary wide">
          <Play />
          {busy ? "Simulating both plans…" : "Run simulation"}
        </button>
      </fieldset>
    </form>
  );
}
function QueueChart({
  runs,
  index,
  time,
  seek,
}: {
  runs: Run[];
  index: number;
  time: number;
  seek: (t: number) => void;
}) {
  const active = runs[index],
    base = runs[1 - index];
  const max = Math.max(1, ...runs.flatMap((r) => r.frames.map(total)));
  const y = (n: number) => 85 - (80 * n) / max;
  const d = (run: Run) =>
    "M" + run.frames.map((f) => f.t + "," + y(total(f))).join(" L");
  const queue = total(active.frames[frameIndex(active, time)]);
  const difference = queue - total(base.frames[frameIndex(base, time)]);
  return (
    <section className="chart">
      <div className="row">
        <h3>
          <Activity />
          Queued vehicles
        </h3>
        <strong>{queue}</strong>
      </div>
      <small className="delta">
        {difference
          ? Math.abs(difference) +
            (difference > 0 ? " more" : " fewer") +
            " than "
          : "Level with "}
        {policies[base.policy].toLowerCase()} at {clock(time)}
      </small>
      <svg
        viewBox="0 0 300 90"
        aria-hidden
        onClick={(e) => {
          const rect = e.currentTarget.getBoundingClientRect();
          seek((300 * (e.clientX - rect.left)) / rect.width);
        }}
      >
        <defs>
          <linearGradient id="blue" x1="0" x2="0" y1="0" y2="1">
            <stop stopColor="#50e6bc" stopOpacity=".18" />
            <stop offset="1" stopColor="#50e6bc" stopOpacity=".02" />
          </linearGradient>
        </defs>
        {[5, 45, 85].map((v) => (
          <path
            key={v}
            d={"M0," + v + "H300"}
            stroke="#32465a"
            strokeDasharray="3 3"
          />
        ))}
        <path d={d(active) + " L300,85 H0Z"} fill="url(#blue)" />
        <path
          d={d(base)}
          fill="none"
          stroke="#ffb75e"
          strokeWidth="1.6"
          strokeDasharray="4 2"
        />
        <path
          d={d(active)}
          fill="none"
          stroke="#50e6bc"
          strokeWidth="2"
          strokeLinejoin="round"
        />
        <path d={"M" + time + " 0V85"} stroke="#d6fff4" strokeDasharray="2 2" />
        <circle
          cx={time}
          cy={y(queue)}
          r="4"
          fill="#50e6bc"
          stroke="white"
          strokeWidth="2"
        />
      </svg>
      <small className="row">
        {["00:00", "01:00", "02:00", "03:00", "04:00", "05:00"].map((v) => (
          <span key={v}>{v}</span>
        ))}
      </small>
      <div className="key">
        <i />
        {policies[active.policy]}
        <i />
        {policies[base.policy]}
      </div>
    </section>
  );
}
function Monitor({
  result,
  index,
  time,
  seek,
  focus,
  setFocus,
}: {
  result: Result;
  index: number;
  time: number;
  seek: (n: number) => void;
  focus: number;
  setFocus: (n: number) => void;
}) {
  const { config, runs } = result;
  const run = runs[index],
    frame = run.frames[frameIndex(run, time)];
  const [forecast, show] = useState(false);
  const firstStop = run.frames.find((f) =>
    f.vehicles.some((v) => v[0] === "blocked" && v[5] < 0.1),
  );
  const events: [boolean, number, string, ReactNode][] = [
    [
      !!firstStop,
      firstStop?.t ?? 60,
      "Bus lane blocked",
      <TriangleAlert color="#ffba60" />,
    ],
    [
      config.ambulance,
      80,
      "Ambulance dispatched",
      <Ambulance color="#ff7485" />,
    ],
    [config.outage, 120, "Sensors offline", <RadioTower />],
    [
      config.incident || config.outage,
      180,
      "Disruption ends",
      <CheckCircle2 color="#50e6bc" />,
    ],
  ];
  return (
    <aside>
      <QueueChart {...{ runs, index, time, seek }} />
      <section>
        <div className="row">
          <h3>Junction queues</h3>
          <div className="switch">
            {["Now", "Forecast"].map((v, i) => (
              <button
                key={v}
                aria-pressed={forecast === !!i}
                onClick={() => show(!!i)}
              >
                {v}
              </button>
            ))}
          </div>
        </div>
        <div className="junctions">
          {forecast && (
            <small className="row">
              <span>Vehicles</span>
              {run.forecast.map((f) => (
                <span key={f.minutes}>+{f.minutes} min</span>
              ))}
            </small>
          )}
          {frame.queues.map((q, i) => (
            <button
              key={i}
              className="junction"
              aria-pressed={focus === i}
              title={"Focus on junction " + (i + 1)}
              onClick={() => setFocus(focus === i ? -1 : i)}
            >
              <b>J{i + 1}</b>
              {forecast ? (
                run.forecast.map((f) => (
                  <span key={f.minutes}>{Number(f.queues[i].toFixed(1))}</span>
                ))
              ) : (
                <>
                  <small>
                    {frame.lights[i] === "EW"
                      ? "East–west"
                      : frame.lights[i] === "NS"
                        ? "North–south"
                        : "Clearing"}
                  </small>
                  <div className="meter">
                    <div
                      style={{
                        width: Math.min((q / 25) * 100, 100) + "%",
                        background:
                          q > 15 ? "#ff716b" : q > 7 ? "#ffbb55" : "#50e6bc",
                      }}
                    />
                  </div>
                  <strong>{q}</strong>
                </>
              )}
            </button>
          ))}
        </div>
        <small>
          {forecast
            ? "From 05:00 · " +
              run.forecast
                .map(
                  (f) =>
                    "+" +
                    f.minutes +
                    " min " +
                    (f.method === "tree" ? "regression tree" : "persistence"),
                )
                .join(" / ")
            : "Green direction and queue size at " + clock(time)}
        </small>
      </section>
      <section>
        <h3>
          <Clock3 />
          Event timeline
        </h3>
        {!events.some((e) => e[0]) && (
          <p>No disruptions or dispatches scheduled.</p>
        )}
        {events
          .filter((e) => e[0])
          .map(([, t, label, icon]) => (
            <button
              className="event"
              data-elapsed={time >= t}
              key={label}
              onClick={() => seek(t)}
            >
              {icon}
              {label}
              <small>{clock(t)}</small>
              <ChevronRight />
            </button>
          ))}
      </section>
    </aside>
  );
}
function Comparison({ result, back }: { result: Result; back: () => void }) {
  const [a, b] = result.runs;
  const rows: [string, Exclude<keyof Run["metrics"], "rerouted">, boolean?][] =
    [
      ["Bus delay", "busDelay", true],
      ["Side-street wait · p95", "wait95", true],
      ["Mean delay", "meanDelay", true],
      ["Ambulance time", "ambulanceTime", true],
      ["Completed trips", "completed"],
      ["Unfinished trips", "unfinished"],
      ["Waiting to enter", "pending"],
      ["Collision involvements", "collisions"],
    ];
  return (
    <article>
      <h1>Signal comparison</h1>
      <p>{configure(result.config)}</p>
      <section className="paper">
        <h3>Full simulation · 00:00 – 05:00</h3>
        <table>
          <thead>
            <tr>
              <th>Metric</th>
              <th>Fixed time</th>
              <th>{policies[b.policy]}</th>
              <th>Change</th>
            </tr>
          </thead>
          <tbody>
            {rows.map(([label, key, seconds]) => {
              const x = a.metrics[key],
                y = b.metrics[key],
                delta = y == null || x == null ? null : y - x;
              const format = (n: number | null) =>
                n == null ? "—" : seconds ? Number(n.toFixed(1)) + " s" : n;
              return (
                <tr key={key}>
                  <td>{label}</td>
                  <td>{format(x)}</td>
                  <td>{format(y)}</td>
                  <td
                    className={
                      !delta
                        ? ""
                        : delta > 0 === (key === "completed")
                          ? "gain"
                          : "cost"
                    }
                  >
                    {delta && delta > 0 ? "+" : ""}
                    {format(delta)}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
        {result.config.ambulance && (
          <p>
            Ambulance route · Fixed time via{" "}
            {a.metrics.rerouted ? "north bypass" : "Eastway"} /{" "}
            {policies[b.policy]} via{" "}
            {b.metrics.rerouted ? "north bypass" : "Eastway"}
          </p>
        )}
        <p>
          Both plans use identical arrivals. A dash means no completed
          observation. These are simulation results for one seed.
        </p>
        <div className="row">
          <button className="primary" onClick={back}>
            <MapIcon />
            View corridor
          </button>
          <button
            onClick={() => {
              const href = URL.createObjectURL(
                new Blob([JSON.stringify(result)], {
                  type: "application/json",
                }),
              );
              const link = document.createElement("a");
              link.href = href;
              link.download = result.id + ".json";
              link.click();
              setTimeout(() => URL.revokeObjectURL(href), 5000);
            }}
          >
            <Download />
            Run data
          </button>
        </div>
      </section>
    </article>
  );
}
const tabs = [
  ["Corridor", <MapIcon />],
  ["Compare", <ChartNoAxesCombined />],
  ["Review", <ScanLine />],
] as const;
function App() {
  const [config, setConfig] = useState(defaults);
  const [result, setResult] = useState<Result>();
  const [source, setSource] = useState("Replay");
  const [error, fail] = useState("");
  const [busy, work] = useState(true);
  const [mode, open] = useState("");
  const [tab, go] = useState(0);
  const [time, tick] = useState(98);
  const [playing, play] = useState(false);
  const [speed, setSpeed] = useState(1);
  const [focus, setFocus] = useState(-1);
  const [index, select] = useState(1);
  const seek = (t: number) => {
    tick(t);
    play(false);
  };
  async function load(replay: boolean, initial = false) {
    play(false);
    fail("");
    work(true);
    try {
      const data = await request<Result>(
        replay ? "/replay.json" : "/api/run",
        replay ? undefined : config,
      );
      if (
        !data.id ||
        data.runs?.length !== 2 ||
        data.runs.some(
          (r) =>
            r.frames.length !== 150 ||
            r.frames.some((f, i) => f.t !== 2 * (i + 1)),
        )
      )
        throw Error("Incomplete data");
      setResult(data);
      setConfig(data.config);
      setSource(replay ? "Replay" : "Fresh run");
      open("");
      go(0);
      select(1);
      setFocus(-1);
      tick(initial ? 98 : 0);
      play(!matchMedia("(prefers-reduced-motion: reduce)").matches);
    } catch {
      fail(
        replay
          ? "Recording unavailable. Retry or run a fresh simulation."
          : "Run incomplete. The simulator may be busy or offline. Retry or choose the saved recording.",
      );
      open("runs");
    } finally {
      work(false);
    }
  }
  useEffect(() => {
    load(true, true);
  }, []);
  useEffect(() => {
    if (!playing || tab || mode) return;
    let start = performance.now(),
      id: number;
    function step(now: number) {
      const dt = Math.max(0, Math.min(100, now - start));
      start = now;
      tick((t) => Math.min(300, t + (dt / 1000) * speed));
      id = requestAnimationFrame(step);
    }
    id = requestAnimationFrame(step);
    return () => cancelAnimationFrame(id);
  }, [playing, tab, mode, speed]);
  useEffect(() => {
    if (time >= 300) play(false);
  }, [time]);
  useEffect(() => {
    if (!result || tab || mode || busy) return;
    const handle = (event: KeyboardEvent) => {
      if (
        event.target !== document.body ||
        event.ctrlKey ||
        event.altKey ||
        event.metaKey
      )
        return;
      if (event.code === "Space") {
        event.preventDefault();
        tick((t) => (t === 300 ? 0 : t));
        play((p) => !p);
      }
      if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
        event.preventDefault();
        play(false);
        tick((t) =>
          Math.max(0, Math.min(300, t + (event.key === "ArrowLeft" ? -5 : 5))),
        );
      }
    };
    window.addEventListener("keydown", handle);
    return () => window.removeEventListener("keydown", handle);
  }, [result, tab, mode, busy]);
  const selectedRun = result?.runs[index];
  const blocked =
    !!selectedRun &&
    time <= 180 &&
    selectedRun.frames[frameIndex(selectedRun, time)].vehicles.some(
      (v) => v[0] === "blocked" && v[5] < 0.1,
    );
  const mismatch = Object.entries(defaults)
    .filter(([k, v]) => config[k as keyof Config] !== v)
    .map(([k]) => k);
  return (
    <>
      <header>
        <div className="brand">
          <img src="/mark.svg" alt="" />
          TrafficPulse
        </div>
        <nav>
          {tabs.map(([label, icon], i) => (
            <button
              key={i}
              onClick={() => go(i)}
              aria-current={i === tab ? "page" : undefined}
            >
              {icon}
              {label}
            </button>
          ))}
        </nav>
        <button className="runs" disabled={busy} onClick={() => open("runs")}>
          <ListRestart />
          {result ? source : "Runs"}
        </button>
        <button
          className="primary"
          aria-label="New simulation"
          disabled={busy}
          onClick={() => open("new")}
        >
          <Plus />
          New <span>simulation</span>
        </button>
      </header>
      {busy && (
        <div role="status" className="busy">
          {!result ? "Opening corridor…" : "Loading simulation…"}
          <progress />
        </div>
      )}
      {tab === 2 ? (
        <Review />
      ) : !result ? (
        !busy && (
          <article>
            <h2>No run loaded</h2>
            <button onClick={() => open("runs")}>Choose a run</button>
          </article>
        )
      ) : tab === 1 ? (
        <Comparison result={result} back={() => go(0)} />
      ) : (
        <main>
          <div className="map">
            <MapView
              run={result.runs[index]}
              {...{ time, blocked, focus, onFocus: setFocus }}
            />
            <div className="title floating">
              <div>
                <h1>Eastway corridor</h1>
                <small>
                  1 km &nbsp; / &nbsp; 4 junctions &nbsp; / &nbsp; SUMO{" "}
                  {source.toLowerCase()}
                </small>
              </div>
              <div className="switch">
                {result.runs.map((r, i) => (
                  <button
                    key={r.policy}
                    aria-pressed={index === i}
                    onClick={() => select(i)}
                  >
                    {policies[r.policy]}
                  </button>
                ))}
              </div>
            </div>
            <div className="legend floating">
              <i />
              Car
              <i />
              Bus
              <i />
              Ambulance
            </div>
            <div className="player floating">
              <button title="Restart" onClick={() => seek(0)}>
                <SkipBack />
              </button>
              <button
                aria-keyshortcuts="Space"
                title={playing ? "Pause" : "Play"}
                className="primary"
                onClick={() => {
                  if (time >= 300) tick(0);
                  play(!playing);
                }}
              >
                {playing ? (
                  <Pause fill="currentColor" />
                ) : (
                  <Play fill="currentColor" />
                )}
              </button>
              <b>{clock(time)}</b>
              <div className="track">
                {Array.from({ length: 31 }, (_, i) => (
                  <i key={i} style={{ left: (i / 30) * 100 + "%" }} />
                ))}
                <input
                  type="range"
                  aria-label="Simulation time"
                  aria-valuetext={clock(time)}
                  min="0"
                  max="300"
                  value={Math.floor(time)}
                  onChange={(e) => seek(+e.target.value)}
                  style={{
                    background:
                      "linear-gradient(90deg,#50e6bc " +
                      time / 3 +
                      "%,#3b5064 " +
                      time / 3 +
                      "%)",
                  }}
                />
              </div>
              <span>05:00</span>
              <select
                value={speed}
                aria-label="Playback speed"
                onChange={(e) => setSpeed(+e.target.value)}
              >
                {[0.5, 1, 2, 4, 8].map((n) => (
                  <option key={n} value={n}>
                    {n}×
                  </option>
                ))}
              </select>
            </div>
          </div>
          <Monitor {...{ result, index, time, seek, focus, setFocus }} />
        </main>
      )}
      {mode && (
        <Modal close={() => open("")}>
          {mode === "new" ? (
            <Setup
              {...{ config, setConfig, busy, submit: () => load(false) }}
            />
          ) : (
            <>
              <h2>Simulation runs</h2>
              {error && <p role="alert">{error}</p>}
              {result && (
                <>
                  <h3>
                    {source} · {result.id}
                  </h3>
                  <p>
                    SUMO {result.version} / {configure(result.config)}
                  </p>
                </>
              )}
              <hr />
              <h3>Requested run</h3>
              <p>{configure(config)}</p>
              <div className="row">
                <button
                  className="primary"
                  disabled={busy}
                  onClick={() => load(false)}
                >
                  <ChevronsRight />
                  Run live
                </button>
                <button disabled={busy} onClick={() => open("new")}>
                  <SlidersHorizontal />
                  Edit inputs
                </button>
              </div>
              <hr />
              <h3>Saved recording</h3>
              <p>{configure(defaults)}</p>
              <p>
                {mismatch.length
                  ? "Different inputs — " + mismatch.join(", ")
                  : "Matches requested inputs"}
              </p>
              <button
                disabled={busy}
                className="secondary"
                onClick={() => load(true)}
              >
                <ListRestart />
                Load replay
              </button>
            </>
          )}
        </Modal>
      )}
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
