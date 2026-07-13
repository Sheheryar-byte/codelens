"use client";
import { useState, useEffect } from "react";
import { getDiagramUrl } from "@/lib/api";
import { Network, Download, ZoomIn, ZoomOut, RefreshCw } from "lucide-react";

interface Props {
  repoId: string;
}

export default function DiagramViewer({ repoId }: Props) {
  const [focus, setFocus] = useState("");
  const [format, setFormat] = useState<"svg" | "png">("svg");
  const [svgContent, setSvgContent] = useState<string>("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [zoom, setZoom] = useState(1);

  async function loadDiagram() {
    setLoading(true);
    setError("");
    try {
      const url = getDiagramUrl(repoId, focus || undefined, format);
      const res = await fetch(url);
      if (!res.ok) throw new Error(`Diagram generation failed (${res.status})`);
      if (format === "svg") {
        const text = await res.text();
        setSvgContent(text);
      } else {
        const blob = await res.blob();
        const objectUrl = URL.createObjectURL(blob);
        setSvgContent(objectUrl);
      }
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  function handleDownload() {
    const url = getDiagramUrl(repoId, focus || undefined, format);
    const a = document.createElement("a");
    a.href = url;
    a.download = `diagram.${format}`;
    a.click();
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "1rem", height: "100%" }}>
      {/* Controls */}
      <div style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap", alignItems: "flex-end" }}>
        <div style={{ flex: 1, minWidth: 200 }}>
          <label style={{ display: "block", fontSize: "0.78rem", color: "var(--text-muted)", marginBottom: "0.3rem" }}>
            Focus on (optional)
          </label>
          <input
            className="input"
            placeholder="Function or class name…"
            value={focus}
            onChange={e => setFocus(e.target.value)}
            style={{ fontSize: "0.85rem" }}
          />
        </div>
        <div className="tab-bar" style={{ height: "fit-content" }}>
          <button className={`tab-item ${format === "svg" ? "active" : ""}`} onClick={() => setFormat("svg")} style={{ fontSize: "0.78rem", padding: "0.35rem 0.75rem" }}>SVG</button>
          <button className={`tab-item ${format === "png" ? "active" : ""}`} onClick={() => setFormat("png")} style={{ fontSize: "0.78rem", padding: "0.35rem 0.75rem" }}>PNG</button>
        </div>
        <button className="btn-primary" onClick={loadDiagram} disabled={loading} style={{ height: "fit-content" }}>
          {loading ? <RefreshCw size={14} className="animate-spin" /> : <Network size={14} />}
          Generate
        </button>
        {svgContent && (
          <>
            <button className="btn-secondary" onClick={() => setZoom(z => Math.min(z + 0.2, 3))} style={{ padding: "0.5rem 0.6rem" }}>
              <ZoomIn size={14} />
            </button>
            <button className="btn-secondary" onClick={() => setZoom(z => Math.max(z - 0.2, 0.3))} style={{ padding: "0.5rem 0.6rem" }}>
              <ZoomOut size={14} />
            </button>
            <button className="btn-secondary" onClick={handleDownload} style={{ padding: "0.5rem 0.6rem" }}>
              <Download size={14} />
            </button>
          </>
        )}
      </div>

      {error && (
        <div style={{
          padding: "0.75rem 1rem",
          background: "rgba(239,68,68,0.1)", border: "1px solid rgba(239,68,68,0.3)",
          borderRadius: 8, color: "#f87171", fontSize: "0.87rem",
        }}>{error}</div>
      )}

      {/* Diagram display */}
      <div style={{
        flex: 1, border: "1px solid var(--border)", borderRadius: 10,
        background: "var(--bg-surface)", overflow: "auto",
        display: "flex", alignItems: "flex-start", justifyContent: "flex-start",
        minHeight: 400,
      }}>
        {loading && (
          <div style={{ display: "flex", alignItems: "center", justifyContent: "center", width: "100%", height: 400, gap: "0.75rem", color: "var(--text-muted)" }}>
            <RefreshCw size={20} style={{ animation: "spin 1s linear infinite" }} />
            Generating architecture diagram…
          </div>
        )}
        {!loading && !svgContent && !error && (
          <div style={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", width: "100%", height: 400, color: "var(--text-muted)" }}>
            <Network size={48} style={{ marginBottom: "1rem", opacity: 0.3 }} />
            <p>Click "Generate" to create an architecture diagram</p>
          </div>
        )}
        {!loading && svgContent && (
          <div
            style={{ transform: `scale(${zoom})`, transformOrigin: "top left", transition: "transform 0.2s", padding: "1rem" }}
          >
            {format === "svg" ? (
              <div dangerouslySetInnerHTML={{ __html: svgContent }} />
            ) : (
              <img src={svgContent} alt="Architecture diagram" style={{ maxWidth: "100%" }} />
            )}
          </div>
        )}
      </div>

      {/* Legend */}
      <div className="glass" style={{ padding: "0.75rem 1rem" }}>
        <p style={{ fontSize: "0.75rem", color: "var(--text-muted)", marginBottom: "0.4rem", fontWeight: 600 }}>Legend</p>
        <div style={{ display: "flex", gap: "1rem", flexWrap: "wrap" }}>
          {[
            { color: "#4A90D9", label: "File" },
            { color: "#50C878", label: "Function" },
            { color: "#FF8C42", label: "Class" },
            { color: "#9B59B6", label: "Module" },
          ].map(({ color, label }) => (
            <span key={label} style={{ display: "flex", alignItems: "center", gap: "0.35rem", fontSize: "0.78rem", color: "var(--text-secondary)" }}>
              <span style={{ width: 10, height: 10, borderRadius: 2, background: color, display: "inline-block" }} />
              {label}
            </span>
          ))}
          <div className="divider" style={{ margin: 0, width: 1, height: 16, background: "var(--border)" }} />
          {[
            { color: "#E74C3C", label: "CALLS" },
            { color: "#3498DB", label: "IMPORTS" },
            { color: "#95A5A6", label: "CONTAINS" },
          ].map(({ color, label }) => (
            <span key={label} style={{ display: "flex", alignItems: "center", gap: "0.35rem", fontSize: "0.78rem", color: "var(--text-secondary)" }}>
              <span style={{ width: 16, height: 2, background: color, display: "inline-block" }} />
              {label}
            </span>
          ))}
        </div>
      </div>
    </div>
  );
}
