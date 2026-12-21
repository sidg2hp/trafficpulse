import { useEffect, useState } from "react";
import { ScanLine, Flag, Check, X, FileCheck } from "lucide-react";
import { clock, Incident, request } from "./model";

export function Review() {
  const [items, setItems] = useState<Incident[]>([]);
  const [history, setHistory] = useState<Incident[]>([]);
  const [selected, choose] = useState(0);
  const [note, type] = useState("");
  const [error, fail] = useState("");
  const [busy, wait] = useState(false);
  const [clip, ready] = useState("loading");
  const item = items[selected];
  async function reload() {
    wait(true);
    fail("");
    try {
      const [list, log] = await Promise.all([
        request<Incident[]>("/api/incidents"),
        request<Incident[]>("/api/history"),
      ]);
      setItems(list);
      setHistory(log);
    } catch {
      fail("Review service unavailable. Retry when the API is online.");
    } finally {
      wait(false);
    }
  }
  useEffect(() => {
    reload();
  }, []);
  async function decide(decision: string) {
    wait(true);
    fail("");
    try {
      const row = await request<Incident>("/api/incidents/" + item.id, {
        decision,
        note: note.trim(),
      });
      setItems(items.map((i) => (i.id === row.id ? row : i)));
      setHistory([...history, row]);
      type("");
    } catch (e) {
      fail(e instanceof Error ? e.message : "Decision could not be saved.");
    } finally {
      wait(false);
    }
  }
  const disabled = busy || !note.trim();
  return (
    <article>
      <h1>Incident review</h1>
      <p>
        Independent camera exercise with synthetic clips and fictional plates.
        Decisions are private to this demo session.
      </p>
      {error && (
        <p role="alert">
          {error} <button onClick={reload}>Reload cases</button>
        </p>
      )}
      {!item ? (
        busy && <p role="status">Loading cases…</p>
      ) : (
        <div className="review">
          <div className="cases">
            {items.map((c, i) => (
              <button
                key={c.id}
                disabled={busy}
                aria-pressed={i === selected}
                onClick={() => {
                  if (i !== selected) {
                    choose(i);
                    type("");
                    ready("loading");
                    fail("");
                  }
                }}
              >
                <ScanLine />
                <span>
                  {c.id}
                  <small>{c.plate || "Unreadable"}</small>
                </span>
                <small>{c.status}</small>
              </button>
            ))}
          </div>
          <section className="paper">
            <div className="row">
              <h3>Bus lane obstruction</h3>
              <small>
                {item.id} · {clock(item.at)}
              </small>
            </div>
            <img
              className="clip"
              key={item.id}
              src={item.clip}
              alt={"Synthetic camera track for " + item.id}
              onError={() => ready("failed")}
              onLoad={() => ready("ok")}
            />
            {clip === "failed" && (
              <p role="alert">Evidence unavailable. Approval is disabled.</p>
            )}
            <p>{item.reason}</p>
            <div className="row plate">
              <strong>{item.plate || "Unreadable"}</strong>
              <span>
                {item.plate
                  ? Math.round(item.confidence * 100) + "% OCR confidence"
                  : "No approval without a plate"}
              </span>
            </div>
            {item.challan && (
              <div className="receipt" role="status">
                <h3>
                  <FileCheck />
                  Simulated challan
                </h3>
                <p>
                  {item.challan} · {item.plate}
                </p>
                <small>Fictional notice. No fine or payment due.</small>
              </div>
            )}
            {["pending", "flagged"].includes(item.status) && (
              <>
                <label>
                  Reviewer reason
                  <textarea
                    value={note}
                    rows={2}
                    maxLength={400}
                    placeholder="Describe what the clip shows"
                    onChange={(e) => type(e.target.value)}
                    disabled={busy}
                  />
                </label>
                <div className="row actions">
                  <button
                    className="cost"
                    disabled={disabled}
                    onClick={() => decide("rejected")}
                  >
                    <X />
                    Reject
                  </button>
                  <button
                    disabled={disabled || item.status === "flagged"}
                    onClick={() => decide("flagged")}
                  >
                    <Flag />
                    Flag
                  </button>
                  <button
                    disabled={disabled || !item.plate || clip !== "ok"}
                    className="primary"
                    onClick={() => decide("approved")}
                  >
                    <Check />
                    Approve
                  </button>
                </div>
              </>
            )}
            {history
              .filter((h) => h.id === item.id)
              .map((h, i) => (
                <div className="audit" key={i}>
                  <div className="row">
                    <b>{h.status}</b>
                    <small>
                      {new Date(h.reviewedAt).toLocaleString("en-IN", {
                        timeZone: "Asia/Kolkata",
                      })}{" "}
                      IST
                    </small>
                  </div>
                  <p>{h.note}</p>
                </div>
              ))}
          </section>
        </div>
      )}
    </article>
  );
}
