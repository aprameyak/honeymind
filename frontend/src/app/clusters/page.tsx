"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { api, ClusterRow } from "@/lib/api";

export default function ClustersPage() {
  const [clusters, setClusters] = useState<ClusterRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);

  useEffect(() => {
    api
      .clusters()
      .then(setClusters)
      .catch(() => setError(true))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="space-y-4">
      <h1 className="text-3xl font-semibold">Behavioral Clusters</h1>
      <p className="text-mute text-sm">
        Unsupervised DBSCAN groups. Labels are discovered behavioral cohorts — not malice verdicts.
      </p>
      {loading && (
        <div className="grid md:grid-cols-2 gap-4" role="status" aria-label="Loading clusters">
          {[0, 1, 2, 3].map((i) => (
            <div key={i} className="border border-line bg-panel/60 p-4 space-y-3 animate-pulse">
              <div className="h-5 w-1/3 bg-line" />
              <div className="h-3 w-2/3 bg-line" />
              <div className="h-3 w-1/2 bg-line" />
            </div>
          ))}
        </div>
      )}
      {error && (
        <section className="border border-warn/40 bg-panel/60 p-5 text-sm text-warn">
          Couldn&apos;t load clusters. Check that the API is running, then refresh.
        </section>
      )}
      {!loading && !error && clusters.length === 0 && (
        <section className="border border-line bg-panel/60 p-5 text-sm text-mute">
          No clusters yet. Generate traffic with{" "}
          <code className="font-mono">docker compose --profile actors run --rm actors</code>, then recompute on the
          Overview page.
        </section>
      )}
      <div className="grid md:grid-cols-2 gap-4">
        {clusters.map((c) => (
          <article key={c.id} className="border border-line bg-panel/60 p-4 space-y-3">
            <div className="flex justify-between">
              <h2 className="font-mono text-accent">Cluster {c.external_id}</h2>
              <span className="text-mute text-sm">size {c.size}</span>
            </div>
            <div className="text-xs text-mute uppercase tracking-wide">Common behaviors</div>
            <ul className="text-sm font-mono space-y-1">
              {Object.entries(c.common_behaviors || {})
                .slice(0, 6)
                .map(([k, v]) => (
                  <li key={k}>
                    {k} <span className="text-mute">×{v}</span>
                  </li>
                ))}
            </ul>
            <div className="text-xs text-mute">Representative sessions</div>
            <div className="flex flex-wrap gap-2">
              {(c.representative_session_ids || []).map((id) => (
                <Link key={id} href={`/sessions/${id}`} className="font-mono text-xs text-accent underline">
                  {String(id).slice(0, 8)}
                </Link>
              ))}
            </div>
          </article>
        ))}
      </div>
    </div>
  );
}
