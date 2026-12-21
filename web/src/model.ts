export const defaults = {
  seed: 42,
  demand: 100,
  incident: true,
  ambulance: true,
  policy: "priority",
  routing: "adaptive",
  outage: false,
};
export type Config = typeof defaults;
export type Vehicle = [
  string,
  "bus" | "car" | "ambulance",
  number,
  number,
  number,
  number,
];
export type Frame = {
  t: number;
  vehicles: Vehicle[];
  lights: ("EW" | "NS" | "clear")[];
  queues: number[];
};
export type Run = {
  policy: string;
  frames: Frame[];
  metrics: {
    busDelay: number;
    wait95: number;
    completed: number;
    unfinished: number;
    pending: number;
    ambulanceTime: number | null;
    meanDelay: number;
    collisions: number;
    rerouted: boolean;
  };
  forecast: { minutes: number; method?: string; queues: number[] }[];
};
export type Result = {
  id: string;
  config: Config;
  version: string;
  runs: Run[];
};
export type Incident = {
  id: string;
  plate: string | null;
  confidence: number;
  reason: string;
  status: "pending" | "approved" | "rejected" | "flagged";
  at: number;
  clip: string;
  challan: string | null;
  note: string;
  reviewedAt: number;
};
export const policies: Record<string, string> = {
  fixed: "Fixed time",
  pressure: "Max pressure",
  priority: "Bus priority",
};
export function clock(t: number) {
  return [Math.floor(t / 60), Math.floor(t) % 60]
    .map((n) => String(n).padStart(2, "0"))
    .join(":");
}
export function frameIndex(run: Run, t: number) {
  const i = run.frames.findIndex((f) => f.t > t);
  return i === -1 ? run.frames.length - 1 : Math.max(0, i - 1);
}
export function total(f: Frame) {
  return f.queues.reduce((a, b) => a + b, 0);
}
export async function request<T>(path: string, body?: unknown): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
  };
  if (path.startsWith("/api/incidents") || path === "/api/history") {
    headers["X-Session"] = sessionStorage.trafficpulse ??= crypto.randomUUID();
  }
  const response = await fetch(path, {
    method: body ? "POST" : "GET",
    headers,
    body: JSON.stringify(body),
    signal: AbortSignal.timeout(90000),
  });
  const data = await response.json();
  if (!response.ok)
    throw new Error(
      typeof data.detail === "string"
        ? data.detail
        : "Request failed. Try again.",
    );
  return data;
}
