"use client";
import { useEffect, useRef, useState } from "react";
import { ParseStatus } from "@/lib/api";
import { Loader2, CheckCircle2, XCircle, Clock } from "lucide-react";

interface Props {
  status: ParseStatus | null;
  loading?: boolean;
}

const STATUS_CONFIG = {
  pending:  { color: "var(--accent-orange)", icon: Clock,         label: "Queued" },
  running:  { color: "var(--accent-blue)",   icon: Loader2,       label: "Processing" },
  done:     { color: "var(--accent-green)",  icon: CheckCircle2,  label: "Ready" },
  failed:   { color: "var(--accent-red)",    icon: XCircle,       label: "Failed" },
};

export default function StatusBadge({ status, loading }: Props) {
  if (!status && !loading) return null;

  const cfg = status ? STATUS_CONFIG[status.status] : STATUS_CONFIG.pending;
  const Icon = cfg.icon;
  const spin = status?.status === "running" || loading;

  return (
    <div className="glass" style={{ padding: "1rem 1.25rem" }}>
      <div style={{ display: "flex", alignItems: "center", gap: "0.75rem", marginBottom: "0.75rem" }}>
        <Icon
          size={18}
          color={cfg.color}
          style={{ animation: spin ? "spin 1s linear infinite" : "none", flexShrink: 0 }}
        />
        <span style={{ fontWeight: 600, fontSize: "0.9rem", color: cfg.color }}>{cfg.label}</span>
        {status && (
          <span style={{ marginLeft: "auto", color: "var(--text-muted)", fontSize: "0.8rem" }}>
            {status.progress}%
          </span>
        )}
      </div>

      {status && (
        <>
          <div className="progress-bar" style={{ marginBottom: "0.6rem" }}>
            <div className="progress-bar-fill" style={{ width: `${status.progress}%` }} />
          </div>
          <p style={{ color: "var(--text-secondary)", fontSize: "0.82rem", margin: 0 }}>
            {status.message}
          </p>
          {status.error && (
            <p style={{ color: "var(--accent-red)", fontSize: "0.82rem", marginTop: "0.4rem" }}>
              {status.error}
            </p>
          )}
        </>
      )}
    </div>
  );
}
