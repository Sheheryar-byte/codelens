"use client";
import { useState, useRef, useEffect } from "react";
import { Send, StopCircle, Zap, RotateCcw } from "lucide-react";
import { streamQuery } from "@/lib/api";

interface Source {
  file: string;
  name: string;
  line_start: number;
  line_end: number;
  relevance: number;
}

interface Props {
  repoId: string;
}

const EXAMPLE_QUERIES = [
  "How does authentication work?",
  "What are the main entry points?",
  "Explain the data flow in this app.",
  "Which functions are called most often?",
  "How is error handling implemented?",
];

type Mode = "hybrid" | "graph" | "vector";

export default function QueryBox({ repoId }: Props) {
  const [question, setQuestion] = useState("");
  const [mode, setMode] = useState<Mode>("hybrid");
  const [answer, setAnswer] = useState("");
  const [sources, setSources] = useState<Source[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const abortRef = useRef<AbortController | null>(null);
  const answerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (answerRef.current) {
      answerRef.current.scrollTop = answerRef.current.scrollHeight;
    }
  }, [answer]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!question.trim() || loading) return;
    setAnswer("");
    setSources([]);
    setError("");
    setLoading(true);

    abortRef.current = new AbortController();
    try {
      await streamQuery(repoId, question.trim(), mode, (event) => {
        if (event.type === "sources") setSources(event.sources);
        else if (event.type === "token") setAnswer(prev => prev + event.content);
      }, abortRef.current.signal);
    } catch (err: any) {
      if (err.name !== "AbortError") setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  function handleStop() {
    abortRef.current?.abort();
    setLoading(false);
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "1rem", height: "100%" }}>
      {/* Mode selector */}
      <div style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
        <span style={{ fontSize: "0.78rem", color: "var(--text-muted)", fontWeight: 500 }}>Mode:</span>
        {(["hybrid", "graph", "vector"] as Mode[]).map(m => (
          <button
            key={m}
            onClick={() => setMode(m)}
            className={`tab-item ${mode === m ? "active" : ""}`}
            style={{ padding: "0.3rem 0.8rem", fontSize: "0.78rem" }}
          >
            {m}
          </button>
        ))}
      </div>

      {/* Example queries */}
      {!answer && (
        <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
          {EXAMPLE_QUERIES.map(q => (
            <button
              key={q}
              onClick={() => setQuestion(q)}
              style={{
                padding: "0.3rem 0.75rem",
                background: "var(--bg-card)",
                border: "1px solid var(--border)",
                borderRadius: 99,
                color: "var(--text-secondary)",
                fontSize: "0.78rem",
                cursor: "pointer",
                transition: "all 0.2s",
              }}
              onMouseEnter={e => { (e.currentTarget as HTMLElement).style.borderColor = "var(--accent-blue)"; (e.currentTarget as HTMLElement).style.color = "#60a5fa"; }}
              onMouseLeave={e => { (e.currentTarget as HTMLElement).style.borderColor = "var(--border)"; (e.currentTarget as HTMLElement).style.color = "var(--text-secondary)"; }}
            >
              {q}
            </button>
          ))}
        </div>
      )}

      {/* Input form */}
      <form onSubmit={handleSubmit} style={{ display: "flex", gap: "0.5rem" }}>
        <input
          className="input"
          value={question}
          onChange={e => setQuestion(e.target.value)}
          placeholder="Ask anything about this codebase..."
          disabled={loading}
          id="query-input"
          style={{ flex: 1 }}
        />
        {loading ? (
          <button type="button" onClick={handleStop} className="btn-secondary" style={{ flexShrink: 0 }}>
            <StopCircle size={16} />
            Stop
          </button>
        ) : (
          <button type="submit" className="btn-primary" disabled={!question.trim()} style={{ flexShrink: 0 }}>
            <Send size={15} />
            Ask
          </button>
        )}
      </form>

      {/* Error */}
      {error && (
        <div style={{
          padding: "0.75rem 1rem",
          background: "rgba(239,68,68,0.1)", border: "1px solid rgba(239,68,68,0.3)",
          borderRadius: 8, color: "#f87171", fontSize: "0.87rem",
        }}>{error}</div>
      )}

      {/* Sources */}
      {sources.length > 0 && (
        <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
          <span style={{ fontSize: "0.78rem", color: "var(--text-muted)", alignSelf: "center" }}>Sources:</span>
          {sources.slice(0, 6).map((s, i) => (
            <span key={i} className="badge badge-blue" style={{ fontFamily: "monospace", fontSize: "0.72rem" }}>
              {s.file.split("/").pop()}:{s.line_start} · {Math.round(s.relevance * 100)}%
            </span>
          ))}
        </div>
      )}

      {/* Answer stream */}
      {(answer || loading) && (
        <div
          ref={answerRef}
          className="glass"
          style={{
            flex: 1, overflowY: "auto", padding: "1.25rem",
            fontSize: "0.9rem", lineHeight: 1.75,
            color: "var(--text-primary)",
            whiteSpace: "pre-wrap",
            minHeight: 200, maxHeight: 500,
          }}
        >
          <span dangerouslySetInnerHTML={{ __html: formatAnswer(answer) }} />
          {loading && <span className="cursor-blink" />}
        </div>
      )}

      {answer && !loading && (
        <button
          className="btn-secondary"
          onClick={() => { setAnswer(""); setSources([]); setQuestion(""); }}
          style={{ alignSelf: "flex-start", fontSize: "0.8rem", padding: "0.4rem 0.9rem" }}
        >
          <RotateCcw size={13} />
          New question
        </button>
      )}
    </div>
  );
}

function formatAnswer(text: string): string {
  // Basic markdown: code blocks, bold, inline code
  return text
    .replace(/```(\w*)\n([\s\S]*?)```/g, (_, lang, code) =>
      `<pre><code class="lang-${lang}">${escHtml(code.trim())}</code></pre>`)
    .replace(/`([^`]+)`/g, (_, c) => `<code style="background:var(--bg-surface);padding:0.1em 0.35em;border-radius:4px;color:var(--accent-cyan)">${escHtml(c)}</code>`)
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/^### (.+)$/gm, '<h3 style="font-size:1rem;margin:1rem 0 0.25rem;color:var(--text-primary)">$1</h3>')
    .replace(/^## (.+)$/gm, '<h2 style="font-size:1.1rem;margin:1rem 0 0.25rem;color:var(--text-primary)">$1</h2>')
    .replace(/\n/g, "<br/>");
}

function escHtml(s: string) {
  return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}
