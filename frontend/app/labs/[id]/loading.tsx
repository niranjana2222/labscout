import { ViewTransition } from "react";

// Shown instantly while the lab page loads, so clicks never feel stuck.
export default function Loading() {
  return (
    <ViewTransition enter="page-in" exit="page-out" default="none">
      <div>
        <header className="hero"><div className="wrap">
          <div className="sk" style={{ width: 90, height: 16, opacity: 0.5 }} />
          <div className="sk" style={{ width: "min(420px, 80%)", height: 44, marginTop: 14 }} />
          <div className="sk" style={{ width: "min(300px, 60%)", height: 16, marginTop: 12, opacity: 0.6 }} />
        </div></header>
        <main className="wrap" style={{ maxWidth: 820, padding: "24px 20px 40px", display: "grid", gap: 14 }}>
          {[100, 92, 96, 70].map((w, i) => <div key={i} className="sk light" style={{ width: `${w}%`, height: 18 }} />)}
          <div className="sk light" style={{ height: 160, borderRadius: 14 }} />
        </main>
      </div>
    </ViewTransition>
  );
}
