"use client";
import { useState, useCallback } from "react";
import { useRouter } from "next/navigation";
import { GitFork, Upload, Zap, GitBranch, Search, Brain, BarChart3, ChevronRight, Lock } from "lucide-react";
import { uploadGithubRepo, uploadZipRepo } from "@/lib/api";
import { useDropzone } from "react-dropzone";

const FEATURES = [
  { icon: Brain,     label: "Natural Language Q&A",    desc: "Ask anything about your codebase in plain English" },
  { icon: GitBranch, label: "Call & Dependency Graphs", desc: "Visualize how modules and functions connect" },
  { icon: Search,    label: "Semantic Code Search",    desc: "Find relevant code by meaning, not just keywords" },
  { icon: BarChart3, label: "Dead Code Detection",     desc: "Identify unused functions and refactoring opportunities" },
  { icon: Zap,       label: "Architecture Diagrams",   desc: "Auto-generated Graphviz architecture diagrams" },
  { icon: Upload,    label: "Onboarding Summaries",    desc: "Get a developer onboarding guide in seconds" },
];

export default function HomePage() {
  const router = useRouter();
  const [tab, setTab] = useState<"github" | "zip">("github");
  const [githubUrl, setGithubUrl] = useState("");
  const [githubToken, setGithubToken] = useState("");
  const [showToken, setShowToken] = useState(false);
  const [zipFile, setZipFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const onDrop = useCallback((files: File[]) => {
    if (files[0]) setZipFile(files[0]);
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { "application/zip": [".zip"] },
    maxFiles: 1,
  });

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      let resp;
      if (tab === "github") {
        if (!githubUrl.trim()) throw new Error("Please enter a GitHub URL");
        resp = await uploadGithubRepo(githubUrl.trim(), githubToken || undefined);
      } else {
        if (!zipFile) throw new Error("Please select a ZIP file");
        resp = await uploadZipRepo(zipFile);
      }
      router.push(`/explore?repo_id=${resp.repo_id}&task_id=${resp.task_id}`);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div style={{ minHeight: "100vh", display: "flex", flexDirection: "column" }}>
      {/* Nav */}
      <nav style={{
        display: "flex", alignItems: "center", justifyContent: "space-between",
        padding: "1rem 2rem", borderBottom: "1px solid var(--border)",
        background: "rgba(10,14,26,0.8)", backdropFilter: "blur(12px)",
        position: "sticky", top: 0, zIndex: 100,
      }}>
        <div style={{ display: "flex", alignItems: "center", gap: "0.75rem" }}>
          <div style={{
            width: 36, height: 36, borderRadius: 10,
            background: "linear-gradient(135deg,#3b82f6,#8b5cf6)",
            display: "flex", alignItems: "center", justifyContent: "center",
          }}>
            <Brain size={20} color="#fff" />
          </div>
          <span style={{ fontWeight: 800, fontSize: "1.1rem" }}>
            <span className="gradient-text-blue">Code</span>Lens AI
          </span>
        </div>
        <div style={{ display: "flex", gap: "0.5rem" }}>
          <span className="badge badge-blue">Beta</span>
          <span className="badge badge-purple">GPT-4o</span>
        </div>
      </nav>

      {/* Hero */}
      <div style={{
        flex: 1, display: "flex", flexDirection: "column",
        alignItems: "center", padding: "4rem 1.5rem 3rem",
        background: `
          radial-gradient(ellipse 80% 50% at 50% -10%, rgba(59,130,246,0.12) 0%, transparent 70%),
          radial-gradient(ellipse 60% 40% at 80% 80%, rgba(139,92,246,0.08) 0%, transparent 60%)
        `,
      }}>
        {/* Headline */}
        <div className="animate-fade-in" style={{ textAlign: "center", maxWidth: 720, marginBottom: "3rem" }}>
          <div style={{ marginBottom: "1rem" }}>
            <span className="badge badge-blue" style={{ fontSize: "0.8rem", padding: "0.3rem 1rem" }}>
              AI-Powered • Real-time Streaming • Graphviz Diagrams
            </span>
          </div>
          <h1 style={{ fontSize: "clamp(2rem,5vw,3.5rem)", lineHeight: 1.15, marginBottom: "1.25rem" }}>
            Understand Any Codebase<br />
            <span className="gradient-text-blue">In Seconds</span>
          </h1>
          <p style={{ color: "var(--text-secondary)", fontSize: "1.1rem", lineHeight: 1.7, maxWidth: 560, margin: "0 auto" }}>
            Upload a GitHub repository and ask natural language questions. CodeLens AI parses your ASTs,
            builds dependency graphs, and uses GPT-4o to explain exactly how your code works.
          </p>
        </div>

        {/* Upload Card */}
        <div className="glass animate-fade-in" style={{
          width: "100%", maxWidth: 580, padding: "2rem",
          boxShadow: "0 25px 60px rgba(0,0,0,0.4), var(--glow-blue)",
          marginBottom: "3rem",
        }}>
          {/* Tabs */}
          <div className="tab-bar" style={{ marginBottom: "1.5rem" }}>
            <button className={`tab-item ${tab === "github" ? "active" : ""}`} onClick={() => setTab("github")}>
            <GitFork size={14} style={{ marginRight: 6, verticalAlign: "middle" }} />
              GitHub URL
            </button>
            <button className={`tab-item ${tab === "zip" ? "active" : ""}`} onClick={() => setTab("zip")}>
              <Upload size={14} style={{ marginRight: 6, verticalAlign: "middle" }} />
              ZIP Upload
            </button>
          </div>

          <form onSubmit={handleSubmit}>
            {tab === "github" ? (
              <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
                <div>
                  <label style={{ display: "block", fontSize: "0.82rem", color: "var(--text-secondary)", marginBottom: "0.4rem", fontWeight: 500 }}>
                    Repository URL
                  </label>
                  <input
                    className="input"
                    placeholder="https://github.com/owner/repo"
                    value={githubUrl}
                    onChange={e => setGithubUrl(e.target.value)}
                    disabled={loading}
                    id="github-url"
                  />
                </div>
                <div>
                  <label style={{ display: "flex", alignItems: "center", gap: "0.4rem", fontSize: "0.82rem", color: "var(--text-secondary)", marginBottom: "0.4rem", fontWeight: 500 }}>
                    <Lock size={12} />
                    GitHub Token <span style={{ color: "var(--text-muted)" }}>(for private repos)</span>
                  </label>
                  <div style={{ position: "relative" }}>
                    <input
                      className="input"
                      type={showToken ? "text" : "password"}
                      placeholder="ghp_..."
                      value={githubToken}
                      onChange={e => setGithubToken(e.target.value)}
                      disabled={loading}
                      style={{ paddingRight: "5rem" }}
                    />
                    <button
                      type="button"
                      onClick={() => setShowToken(!showToken)}
                      style={{
                        position: "absolute", right: "0.75rem", top: "50%", transform: "translateY(-50%)",
                        background: "none", border: "none", color: "var(--text-muted)", cursor: "pointer",
                        fontSize: "0.75rem", fontFamily: "inherit",
                      }}
                    >{showToken ? "Hide" : "Show"}</button>
                  </div>
                </div>
              </div>
            ) : (
              <div
                {...getRootProps()}
                id="zip-dropzone"
                style={{
                  border: `2px dashed ${isDragActive ? "var(--accent-blue)" : "var(--border-bright)"}`,
                  borderRadius: 10, padding: "2.5rem 1rem",
                  textAlign: "center", cursor: "pointer",
                  transition: "all 0.2s",
                  background: isDragActive ? "rgba(59,130,246,0.07)" : "transparent",
                }}
              >
                <input {...getInputProps()} />
                <Upload size={32} color={isDragActive ? "#60a5fa" : "var(--text-muted)"} style={{ margin: "0 auto 0.75rem" }} />
                {zipFile ? (
                  <p style={{ color: "var(--accent-green)", fontWeight: 600 }}>✓ {zipFile.name}</p>
                ) : (
                  <>
                    <p style={{ color: "var(--text-secondary)", fontWeight: 500 }}>
                      {isDragActive ? "Drop it here!" : "Drag & drop a ZIP file"}
                    </p>
                    <p style={{ color: "var(--text-muted)", fontSize: "0.82rem" }}>or click to browse</p>
                  </>
                )}
              </div>
            )}

            {error && (
              <div style={{
                marginTop: "1rem", padding: "0.75rem 1rem",
                background: "rgba(239,68,68,0.1)", border: "1px solid rgba(239,68,68,0.3)",
                borderRadius: 8, color: "#f87171", fontSize: "0.87rem",
              }}>{error}</div>
            )}

            <button
              type="submit"
              className="btn-primary animate-pulse-glow"
              disabled={loading}
              style={{ width: "100%", justifyContent: "center", marginTop: "1.25rem", padding: "0.8rem" }}
              id="analyze-button"
            >
              {loading ? (
                <>
                  <span className="animate-spin" style={{ display: "inline-block", width: 16, height: 16, border: "2px solid rgba(255,255,255,0.3)", borderTopColor: "#fff", borderRadius: "50%" }} />
                  Ingesting repository...
                </>
              ) : (
                <>
                  <Zap size={16} />
                  Analyze Codebase
                  <ChevronRight size={16} />
                </>
              )}
            </button>
          </form>
        </div>

        {/* Features Grid */}
        <div style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))",
          gap: "1rem",
          width: "100%",
          maxWidth: 900,
        }}>
          {FEATURES.map(({ icon: Icon, label, desc }) => (
            <div key={label} className="glass animate-fade-in" style={{ padding: "1.25rem", transition: "border-color 0.2s, transform 0.2s" }}
              onMouseEnter={e => { (e.currentTarget as HTMLElement).style.borderColor = "var(--border-bright)"; (e.currentTarget as HTMLElement).style.transform = "translateY(-2px)"; }}
              onMouseLeave={e => { (e.currentTarget as HTMLElement).style.borderColor = "var(--border)"; (e.currentTarget as HTMLElement).style.transform = "none"; }}
            >
              <div style={{
                width: 36, height: 36, borderRadius: 8,
                background: "linear-gradient(135deg,rgba(59,130,246,0.2),rgba(139,92,246,0.2))",
                display: "flex", alignItems: "center", justifyContent: "center",
                marginBottom: "0.75rem",
              }}>
                <Icon size={18} color="#60a5fa" />
              </div>
              <p style={{ fontWeight: 600, fontSize: "0.9rem", marginBottom: "0.3rem" }}>{label}</p>
              <p style={{ color: "var(--text-muted)", fontSize: "0.8rem", lineHeight: 1.5 }}>{desc}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Footer */}
      <footer style={{
        textAlign: "center", padding: "1.5rem",
        borderTop: "1px solid var(--border)",
        color: "var(--text-muted)", fontSize: "0.8rem",
      }}>
        CodeLens AI — AI Codebase Understanding Engine &nbsp;·&nbsp; Powered by GPT-4o &amp; Tree-sitter
      </footer>
    </div>
  );
}
