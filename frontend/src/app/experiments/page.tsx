"use client";

import { useEffect, useState } from "react";
import { api, ExperimentRow } from "@/lib/api";

export default function ExperimentsPage() {
  const [rows, setRows] = useState<ExperimentRow[]>([]);

  useEffect(() => {
    api.experiments().then(setRows).catch(() => undefined);
  }, []);

  return (
    <div className="space-y-4">
      <h1 className="text-3xl font-semibold">Deception Experiments</h1>
      <p className="text-mute text-sm">
        Safe synthetic artifacts used to compare how actor classes respond. No external attack instructions.
      </p>
      <div className="space-y-3">
        {rows.map((e) => (
          <article key={e.id} className="border border-line bg-panel/60 p-4">
            <div className="flex items-center justify-between gap-3">
              <h2 className="font-mono text-accent">{e.name}</h2>
              <span className={`text-xs ${e.enabled ? "text-accent" : "text-mute"}`}>
                {e.enabled ? "ENABLED" : "DISABLED"}
              </span>
            </div>
            <p className="text-sm mt-2 text-slate-300">{e.description}</p>
            <dl className="mt-3 grid grid-cols-[8rem_1fr] gap-y-1 text-xs font-mono">
              {Object.entries({ ...e.config, ...e.expected_observations }).map(([key, value]) => (
                <div key={key} className="contents">
                  <dt className="text-mute">{key.replaceAll("_", " ")}</dt>
                  <dd className="text-slate-300 break-all">
                    {["type", "access", "followup"].includes(key) ? String(value).replaceAll("_", " ") : String(value)}
                  </dd>
                </div>
              ))}
            </dl>
          </article>
        ))}
      </div>
    </div>
  );
}
