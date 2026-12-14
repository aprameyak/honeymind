"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { api, SessionRow } from "@/lib/api";

export default function AnalysisPage() {
  const [sessions, setSessions] = useState<SessionRow[]>([]);
  const [selected, setSelected] = useState<string>("");
  const [summary, setSummary] = useState<any>(null);
  const [sessionsLoading, setSessionsLoading] = useState(true);
  const [analysisLoading, setAnalysisLoading] = useState(false);
  const [analysisError, setAnalysisError] = useState(false);
  const [reload, setReload] = useState(0);

  useEffect(() => {
    api.sessions()
      .then((s) => {
        setSessions(s);
        if (s[0]) setSelected(s[0].id);
      })
      .catch(() => setSessions([]))
      .finally(() => setSessionsLoading(false));
  }, []);

  useEffect(() => {
    if (!selected) return;
    setAnalysisLoading(true);
    setAnalysisError(false);
    setSummary(null);
    api.analysis(selected)
      .then((data) => {
        if (!data || !data.summary) {
          setSummary(null);
          return;
        }
        setSummary(data);
      })
      .catch(() => {
        setSummary(null);
        setAnalysisError(true);
      })
      .finally(() => setAnalysisLoading(false));
  }, [selected, reload]);

  return (
    <div className="space-y-4">
      <h1 className="text-3xl font-semibold">AI Analysis</h1>
      <p className="text-mute text-sm max-w-3xl">
        Concise analyst-oriented summaries. AI-agent likelihood is experimental and probabilistic — never treat as
        definitive attribution of real-world actors.
      </p>
      {sessionsLoading && <p className="text-mute text-sm">Loading sessions…</p>}
      {!sessionsLoading && sessions.length === 0 && (
        <section className="border border-line bg-panel/60 p-5 text-sm text-mute">
          No sessions found yet. Record a session first, then come back here for its AI analysis.
        </section>
      )}
      {sessions.length > 0 && (
        <select
          className="bg-panel border border-line px-3 py-2 font-mono text-sm w-full max-w-xl"
          value={selected}
          onChange={(e) => setSelected(e.target.value)}
        >
          {sessions.map((s) => (
            <option key={s.id} value={s.id}>
              {s.id.slice(0, 8)} · {s.service} · {s.experimental_classification || s.actor_label || "UNKNOWN"}
            </option>
          ))}
        </select>
      )}
      {selected && analysisLoading && <p className="text-mute text-sm">Loading analysis…</p>}
      {selected && !analysisLoading && analysisError && (
        <section className="border border-warn/40 bg-panel/60 p-5 text-sm text-warn">
          Couldn&apos;t load the analysis for this session. Check the container logs, or try running{" "}
          <code className="font-mono">POST /analysis/recompute</code> and refresh.
          <div className="mt-3">
            <button
              type="button"
              className="text-accent underline"
              onClick={() => setReload((n) => n + 1)}
            >
              Try again
            </button>
          </div>
        </section>
      )}
      {selected && !analysisLoading && !analysisError && !summary && (
        <section className="border border-line bg-panel/60 p-5 text-sm text-mute space-y-2">
          <p>No analysis for this session yet — it hasn&apos;t been computed.</p>
          <p>
            Run <code className="font-mono">POST /analysis/recompute</code> for the session or check the container
            logs, then refresh this page.
          </p>
          <button
            type="button"
            className="text-accent underline"
            onClick={() => setReload((n) => n + 1)}
          >
            Check again
          </button>
        </section>
      )}
      {summary && (
        <section className="border border-line bg-panel/60 p-5 space-y-3">
          <p className="leading-relaxed text-sm">{summary.summary}</p>
          <div className="text-xs font-mono text-mute">
            class={summary.experimental_classification} confidence={Number(summary.confidence).toFixed(2)}
          </div>
          <p className="text-xs text-warn">{summary.caveats}</p>
          <Link href={`/sessions/${selected}`} className="text-accent text-sm underline">
            Open session timeline
          </Link>
        </section>
      )}
    </div>
  );
}
