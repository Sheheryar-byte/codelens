/**
 * Typed API client + SSE streaming helpers for the backend.
 * Base URL is read from NEXT_PUBLIC_API_URL env var.
 */

const BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

// ── Types ──────────────────────────────────────────────────────────────────

export interface RepoUploadResponse {
  repo_id: string;
  task_id: string;
  message: string;
}

export interface ParseStatus {
  task_id: string;
  repo_id: string;
  status: "pending" | "running" | "done" | "failed";
  progress: number;
  message: string;
  error: string | null;
}

export interface GraphNode {
  id: string;
  type: "function" | "class" | "file" | "module";
  name: string;
  file?: string;
  language?: string;
  line_start?: number;
  line_end?: number;
  metadata?: Record<string, unknown>;
}

export interface GraphEdge {
  source: string;
  target: string;
  relation: "CALLS" | "IMPORTS" | "CONTAINS" | "DEPENDS_ON";
}

export interface GraphResponse {
  repo_id: string;
  nodes: GraphNode[];
  edges: GraphEdge[];
  stats: {
    total_nodes: number;
    total_edges: number;
    functions: number;
    classes: number;
    files: number;
  };
}

export interface SearchResult {
  chunk_id: string;
  score: number;
  file: string;
  name: string;
  language: string;
  line_start: number;
  line_end: number;
  code: string;
}

export interface SearchResponse {
  repo_id: string;
  query: string;
  results: SearchResult[];
}

export interface DeadCodeItem {
  node_id: string;
  name: string;
  file: string;
  line_start: number;
  type: string;
}

export interface DeadCodeResponse {
  repo_id: string;
  dead_nodes: DeadCodeItem[];
  total: number;
}

// SSE event types
export type SSEEvent =
  | { type: "sources"; sources: Array<{ file: string; name: string; line_start: number; line_end: number; relevance: number }> }
  | { type: "token"; content: string }
  | { type: "done" };

// ── API Functions ──────────────────────────────────────────────────────────

export async function uploadGithubRepo(
  githubUrl: string,
  githubToken?: string
): Promise<RepoUploadResponse> {
  const form = new FormData();
  form.append("github_url", githubUrl);
  if (githubToken) form.append("github_token", githubToken);

  const res = await fetch(`${BASE_URL}/api/upload-repo`, {
    method: "POST",
    body: form,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail ?? `Upload failed: ${res.status}`);
  }
  return res.json();
}

export async function uploadZipRepo(zipFile: File): Promise<RepoUploadResponse> {
  const form = new FormData();
  form.append("file", zipFile);

  const res = await fetch(`${BASE_URL}/api/upload-repo`, {
    method: "POST",
    body: form,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail ?? `Upload failed: ${res.status}`);
  }
  return res.json();
}

export async function getParseStatus(taskId: string): Promise<ParseStatus> {
  const res = await fetch(`${BASE_URL}/api/parse-status/${taskId}`);
  if (!res.ok) throw new Error(`Status check failed: ${res.status}`);
  return res.json();
}

export async function getGraph(repoId: string): Promise<GraphResponse> {
  const res = await fetch(`${BASE_URL}/api/graph/${repoId}`);
  if (!res.ok) throw new Error(`Graph fetch failed: ${res.status}`);
  return res.json();
}

export async function getDeadCode(repoId: string): Promise<DeadCodeResponse> {
  const res = await fetch(`${BASE_URL}/api/graph/${repoId}/dead-code`);
  if (!res.ok) throw new Error(`Dead code fetch failed: ${res.status}`);
  return res.json();
}

export async function semanticSearch(
  repoId: string,
  query: string,
  topK = 10
): Promise<SearchResponse> {
  const params = new URLSearchParams({ repo_id: repoId, query, top_k: String(topK) });
  const res = await fetch(`${BASE_URL}/api/search?${params}`);
  if (!res.ok) throw new Error(`Search failed: ${res.status}`);
  return res.json();
}

export function getDiagramUrl(repoId: string, focus?: string, format = "svg"): string {
  const params = new URLSearchParams({ format });
  if (focus) params.set("focus", focus);
  return `${BASE_URL}/api/diagram/${repoId}?${params}`;
}

/**
 * Stream a query response via SSE.
 * Calls onEvent for each parsed SSE event.
 */
export async function streamQuery(
  repoId: string,
  question: string,
  mode: "hybrid" | "graph" | "vector",
  onEvent: (event: SSEEvent) => void,
  signal?: AbortSignal
): Promise<void> {
  const res = await fetch(`${BASE_URL}/api/query`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ repo_id: repoId, question, mode }),
    signal,
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail ?? `Query failed: ${res.status}`);
  }

  const reader = res.body!.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    const lines = buffer.split("\n");
    buffer = lines.pop() ?? "";

    for (const line of lines) {
      if (line.startsWith("data: ")) {
        try {
          const event = JSON.parse(line.slice(6)) as SSEEvent;
          onEvent(event);
        } catch {
          // Ignore malformed events
        }
      }
    }
  }
}
