"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { api, SessionRow } from "@/lib/api";

export default function SessionsPage() {
  const [sessions, setSessions] = useState<SessionRow[]>([]);
  const [service, setService] = useState("all");

  useEffect(() => {
    api.sessions().then(setSessions).catch(() => undefined);
  }, []);

  const services = Array.from(new Set(sessions.map((s) => s.service).filter(Boolean))).sort();
  const visible = service === "all" ? sessions : sessions.filter((s) => s.service === service);

  return (
    <div className="space-y-4">
      <h1 className="text-3xl font-semibold">Session Explorer</h1>
      <div className="flex flex-wrap items-center gap-3">
        <label className="text-sm text-mute" htmlFor="service-filter">
          Service
        </label>
        <select
          id="service-filter"
          className="bg-panel border border-line px-3 py-2 font-mono text-sm"
          value={service}
          onChange={(e) => setService(e.target.value)}
        >
          <option value="all">All Services</option>
          {services.map((name) => (
            <option key={name} value={name}>
              {name}
            </option>
          ))}
        </select>
        {service !== "all" && (
          <button
            type="button"
            className="text-sm text-accent underline"
            onClick={() => setService("all")}
          >
            Reset
          </button>
        )}
        <span className="text-xs text-mute font-mono">
          {visible.length} of {sessions.length}
        </span>
      </div>
      <div className="border border-line overflow-x-auto">
        <table className="w-full text-sm min-w-[900px]">
          <thead className="bg-panel text-mute text-left">
            <tr>
              {["Session", "Duration", "Service", "Actions", "Cluster", "Anomaly", "Classification", "Mode"].map((h) => (
                <th key={h} className="px-3 py-2 font-medium">
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {visible.map((s) => {
              const start = new Date(s.started_at).getTime();
              const end = s.ended_at ? new Date(s.ended_at).getTime() : start;
              const dur = Math.max(0, Math.round((end - start) / 1000));
              return (
                <tr key={s.id} className="border-t border-line/70 hover:bg-panel/40">
                  <td className="px-3 py-2 font-mono text-accent">
                    <Link href={`/sessions/${s.id}`}>{s.id.slice(0, 8)}</Link>
                  </td>
                  <td className="px-3 py-2 font-mono">{dur}s</td>
                  <td className="px-3 py-2 uppercase">{s.service}</td>
                  <td className="px-3 py-2 font-mono">{s.event_count}</td>
                  <td className="px-3 py-2 font-mono text-mute">{s.cluster_id ? s.cluster_id.slice(0, 8) : "—"}</td>
                  <td className="px-3 py-2 font-mono">{s.anomaly_score?.toFixed(3) ?? "—"}</td>
                  <td className="px-3 py-2 text-xs">{s.experimental_classification || "UNKNOWN"}</td>
                  <td className="px-3 py-2">{s.deception_mode}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
