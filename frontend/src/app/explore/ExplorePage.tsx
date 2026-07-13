"use client";
import { useEffect, useState, useCallback } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import {
  getParseStatus, getGraph, getDeadCode,
  ParseStatus, GraphResponse, DeadCodeResponse, GraphNode,
} from "@/lib/api";
import StatusBadge from "@/components/StatusBadge";
import GraphViewer from "@/components/GraphViewer";
import QueryBox from "@/components/QueryBox";
import SearchBar from "@/components/SearchBar";
import DiagramViewer from "@/components/DiagramViewer";
import { Brain, GitBranch, Search, Network, AlertTriangle, ArrowLeft, Copy, CheckCheck } from "lucide-react";

type ActiveTab = "ask" | "graph" | "search" | "diagram" | "dead-code";

export default function ExplorePage() {
  const params = useSearchParams();
  const router = useRouter();
  const repoId = params.get("repo_id") ?? "";
  const taskId = params.get("task_id") ?? "";

  const [status, setStatus] = useState<ParseStatus | null>(null);
  const [graph, setGraph] = useState<GraphResponse | null>(null);
  const [deadCode, setDeadCode] = useState<DeadCodeResponse | null>(null);
  const [activeTab, setActiveTab] = useState<ActiveTab>("ask");
  const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);
  const [copied, setCopied] = useState(false);

  // Poll parse status
  useEffect(() => {
    if (!taskId) return;
    let interval: ReturnType<typeof setInterval>;

    async function poll() {
      try {
        const s = await getParseStatus(taskId);
        setStatus(s);
        if (s.status === "done") {
          clearInterval(interval);
          try {
            const g = await getGraph(repoId);
            setGraph(g);
          } catch { /* ignore */ }
        } else if (s.status === "failed") {
          clearInterval(interval);
        }
      } catch { /* ignore */ }
    }

    poll();
    interval = setInterval(poll, 2000);
    return () => clearInterval(interval);
  }, [taskId, repoId]);

  async function loadDeadCode() {
    if (deadCode) return;
    try {
      const d = await getDeadCode(repoId);
      setDeadCode(d);
    } catch { /* ignore */ }
  }

  function copyRepoId() {
    navigator.clipboard.writeText(repoId);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }

  const isReady = status?.status === "done";

  const TABS: { id: ActiveTab; label: string; icon: React.ElementType }[] = [
    { id: "ask",       label: "Ask AI",    icon: Brain },
    { id: "graph",     label: "Graph",     icon: GitBranch },
    { id: "search",    label: "Search",    icon: Search },
    { id: "diagram",   label: "Diagram",   icon: Network },
    { id: "dead-code", label: "Dead Code", icon: AlertTriangle },
  ];

  return (
    <div style={{ minHeight: "100vh", display: "flex", flexDirection: "column", background: "var(--bg-base)" }}>
      {/* Top bar */}
      <nav style={{
        display: "flex", alignItems: "center", gap: "1rem",
        padding: "0.85rem 1.5rem",
        borderBottom: "1px solid var(--border)",
        background: "rgba(10,14,26,0.9)", backdropFilter: "blur(12px)",
        position: "sticky", top: 0, zIndex: 100,
      }}>
        <button className="btn-secondary" onClick={() => router.push("/")} style={{ padding: "0.45rem 0.75rem", fontSize: "0.82rem" }}>
          <ArrowLeft size={14} />
          Home
        </button>
        <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
          <div style={{
            width: 30, height: 30, borderRadius: 8,
            background: "linear-gradient(135deg,#3b82f6,#8b5cf6)",
            display: "flex", alignItems: "center", justifyContent: "center",
          }}>
            <Brain size={16} color="#fff" />
          </div>
          <span style={{ fontWeight: 800 }}>
            <span className="gradient-text-blue">Code</span>Lens AI
          </span>
        </div>
        <div style={{ width: 1, height: 24, background: "var(--border)", margin: "0 0.25rem" }} />
        <div style={{ display: "flex", alignItems: "center", gap: "0.4rem" }}>
          <span style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>Repo ID:</span>
          <code style={{ fontSize: "0.78rem", color: "var(--text-secondary)", background: "var(--bg-card)", padding: "0.2rem 0.5rem", borderRadius: 5 }}>
            {repoId.slice(0, 8)}…
          </code>
          <button onClick={copyRepoId} style={{ background: "none", border: "none", cursor: "pointer", color: "var(--text-muted)", padding: 0 }}>
            {copied ? <CheckCheck size={13} color="var(--accent-green)" /> : <Copy size={13} />}
          </button>
        </div>
        <div style={{ marginLeft: "auto", display: "flex", gap: "0.5rem" }}>
          {status && (
            <span className={`badge ${status.status === "done" ? "badge-green" : status.status === "failed" ? "badge-red" : "badge-blue"}`}>
              {status.status}
            </span>
          )}
          {graph && <span className="badge badge-purple">{graph.stats.total_nodes} nodes</span>}
        </div>
      </nav>

      <div style={{ flex: 1, display: "flex", flexDirection: "column", padding: "1.25rem", gap: "1.25rem", maxWidth: 1400, margin: "0 auto", width: "100%" }}>
        {/* Status */}
        {(!isReady || !graph) && <StatusBadge status={status} loading={!status} />}

        {/* Tab bar */}
        <div className="tab-bar" style={{ alignSelf: "flex-start" }}>
          {TABS.map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              className={`tab-item ${activeTab === id ? "active" : ""}`}
              disabled={!isReady}
              onClick={() => { setActiveTab(id); if (id === "dead-code") loadDeadCode(); }}
              style={{ opacity: !isReady ? 0.4 : 1 }}
            >
              <Icon size={13} style={{ marginRight: 5, verticalAlign: "middle" }} />
              {label}
            </button>
          ))}
        </div>

        {/* Content */}
        {isReady && (
          <div className="animate-fade-in" style={{ flex: 1 }}>
            {activeTab === "ask" && (
              <div className="glass" style={{ padding: "1.5rem", minHeight: 500 }}>
                <h2 style={{ fontSize: "1rem", marginBottom: "1.25rem", display: "flex", alignItems: "center", gap: "0.5rem" }}>
                  <Brain size={18} color="var(--accent-blue)" /> Ask AI about this codebase
                </h2>
                <QueryBox repoId={repoId} />
              </div>
            )}
            {activeTab === "graph" && (
              <div className="glass" style={{ padding: "1.5rem", minHeight: 600 }}>
                <h2 style={{ fontSize: "1rem", marginBottom: "1.25rem", display: "flex", alignItems: "center", gap: "0.5rem" }}>
                  <GitBranch size={18} color="var(--accent-cyan)" /> Dependency & Call Graph
                </h2>
                <GraphViewer graph={graph} onNodeClick={node => setSelectedNode(node)} />
              </div>
            )}
            {activeTab === "search" && (
              <div className="glass" style={{ padding: "1.5rem", minHeight: 500 }}>
                <h2 style={{ fontSize: "1rem", marginBottom: "1.25rem", display: "flex", alignItems: "center", gap: "0.5rem" }}>
                  <Search size={18} color="var(--accent-purple)" /> Semantic Code Search
                </h2>
                <SearchBar repoId={repoId} />
              </div>
            )}
            {activeTab === "diagram" && (
              <div className="glass" style={{ padding: "1.5rem", minHeight: 600 }}>
                <h2 style={{ fontSize: "1rem", marginBottom: "1.25rem", display: "flex", alignItems: "center", gap: "0.5rem" }}>
                  <Network size={18} color="var(--accent-orange)" /> Architecture Diagram
                </h2>
                <DiagramViewer repoId={repoId} />
              </div>
            )}
            {activeTab === "dead-code" && (
              <div className="glass" style={{ padding: "1.5rem", minHeight: 400 }}>
                <h2 style={{ fontSize: "1rem", marginBottom: "1.25rem", display: "flex", alignItems: "center", gap: "0.5rem" }}>
                  <AlertTriangle size={18} color="var(--accent-orange)" /> Dead Code Analysis
                  {deadCode && <span className="badge badge-orange" style={{ marginLeft: "auto" }}>{deadCode.total} found</span>}
                </h2>
                {!deadCode ? (
                  <div style={{ display: "flex", alignItems: "center", justifyContent: "center", height: 200, color: "var(--text-muted)" }}>
                    <span className="animate-spin" style={{ display: "inline-block", width: 20, height: 20, border: "2px solid var(--border)", borderTopColor: "var(--accent-orange)", borderRadius: "50%", marginRight: "0.75rem" }} />
                    Analyzing…
                  </div>
                ) : deadCode.dead_nodes.length === 0 ? (
                  <div style={{ textAlign: "center", padding: "2rem", color: "var(--accent-green)" }}>✓ No dead code found!</div>
                ) : (
                  <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
                    {deadCode.dead_nodes.map(item => (
                      <div key={item.node_id} className="glass" style={{ padding: "0.85rem 1rem", display: "flex", alignItems: "center", gap: "1rem" }}>
                        <AlertTriangle size={14} color="var(--accent-orange)" style={{ flexShrink: 0 }} />
                        <div style={{ flex: 1 }}>
                          <span style={{ fontWeight: 600, fontFamily: "monospace", fontSize: "0.9rem" }}>{item.name}</span>
                          <span style={{ color: "var(--text-muted)", marginLeft: "0.75rem", fontSize: "0.78rem", fontFamily: "monospace" }}>
                            {item.file}:{item.line_start}
                          </span>
                        </div>
                        <span className="badge badge-orange">{item.type}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        )}

        {!isReady && status?.status !== "failed" && (
          <div style={{ textAlign: "center", color: "var(--text-muted)", padding: "3rem 1rem" }}>
            <Brain size={48} style={{ margin: "0 auto 1rem", opacity: 0.3 }} />
            <p>Waiting for indexing to complete…</p>
          </div>
        )}
      </div>
    </div>
  );
}
