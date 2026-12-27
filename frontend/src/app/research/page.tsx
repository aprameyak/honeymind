"use client";

import { useEffect, useState } from "react";
import { api, Research } from "@/lib/api";

const list = (counts: Record<string, number>) =>
  Object.entries(counts)
    .map(([name, count]) => `${name.replaceAll("_", " ")}: ${count}`)
    .join(", ") || "none";

export default function ResearchPage() {
  const [data, setData] = useState<Research | null>(null);
  const [err, setErr] = useState("");

  useEffect(() => {
    api
      .research()
      .then(setData)
      .catch((e) => setErr(String(e)));
  }, []);

  if (err) return <p className="text-danger font-mono text-sm">{err}</p>;
  if (!data) return <p className="text-mute font-mono text-sm">Loading metrics…</p>;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight">Research Metrics</h1>
        <p className="text-mute mt-1 text-sm">How the lab is configured and what its defenses are doing.</p>
      </div>

      <dl className="grid md:grid-cols-3 gap-3">
        {[
          ["Classifier", data.classifier],
          ["Embeddings", data.embedding_model],
          ["Deception policy", data.policy.replaceAll("_", " ")],
          ["Command responses", list(data.responses)],
          ["Mean command latency", `${data.mean_command_latency_ms} ms`],
          ["Quarantined sessions", list(data.quarantined)],
        ].map(([label, value]) => (
          <div key={label} className="border border-line bg-panel/60 px-4 py-3">
            <dt className="text-mute text-xs uppercase tracking-wider">{label}</dt>
            <dd className="font-mono mt-1">{value}</dd>
          </div>
        ))}
      </dl>

      <section className="border border-line bg-panel/60 p-4">
        <h2 className="text-sm text-mute mb-3">Clients across services</h2>
        {data.sources.length === 0 ? (
          <p className="text-sm text-mute">No traffic since the backend started.</p>
        ) : (
          <table className="w-full text-sm font-mono text-left">
            <thead className="text-mute">
              <tr>
                <th className="py-1 font-normal">Source</th>
                <th className="py-1 font-normal">Services</th>
                <th className="py-1 font-normal">Actions</th>
              </tr>
            </thead>
            <tbody>
              {data.sources.map((row) => (
                <tr key={row.source} className="border-t border-line">
                  <td className="py-1">{row.source}</td>
                  <td className="py-1">{row.services.join(", ")}</td>
                  <td className="py-1">{row.actions}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </div>
  );
}
