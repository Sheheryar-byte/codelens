"use client";
import { useEffect, useRef, useState } from "react";
import { GraphResponse, GraphNode, GraphEdge } from "@/lib/api";
import { GitBranch, Filter } from "lucide-react";

interface Props {
  graph: GraphResponse | null;
  onNodeClick?: (node: GraphNode) => void;
}

const TYPE_COLORS: Record<string, string> = {
  function: "#10b981",
  class:    "#f59e0b",
  file:     "#3b82f6",
  module:   "#8b5cf6",
};

const RELATION_COLORS: Record<string, string> = {
  CALLS:      "#ef4444",
  IMPORTS:    "#3b82f6",
  CONTAINS:   "#6b7280",
  DEPENDS_ON: "#f59e0b",
};

type FilterType = "all" | "function" | "class" | "file";

export default function GraphViewer({ graph, onNodeClick }: Props) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [filter, setFilter] = useState<FilterType>("all");
  const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);
  const [hoveredNode, setHoveredNode] = useState<string | null>(null);
  const positionsRef = useRef<Map<string, { x: number; y: number; vx: number; vy: number }>>(new Map());
  const frameRef = useRef<number>(0);
  const [dimensions, setDimensions] = useState({ w: 800, h: 500 });
  const containerRef = useRef<HTMLDivElement>(null);

  const filteredNodes = graph?.nodes.filter(n => filter === "all" || n.type === filter) ?? [];
  const nodeIds = new Set(filteredNodes.map(n => n.id));
  const filteredEdges = graph?.edges.filter(e => nodeIds.has(e.source) && nodeIds.has(e.target)) ?? [];

  // Limit for performance
  const MAX_NODES = 120;
  const displayNodes = filteredNodes.slice(0, MAX_NODES);
  const displayNodeIds = new Set(displayNodes.map(n => n.id));
  const displayEdges = filteredEdges.filter(e => displayNodeIds.has(e.source) && displayNodeIds.has(e.target));

  // Init positions
  useEffect(() => {
    const pos = positionsRef.current;
    displayNodes.forEach(node => {
      if (!pos.has(node.id)) {
        pos.set(node.id, {
          x: Math.random() * (dimensions.w - 100) + 50,
          y: Math.random() * (dimensions.h - 100) + 50,
          vx: 0, vy: 0,
        });
      }
    });
  }, [displayNodes.length, dimensions]);

  // Force simulation + render
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || displayNodes.length === 0) return;
    const ctx = canvas.getContext("2d")!;

    function tick() {
      const pos = positionsRef.current;
      const k = Math.sqrt((dimensions.w * dimensions.h) / (displayNodes.length + 1));

      // Repulsion
      for (let i = 0; i < displayNodes.length; i++) {
        const pi = pos.get(displayNodes[i].id)!;
        for (let j = i + 1; j < displayNodes.length; j++) {
          const pj = pos.get(displayNodes[j].id)!;
          const dx = pi.x - pj.x, dy = pi.y - pj.y;
          const dist = Math.sqrt(dx * dx + dy * dy) || 1;
          const force = (k * k) / dist * 0.6;
          const fx = (dx / dist) * force, fy = (dy / dist) * force;
          pi.vx += fx; pi.vy += fy;
          pj.vx -= fx; pj.vy -= fy;
        }
      }

      // Attraction
      displayEdges.forEach(edge => {
        const ps = pos.get(edge.source), pt = pos.get(edge.target);
        if (!ps || !pt) return;
        const dx = pt.x - ps.x, dy = pt.y - ps.y;
        const dist = Math.sqrt(dx * dx + dy * dy) || 1;
        const force = (dist * dist) / k * 0.04;
        const fx = (dx / dist) * force, fy = (dy / dist) * force;
        ps.vx += fx; ps.vy += fy;
        pt.vx -= fx; pt.vy -= fy;
      });

      // Center gravity
      displayNodes.forEach(node => {
        const p = pos.get(node.id)!;
        p.vx += (dimensions.w / 2 - p.x) * 0.003;
        p.vy += (dimensions.h / 2 - p.y) * 0.003;
        // Damping
        p.vx *= 0.85; p.vy *= 0.85;
        p.x += p.vx; p.y += p.vy;
        // Boundary
        p.x = Math.max(20, Math.min(dimensions.w - 20, p.x));
        p.y = Math.max(20, Math.min(dimensions.h - 20, p.y));
      });

      // Draw
      ctx.clearRect(0, 0, dimensions.w, dimensions.h);
      ctx.fillStyle = "#0a0e1a";
      ctx.fillRect(0, 0, dimensions.w, dimensions.h);

      // Edges
      displayEdges.forEach(edge => {
        const ps = pos.get(edge.source), pt = pos.get(edge.target);
        if (!ps || !pt) return;
        ctx.beginPath();
        ctx.moveTo(ps.x, ps.y);
        ctx.lineTo(pt.x, pt.y);
        ctx.strokeStyle = RELATION_COLORS[edge.relation] + "55";
        ctx.lineWidth = 1;
        ctx.stroke();

        // Arrowhead
        const angle = Math.atan2(pt.y - ps.y, pt.x - ps.x);
        const r = 10;
        ctx.beginPath();
        ctx.moveTo(pt.x - r * Math.cos(angle - 0.4), pt.y - r * Math.sin(angle - 0.4));
        ctx.lineTo(pt.x, pt.y);
        ctx.lineTo(pt.x - r * Math.cos(angle + 0.4), pt.y - r * Math.sin(angle + 0.4));
        ctx.strokeStyle = RELATION_COLORS[edge.relation] + "88";
        ctx.lineWidth = 1;
        ctx.stroke();
      });

      // Nodes
      displayNodes.forEach(node => {
        const p = pos.get(node.id)!;
        const color = TYPE_COLORS[node.type] ?? "#888";
        const isHovered = hoveredNode === node.id;
        const isSelected = selectedNode?.id === node.id;
        const radius = node.type === "file" ? 7 : 5;

        ctx.beginPath();
        ctx.arc(p.x, p.y, isSelected ? radius + 4 : isHovered ? radius + 2 : radius, 0, Math.PI * 2);
        ctx.fillStyle = isSelected ? "#fff" : color;
        if (isSelected || isHovered) {
          ctx.shadowColor = color;
          ctx.shadowBlur = 12;
        } else {
          ctx.shadowBlur = 0;
        }
        ctx.fill();
        ctx.shadowBlur = 0;

        // Label for larger nodes or hovered
        if (isHovered || isSelected || node.type === "file") {
          ctx.font = "10px Inter, sans-serif";
          ctx.fillStyle = "#e0e8ff";
          ctx.textAlign = "center";
          ctx.fillText(node.name.length > 20 ? node.name.slice(0, 18) + "…" : node.name, p.x, p.y + radius + 12);
        }
      });

      frameRef.current = requestAnimationFrame(tick);
    }

    frameRef.current = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frameRef.current);
  }, [displayNodes, displayEdges, hoveredNode, selectedNode, dimensions]);

  // Mouse handlers
  function getNodeAt(x: number, y: number): GraphNode | null {
    const pos = positionsRef.current;
    for (const node of displayNodes) {
      const p = pos.get(node.id);
      if (!p) continue;
      const dx = x - p.x, dy = y - p.y;
      if (Math.sqrt(dx * dx + dy * dy) < 10) return node;
    }
    return null;
  }

  // Container resize
  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;
    const obs = new ResizeObserver(entries => {
      const { width, height } = entries[0].contentRect;
      setDimensions({ w: Math.floor(width), h: Math.floor(height) });
    });
    obs.observe(el);
    return () => obs.disconnect();
  }, []);

  if (!graph) return (
    <div style={{ display: "flex", alignItems: "center", justifyContent: "center", height: 300, color: "var(--text-muted)" }}>
      <div style={{ textAlign: "center" }}>
        <GitBranch size={40} style={{ margin: "0 auto 0.75rem", opacity: 0.4 }} />
        <p>Graph will appear once the repo is indexed</p>
      </div>
    </div>
  );

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem", height: "100%" }}>
      {/* Controls */}
      <div style={{ display: "flex", alignItems: "center", gap: "0.75rem", flexWrap: "wrap" }}>
        <Filter size={14} color="var(--text-muted)" />
        <div className="tab-bar">
          {(["all", "function", "class", "file"] as FilterType[]).map(f => (
            <button key={f} className={`tab-item ${filter === f ? "active" : ""}`} onClick={() => setFilter(f)}
              style={{ padding: "0.3rem 0.75rem", fontSize: "0.78rem" }}>
              {f}
            </button>
          ))}
        </div>
        <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", marginLeft: "auto" }}>
          {Object.entries(TYPE_COLORS).map(([t, c]) => (
            <span key={t} style={{ display: "flex", alignItems: "center", gap: "0.3rem", fontSize: "0.75rem", color: "var(--text-secondary)" }}>
              <span style={{ width: 8, height: 8, borderRadius: "50%", background: c, display: "inline-block" }} />
              {t}
            </span>
          ))}
        </div>
      </div>

      {/* Stats */}
      <div style={{ display: "flex", gap: "1rem" }}>
        {[
          { label: "Nodes", val: displayNodes.length, color: "var(--accent-blue)" },
          { label: "Edges", val: displayEdges.length, color: "var(--accent-cyan)" },
          { label: "Functions", val: graph.stats.functions, color: "var(--accent-green)" },
          { label: "Files", val: graph.stats.files, color: "var(--accent-purple)" },
        ].map(s => (
          <div key={s.label} className="glass" style={{ padding: "0.5rem 0.9rem", textAlign: "center" }}>
            <div style={{ fontWeight: 700, fontSize: "1rem", color: s.color }}>{s.val}</div>
            <div style={{ fontSize: "0.72rem", color: "var(--text-muted)" }}>{s.label}</div>
          </div>
        ))}
      </div>

      {/* Canvas */}
      <div ref={containerRef} style={{ flex: 1, borderRadius: 10, overflow: "hidden", border: "1px solid var(--border)", minHeight: 350, position: "relative" }}>
        <canvas
          ref={canvasRef}
          width={dimensions.w}
          height={dimensions.h}
          style={{ display: "block", width: "100%", height: "100%", cursor: "crosshair" }}
          onMouseMove={e => {
            const rect = canvasRef.current!.getBoundingClientRect();
            const scaleX = dimensions.w / rect.width;
            const scaleY = dimensions.h / rect.height;
            const node = getNodeAt((e.clientX - rect.left) * scaleX, (e.clientY - rect.top) * scaleY);
            setHoveredNode(node?.id ?? null);
            canvasRef.current!.style.cursor = node ? "pointer" : "crosshair";
          }}
          onClick={e => {
            const rect = canvasRef.current!.getBoundingClientRect();
            const scaleX = dimensions.w / rect.width;
            const scaleY = dimensions.h / rect.height;
            const node = getNodeAt((e.clientX - rect.left) * scaleX, (e.clientY - rect.top) * scaleY);
            if (node) { setSelectedNode(node); onNodeClick?.(node); }
          }}
        />
        {displayNodes.length >= MAX_NODES && (
          <div style={{
            position: "absolute", bottom: 8, right: 8,
            background: "rgba(10,14,26,0.85)", border: "1px solid var(--border)",
            borderRadius: 6, padding: "0.3rem 0.6rem", fontSize: "0.72rem", color: "var(--text-muted)",
          }}>Showing {MAX_NODES} of {filteredNodes.length} nodes</div>
        )}
      </div>

      {/* Selected node detail */}
      {selectedNode && (
        <div className="glass animate-fade-in" style={{ padding: "0.85rem 1rem" }}>
          <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", marginBottom: "0.3rem" }}>
            <span style={{
              width: 8, height: 8, borderRadius: "50%",
              background: TYPE_COLORS[selectedNode.type] ?? "#888",
              display: "inline-block",
            }} />
            <span style={{ fontWeight: 600, fontFamily: "monospace" }}>{selectedNode.name}</span>
            <span className={`badge badge-${selectedNode.type === "function" ? "green" : selectedNode.type === "class" ? "orange" : "blue"}`} style={{ marginLeft: "auto" }}>
              {selectedNode.type}
            </span>
          </div>
          {selectedNode.file && (
            <p style={{ color: "var(--text-muted)", fontSize: "0.78rem", margin: 0, fontFamily: "monospace" }}>
              {selectedNode.file}{selectedNode.line_start ? `:${selectedNode.line_start}` : ""}
            </p>
          )}
        </div>
      )}
    </div>
  );
}
