"use client";
import { Suspense } from "react";
import ExplorePage from "./ExplorePage";

export default function Page() {
  return (
    <Suspense fallback={
      <div style={{ minHeight: "100vh", display: "flex", alignItems: "center", justifyContent: "center", background: "var(--bg-base)", color: "var(--text-secondary)" }}>
        <div style={{ textAlign: "center" }}>
          <div className="animate-spin" style={{ width: 36, height: 36, border: "3px solid var(--border)", borderTopColor: "var(--accent-blue)", borderRadius: "50%", margin: "0 auto 1rem" }} />
          Loading explorer...
        </div>
      </div>
    }>
      <ExplorePage />
    </Suspense>
  );
}
