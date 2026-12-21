import { useRef, useLayoutEffect, useState } from "react";
import { Crosshair, Minus, Plus, Flame } from "lucide-react";
import { Run, frameIndex, Vehicle } from "./model";

type C = CanvasRenderingContext2D;
const tilt = -0.19;
function rect(
  c: C,
  x: number,
  y: number,
  w: number,
  h: number,
  color: string,
  r = 0,
) {
  c.fillStyle = color;
  if (!r) c.fillRect(x, y, w, h);
  else {
    c.beginPath();
    c.roundRect(x, y, w, h, r);
    c.fill();
  }
}
function dot(c: C, x: number, y: number, r: number, color: string) {
  c.fillStyle = color;
  c.beginPath();
  c.arc(x, y, r, 0, 2 * Math.PI);
  c.fill();
}

function district(c: C) {
  let seed = 345;
  const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  rect(c, -2000, -3000, 5000, 6500, "#eef0eb");
  for (let i = -4; i < 14; i++) {
    for (let j = -12; j < 12; j++) {
      const x = i * 100,
        y = 200 + j * 80;
      const park =
        (i === 2 && j === -1) ||
        (i === 7 && j === 1) ||
        (i === 9 && j === -2) ||
        random() < 0.11;
      rect(c, x + 2, y + 2, 96, 76, park ? "#d0e7c6" : "#e2e5e1", 4);
      if (!park)
        for (let a = 0; a < 3; a++) {
          for (let b = 0; b < 2; b++) {
            const bx = x + 7 + a * 30 + random() * 4,
              by = y + 8 + b * 32 + random() * 5;
            const w = 14 + random() * 12,
              h = 16 + random() * 11;
            if (random() > 0.93) continue;
            rect(c, bx + 2, by + 3, w, h, "#c7cfc980", 1);
            rect(c, bx, by + 1.5, w, h, "#c7ceca", 1);
            rect(c, bx, by, w, h, random() > 0.4 ? "#f6f6f2" : "#f1f2ee", 1);
            if (random() > 0.5) rect(c, bx + 3, by + 4, w * 0.48, 4, "#e5e8e3");
          }
        }
      if (park) {
        c.strokeStyle = "#eff5e8";
        c.lineWidth = 2;
        c.beginPath();
        c.moveTo(x + 4, y + 4);
        c.lineTo(x + 42, y + 50);
        c.lineTo(x + 98, y + 65);
        c.stroke();
      }
      for (let k = 0; k < (park ? 22 : 7); k++) {
        const tx = x + 5 + 90 * random(),
          ty = y + 5 + (park ? 69 * random() : (k % 2) * 69);
        const r = 1.6 + random() * 3;
        dot(c, tx + 1, ty + 1.5, r, "#94b59377");
        dot(c, tx, ty, r, random() > 0.45 ? "#b5d5ae" : "#a5cca2");
      }
    }
  }
  for (const [width, color] of [
    [89, "#c6e1bc"],
    [62, "#eef3eb"],
    [55, "#aedce7"],
  ] as const) {
    c.beginPath();
    c.moveTo(-1000, 220);
    c.bezierCurveTo(200, 270, 280, 406, 510, 349);
    c.bezierCurveTo(850, 235, 860, 480, 1900, 210);
    c.lineWidth = width;
    c.strokeStyle = color;
    c.stroke();
  }
  for (const x of [200, 400, 600, 800]) {
    rect(c, x - 11, -8, 22, 416, "#fff");
    rect(c, x - 9, 0, 18, 400, "#65717a");
    for (let j = 0; j < 400; j += 11) rect(c, x - 0.5, j, 1, 6, "#f2f3df");
  }
  rect(c, 190, 29, 620, 22, "#fff");
  rect(c, 191, 31, 618, 18, "#65717a");
  for (let j = 200; j < 800; j += 11) rect(c, j, 39.5, 6, 1, "#f2f3df");
  rect(c, -10, 181, 1020, 38, "#fff");
  rect(c, 0, 183, 1000, 34, "#485365");
  rect(c, 0, 209, 1000, 7, "#356496");
  rect(c, 0, 199.2, 1000, 1.6, "#f9d781");
  for (let j = 0; j < 1000; j += 11)
    for (const y of [191, 208]) rect(c, j, y, 6, 0.9, "#e5eaf0");
  for (const x of [200, 400, 600, 800]) {
    rect(c, x - 9, 181, 18, 38, "#485365");
    for (let k = -15; k < 15; k += 3)
      for (const offset of [-16, 12])
        rect(c, x + offset, 200 + k, 4, 1.5, "#c3ccd5");
    for (let k = -8; k < 9; k += 3)
      for (const y of [176, 220]) rect(c, x + k, y, 1.4, 4, "#c3ccd5");
  }
  c.textAlign = "center";
  c.fillStyle = "#52665a";
  c.font = "bold 10px sans-serif";
  for (const [name, x, y] of [
    ["Ashok Park", 250, 165],
    ["Lake Gardens", 750, 323],
    ["North bypass", 505, 22],
  ] as const) {
    c.lineWidth = 3;
    c.strokeStyle = "#ffffffcd";
    c.strokeText(name, x, y);
    c.fillText(name, x, y);
  }
}
function marker(
  c: C,
  x: number,
  y: number,
  name: string,
  color: string,
  scale: number,
  below = false,
) {
  c.save();
  c.translate(x, y);
  c.rotate(-tilt);
  c.scale(1 / scale, 1 / scale);
  c.font = "bold 12px sans-serif";
  c.textAlign = "center";
  const w = c.measureText(name).width + 20;
  if (below) c.scale(1, -1);
  rect(c, -w / 2, -33, w, 26, color, 7);
  c.fillStyle = color;
  c.beginPath();
  c.moveTo(-6, -8);
  c.lineTo(6, -8);
  c.lineTo(0, -1);
  c.fill();
  c.fillStyle = "#fff";
  if (below) c.scale(1, -1);
  c.fillText(name, 0, below ? 24 : -16);
  c.restore();
}
function position(v: Vehicle) {
  let x = v[2],
    y = 400 - v[3];
  // Spread the lane centers around the SUMO coordinates for readable symbols.
  const snap = (d: number) =>
    Math.sign(d) *
    Math.min(
      Math.abs(d) * 2.45,
      Math.abs(d) + Math.max(0, (17 - Math.abs(d)) * 0.6),
    );
  if (Math.abs(y - 200) < 17) y = 200 + snap(y - 200);
  if (Math.abs(y - 40) < 7) y = 40 + snap(y - 40);
  const axis = Math.round(x / 200) * 200;
  if (Math.abs(x - axis) < 7) x = axis + snap(x - axis);
  return [x, y];
}
type Props = {
  run: Run;
  time: number;
  blocked: boolean;
  focus: number;
  onFocus: (i: number) => void;
};
export function MapView({ run, time, blocked, focus, onFocus }: Props) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const cache = useRef<HTMLCanvasElement>();
  const [heat, setHeat] = useState(false);
  const [view, setView] = useState({ x: 0, y: 0, z: 1 });
  const drag = useRef<{ x: number; y: number }>();
  const [size, setSize] = useState([0, 0]);
  useLayoutEffect(() => {
    const observer = new ResizeObserver(([e]) =>
      setSize([e.contentRect.width, e.contentRect.height]),
    );
    observer.observe(canvas.current!);
    return () => observer.disconnect();
  }, []);
  const [w, h] = size,
    scale = (w / 1000) * view.z;
  useLayoutEffect(() => {
    if (!scale || !h) return;
    const screen = canvas.current!,
      dpr = Math.min(devicePixelRatio, 2);
    if (
      screen.width !== Math.round(w * dpr) ||
      screen.height !== Math.round(h * dpr)
    ) {
      screen.width = Math.round(w * dpr);
      screen.height = Math.round(h * dpr);
    }
    const c = screen.getContext("2d")!;
    function transform(ctx: C) {
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.translate(w * 0.5 + view.x, h * 0.5 + view.y);
      ctx.rotate(tilt);
      ctx.scale(scale, scale);
      ctx.translate(-500, -200);
    }
    if (!cache.current) {
      const base = document.createElement("canvas");
      base.width = screen.width;
      base.height = screen.height;
      const ctx = base.getContext("2d")!;
      transform(ctx);
      district(ctx);
      cache.current = base;
    }
    c.resetTransform();
    c.drawImage(cache.current, 0, 0);
    transform(c);
    const i = frameIndex(run, time),
      f = run.frames[i],
      next = run.frames[i + 1] ?? f;
    const targets = new Map(next.vehicles.map((v) => [v[0], v]));
    const p = next === f ? 0 : Math.max(0, (time - f.t) / (next.t - f.t));
    f.lights.forEach((state, j) => {
      const x = (j + 1) * 200;
      for (const d of [-1, 1]) {
        for (const [dx, dy, phase] of [
          [18, -18, "EW"],
          [11, 23, "NS"],
        ] as const) {
          dot(c, x + dx * d, 200 + dy * d, 4, "#12223a");
          dot(
            c,
            x + dx * d,
            200 + dy * d,
            2.7,
            state === phase
              ? "#33ed98"
              : state === "clear"
                ? "#ffcb42"
                : "#ff5959",
          );
        }
      }
      if (heat) {
        const g = c.createRadialGradient(x, 200, 0, x, 200, 93);
        g.addColorStop(
          0,
          f.queues[j] > 15
            ? "#f43923d9"
            : f.queues[j] > 7
              ? "#ffad00cc"
              : "#17b675bb",
        );
        g.addColorStop(1, "transparent");
        c.fillStyle = g;
        c.fillRect(x - 93, 107, 186, 186);
      }
      marker(
        c,
        x - 22,
        164,
        "J" + (j + 1) + (heat ? " · " + f.queues[j] : ""),
        focus === j ? "#254ceb" : "#17283f",
        Math.max(scale, Math.min(0.84, scale * 1.46)),
      );
    });
    let ambulance: number[] = [];
    for (const v of f.vehicles) {
      const b = targets.get(v[0]) ?? v,
        [x, y] = position(v),
        [tx, ty] = position(b);
      const cx = x + (tx - x) * p,
        cy = y + (ty - y) * p;
      const a = v[1] === "ambulance",
        bus = v[1] === "bus",
        length = bus ? 19 : a ? 12 : 8;
      c.save();
      c.translate(cx, cy);
      c.rotate(
        ((v[4] - 90 + (((b[4] - v[4] + 540) % 360) - 180) * p) * Math.PI) / 180,
      );
      rect(c, -length / 2 - 1, -3.5, length + 2, 7, "#14213088", 1.6);
      rect(
        c,
        -length / 2,
        -2.8,
        length,
        5.6,
        bus ? "#ffc238" : a ? "#ff394f" : "#f7f9fa",
        1.4,
      );
      rect(c, length / 2 - 2.7, -2.2, 1.4, 4.4, "#526477");
      if (a) {
        ambulance = [cx, cy];
        rect(c, -4, -1, 5, 2, "white");
        rect(c, -2.5, -2.5, 2, 5, "white");
      }
      c.restore();
    }
    if (ambulance.length)
      marker(c, ambulance[0], ambulance[1] - 10, "Ambulance", "#d62441", scale);
    if (blocked) {
      dot(c, 540, 212, 14, "#ff59374d");
      dot(c, 540, 212, 7, "#eb4a11");
      rect(c, 536, 211, 8, 2, "white");
      marker(c, 540, 251, "Lane blocked", "#c24110", scale, true);
      c.strokeStyle = "#c24110";
      c.lineWidth = 1.5;
      c.beginPath();
      c.moveTo(540, 219);
      c.lineTo(540, 251);
      c.stroke();
    }
  }, [run, time, blocked, focus, view, size, heat]);
  function update(x: number, y: number, z: number) {
    setView({
      x: Math.max(-w * z * 0.4, Math.min(w * z * 0.4, x)),
      y: Math.max(-h * 0.65, Math.min(h * 0.65, y)),
      z,
    });
    cache.current = undefined;
  }
  useLayoutEffect(() => {
    cache.current = undefined;
    const d = ((300 - 200 * focus) * w) / 500;
    focus < 0
      ? update(0, 0, 1)
      : update(d * Math.cos(tilt), d * Math.sin(tilt), 2);
  }, [size, focus]);
  return (
    <>
      <canvas
        role="img"
        aria-label="Four simulated intersections on the Eastway corridor"
        ref={canvas}
        onPointerDown={(e) => {
          drag.current = { x: e.clientX - view.x, y: e.clientY - view.y };
          e.currentTarget.setPointerCapture(e.pointerId);
        }}
        onPointerMove={(e) => {
          if (drag.current)
            update(
              e.clientX - drag.current.x,
              e.clientY - drag.current.y,
              view.z,
            );
        }}
        onLostPointerCapture={() => (drag.current = undefined)}
      />
      <div className="tools floating">
        <button
          title="Queue heatmap"
          aria-pressed={heat}
          onClick={() => setHeat(!heat)}
        >
          <Flame />
        </button>
        <button
          title="Zoom in"
          disabled={view.z >= 4}
          onClick={() =>
            update(view.x * 1.5, view.y * 1.5, Math.min(4, view.z * 1.5))
          }
        >
          <Plus />
        </button>
        <button
          title="Zoom out"
          disabled={view.z <= 1}
          onClick={() =>
            update(view.x / 1.5, view.y / 1.5, Math.max(1, view.z / 1.5))
          }
        >
          <Minus />
        </button>
        <button
          title="Fit corridor"
          onClick={() => {
            onFocus(-1);
            update(0, 0, 1);
          }}
        >
          <Crosshair />
        </button>
      </div>
      {heat && (
        <div className="heat floating">
          Queue · <b style={{ color: "#067045" }}>0–7</b>{" "}
          <b style={{ color: "#995100" }}>8–15</b>{" "}
          <b style={{ color: "#bc3220" }}>16+</b>
        </div>
      )}
    </>
  );
}
