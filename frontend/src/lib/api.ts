export const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

/**
 * Perform a non-cached JSON GET request against the HoneyMind backend API.
 *
 * @throws {Error} When the response status is not 2xx.
 */
async function get<T>(path: string): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, { cache: "no-store" });
  if (!res.ok) throw new Error(`${path} failed: ${res.status}`);
  return res.json() as Promise<T>;
}

export type Overview = {
  total_sessions: number;
  total_events: number;
  anomalies_detected: number;
  cluster_count: number;
  sessions_over_time: { date: string; count: number }[];
  service_distribution: Record<string, number>;
  actor_classifications: Record<string, number>;
};

export type SessionRow = {
  id: string;
  service: string;
  started_at: string;
  ended_at?: string;
  actor_label?: string;
  cluster_id?: string;
  deception_mode: string;
  event_count: number;
  anomaly_score?: number;
  experimental_classification?: string;
  confidence?: number;
};

export type SessionDetail = SessionRow & {
  semantic_actions: string[];
  session_summary: string;
  feature_vector: Record<string, unknown>;
  artifacts_accessed: string[];
};

export type EventRow = {
  id: string;
  timestamp: string;
  action_type: string;
  action: string;
  response_preview: string;
  latency_ms: number;
  session_depth: number;
};

export type ClusterRow = {
  id: string;
  external_id: number;
  size: number;
  common_behaviors: Record<string, number>;
  representative_session_ids: string[];
  distance_hint?: number | null;
};

export type AnomalyRow = {
  session_id: string;
  score: number;
  is_anomaly: boolean;
  feature_contributions: Record<string, number>;
  service?: string;
  actor_label?: string;
};

export type ExperimentRow = {
  id: string;
  name: string;
  description: string;
  enabled: boolean;
  expected_observations: Record<string, unknown>;
  config: Record<string, unknown>;
};

export type AnalysisSummary = {
  session_id: string;
  summary: string;
  experimental_classification: string;
  confidence: number;
  caveats: string;
};

export type RecomputeResult = {
  sessions_processed: number;
  clusters: number;
  anomalies: number;
  model_run_ids: Record<string, string>;
};

export type Research = {
  classifier: string;
  embedding_model: string;
  policy: string;
  responses: Record<string, number>;
  mean_command_latency_ms: number;
  quarantined: Record<string, number>;
  sources: { source: string; services: string[]; actions: number }[];
};

export const api = {
  /** Fetch aggregate dashboard metrics, time-series counts, and distributions. Throws on HTTP error. */
  overview: (): Promise<Overview> => get<Overview>("/analytics/overview"),
  /** Fetch recent honeypot sessions ordered by start time. Throws on HTTP error. */
  sessions: (): Promise<SessionRow[]> => get<SessionRow[]>("/sessions"),
  /** Fetch full details for a single session, including extracted features and accessed artifacts. Throws on 404 or HTTP error. */
  session: (id: string): Promise<SessionDetail> => get<SessionDetail>(`/sessions/${id}`),
  /** Fetch ordered interaction events recorded for a session. Throws on 404 or HTTP error. */
  events: (id: string): Promise<EventRow[]> => get<EventRow[]>(`/sessions/${id}/events`),
  /** Fetch the analyst summary and experimental classification for a session. Throws on 404 or HTTP error. */
  analysis: (id: string): Promise<AnalysisSummary> => get<AnalysisSummary>(`/sessions/${id}/analysis`),
  /** Fetch discovered behavioral clusters and their representative sessions. Throws on HTTP error. */
  clusters: (): Promise<ClusterRow[]> => get<ClusterRow[]>("/analytics/clusters"),
  /** Fetch Isolation Forest anomaly scores and per-feature contributions. Throws on HTTP error. */
  anomalies: (): Promise<AnomalyRow[]> => get<AnomalyRow[]>("/analytics/anomalies"),
  /** Fetch response mix, latency, quarantine and per-source activity. Throws on HTTP error. */
  research: (): Promise<Research> => get<Research>("/analytics/research"),
  /** Fetch configured deception experiments and their parameters. Throws on HTTP error. */
  experiments: (): Promise<ExperimentRow[]> => get<ExperimentRow[]>("/experiments"),
  /** Trigger backend feature extraction, clustering, and anomaly recomputation. Throws on HTTP error. */
  recompute: async (): Promise<RecomputeResult> => {
    const res = await fetch(`${API_URL}/analysis/recompute`, { method: "POST" });
    if (!res.ok) throw new Error(`recompute failed: ${res.status}`);
    return res.json() as Promise<RecomputeResult>;
  },
};
