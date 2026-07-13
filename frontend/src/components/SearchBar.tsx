"use client";
import { useState } from "react";
import { SearchResult } from "@/lib/api";
import { Search, X, Code2, FileCode } from "lucide-react";
import { semanticSearch } from "@/lib/api";

interface Props {
  repoId: string;
  onResultClick?: (result: SearchResult) => void;
}

export default function SearchBar({ repoId, onResultClick }: Props) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<SearchResult[]>([]);
  const [loading, setLoading] = useState(false);
  const [searched, setSearched] = useState(false);

  async function handleSearch(e: React.FormEvent) {
    e.preventDefault();
    if (!query.trim()) return;
    setLoading(true);
    setSearched(false);
    try {
      const res = await semanticSearch(repoId, query.trim());
      setResults(res.results);
      setSearched(true);
    } catch { setResults([]); }
    finally { setLoading(false); }
  }

  const LANG_BADGE: Record<string, string> = {
    python: "badge-green",
    javascript: "badge-orange",
    typescript: "badge-blue",
    tsx: "badge-blue",
    java: "badge-orange",
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
      <form onSubmit={handleSearch} style={{ display: "flex", gap: "0.5rem" }}>
        <div style={{ flex: 1, position: "relative" }}>
          <Search size={15} style={{
            position: "absolute", left: "0.75rem", top: "50%", transform: "translateY(-50%)",
            color: "var(--text-muted)", pointerEvents: "none",
          }} />
          <input
            className="input"
            id="search-input"
            value={query}
            onChange={e => setQuery(e.target.value)}
            placeholder="Search code semantically…"
            style={{ paddingLeft: "2.25rem" }}
            disabled={loading}
          />
          {query && (
            <button type="button" onClick={() => { setQuery(""); setResults([]); setSearched(false); }}
              style={{ position: "absolute", right: "0.75rem", top: "50%", transform: "translateY(-50%)", background: "none", border: "none", cursor: "pointer", color: "var(--text-muted)" }}>
              <X size={14} />
            </button>
          )}
        </div>
        <button type="submit" className="btn-primary" disabled={loading || !query.trim()} style={{ flexShrink: 0 }}>
          {loading ? <span className="animate-spin" style={{ display: "inline-block", width: 14, height: 14, border: "2px solid rgba(255,255,255,0.3)", borderTopColor: "#fff", borderRadius: "50%" }} /> : <Search size={14} />}
          Search
        </button>
      </form>

      {/* Results */}
      {searched && results.length === 0 && (
        <p style={{ color: "var(--text-muted)", fontSize: "0.87rem", textAlign: "center", padding: "1rem" }}>
          No results found for "{query}"
        </p>
      )}

      <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
        {results.map((result) => (
          <div
            key={result.chunk_id}
            className="glass"
            onClick={() => onResultClick?.(result)}
            style={{ padding: "0.9rem 1rem", cursor: "pointer", transition: "border-color 0.2s, transform 0.15s" }}
            onMouseEnter={e => { (e.currentTarget as HTMLElement).style.borderColor = "var(--border-bright)"; (e.currentTarget as HTMLElement).style.transform = "translateX(2px)"; }}
            onMouseLeave={e => { (e.currentTarget as HTMLElement).style.borderColor = "var(--border)"; (e.currentTarget as HTMLElement).style.transform = "none"; }}
          >
            <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", marginBottom: "0.4rem" }}>
              <Code2 size={14} color="var(--accent-blue)" />
              <span style={{ fontWeight: 600, fontFamily: "monospace", fontSize: "0.88rem" }}>{result.name}</span>
              <span className={`badge ${LANG_BADGE[result.language] ?? "badge-purple"}`} style={{ marginLeft: "auto", fontSize: "0.7rem" }}>
                {result.language}
              </span>
              <span className="badge badge-green" style={{ fontSize: "0.7rem" }}>
                {Math.round(result.score * 100)}% match
              </span>
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: "0.4rem", marginBottom: "0.6rem" }}>
              <FileCode size={12} color="var(--text-muted)" />
              <span style={{ fontFamily: "monospace", fontSize: "0.75rem", color: "var(--text-muted)" }}>
                {result.file}:{result.line_start}–{result.line_end}
              </span>
            </div>
            <pre style={{
              margin: 0, padding: "0.6rem 0.75rem",
              background: "var(--bg-base)", borderRadius: 6,
              fontSize: "0.78rem", lineHeight: 1.6,
              maxHeight: 100, overflow: "hidden",
              color: "var(--text-secondary)",
              border: "1px solid var(--border)",
            }}>
              <code>{result.code.slice(0, 300)}{result.code.length > 300 ? "…" : ""}</code>
            </pre>
          </div>
        ))}
      </div>
    </div>
  );
}
