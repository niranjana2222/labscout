import { ViewTransition } from "react";
import Link from "next/link";
import { notFound } from "next/navigation";
import { JOIN_LABEL, getLab } from "@/lib/api";
import CopyEmail from "./CopyEmail";

export const dynamic = "force-dynamic";

export default async function LabPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const lab = await getLab(id).catch(() => null);
  if (!lab) notFound();
  const recent = lab.papers.filter(p => p.kind === "recent");
  const key = lab.papers.filter(p => p.kind === "key");
  const name = encodeURIComponent(lab.pi);

  return (
    <ViewTransition enter="page-in" exit="page-out" default="none">
    <div>
      <header className="hero"><div className="wrap">
        <Link href="/" style={{ color: "#cfe0f3" }}>← All labs</Link>
        <ViewTransition name={`pi-${lab.id}`} share="morph" default="none"><h1 style={{ marginTop: 10 }}>{lab.pi}</h1></ViewTransition>
        <p>{lab.title} · {lab.dept} · {lab.group}</p>
      </div></header>
      <main className="wrap" style={{ maxWidth: 820, padding: "24px 20px 40px", display: "grid", gap: 24 }}>
        <section>
          <h2>What they work on</h2>
          <p>{lab.summary}</p>
          <div className="tags">{[...lab.areas, ...lab.centers].map(t => <span key={t} className="tag">{t}</span>)}</div>
        </section>

        {lab.join && <section className="join">
          <h2>How to join</h2>
          <span className={`jb ${lab.join.status}`}>{JOIN_LABEL[lab.join.status]}</span>
          <p>{lab.join.summary}</p>
          {lab.join.steps.length > 0 && <><h3>Steps</h3><ol>{lab.join.steps.map(s => <li key={s}>{s}</li>)}</ol></>}
          {lab.join.signals.length > 0 && <><h3>What they look for / signals</h3><ul>{lab.join.signals.map(s => <li key={s}>{s}</li>)}</ul></>}
          {lab.join.avoid.length > 0 && <><h3>Avoid</h3><ul>{lab.join.avoid.map(s => <li key={s}>{s}</li>)}</ul></>}
          <div style={{ display: "flex", flexWrap: "wrap", gap: 10 }}>
            {lab.join.links.map(x => <a key={x.url} className="lab" href={x.url} target="_blank" rel="noopener">{x.label}</a>)}
          </div>
          <p className="muted">{lab.join.source ? <>From <a href={lab.join.source} target="_blank" rel="noopener">their page</a>, checked {lab.join.checked}. Policies change each semester, so re-check before applying.</> : `Checked ${lab.join.checked}.`}</p>
        </section>}

        <section>
          <h2>Recent papers</h2>
          {recent.length ? recent.map(p => (
            <div key={p.title} className="paper">
              <b>{p.url ? <a href={p.url} target="_blank" rel="noopener">{p.title}</a> : p.title} {p.year && `(${p.year})`}</b>
              <div className="muted">{p.summary || "No abstract available."}</div>
            </div>
          )) : <p className="muted">Not fetched yet. Run <code>python -m app.ingest refresh</code>.</p>}
        </section>

        {key.length > 0 && <section>
          <h2>Landmark papers</h2>
          {key.map(p => (
            <div key={p.title} className="paper"><b>{p.title} ({p.year})</b><div className="muted">{p.summary}</div></div>
          ))}
        </section>}

        <section>
          <h2>PhD students to reach out to</h2>
          {lab.students.length > 0 && <ul>
            {lab.students.map(s => (
              <li key={s.name}>
                {s.url ? <a href={s.url} target="_blank" rel="noopener"><b>{s.name}</b></a> : s.name}
                {s.note && <span className="muted"> · {s.note}</span>}
              </li>
            ))}
          </ul>}
          {lab.roster_url
            ? <p className="muted">{lab.roster_note} Source: <a href={lab.roster_url} target="_blank" rel="noopener">lab roster</a>. Find each student&apos;s email on their own site.</p>
            : <p className="muted">No roster checked yet. Look for a People page on the lab site, or email a co-author of a recent paper.</p>}
        </section>

        <section style={{ display: "flex", flexWrap: "wrap", gap: 10 }}>
          <a className="lab" href={`https://scholar.google.com/scholar?q=author%3A%22${name}%22`} target="_blank" rel="noopener">Google Scholar</a>
          <a className="lab" href="https://urapprojects.berkeley.edu/" target="_blank" rel="noopener">URAP listings</a>
        </section>

        <section>
          <h2>Cold-email starter</h2>
          <CopyEmail text={lab.email_starter} />
        </section>
      </main>
    </div>
    </ViewTransition>
  );
}
