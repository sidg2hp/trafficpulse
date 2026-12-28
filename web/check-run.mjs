// Compare the service with the versioned experiment shipped in this checkout.
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

const base = process.env.APP_URL || "http://127.0.0.1:8010";
const recording = JSON.parse(
  await readFile(new URL("../data/replay.json", import.meta.url), "utf8"),
);
async function request(path, options = {}) {
  const start = performance.now();
  const response = await fetch(new URL(path, base), {
    signal: AbortSignal.timeout(120000),
    ...options,
  });
  assert.equal(response.status, 200, path);
  const data = await response.json();
  console.log(path, Math.round(performance.now() - start), "ms");
  return data;
}

function check(result) {
  for (const key of ["version", "id", "config", "scheduled"]) {
    assert.deepEqual(result[key], recording[key], key);
  }
  assert.equal(result.runs.length, recording.runs.length);
  result.runs.forEach((run, i) => {
    const reference = recording.runs[i];
    assert.equal(run.policy, reference.policy);
    assert.deepEqual(run.metrics, reference.metrics);
    assert.equal(run.frames.length, reference.frames.length);
    assert.equal(run.frames.at(-1).t, 300);
    assert.deepEqual(run.forecast, reference.forecast);
  });
}

assert.equal((await request("/health")).ok, true);
check(await request("/replay.json"));
check(await request("/api/run", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(recording.config),
}));
console.log("Live and recorded metrics match experiment", recording.id);
