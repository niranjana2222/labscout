"use client";
import { ViewTransition, useEffect, useState } from "react";
import Link from "next/link";
import { JOIN_LABEL, getMeta, listLabs, matchLabs, type Lab, type Match, type Meta } from "@/lib/api";

export default function Home() {
  const [meta, setMeta] = useState<Meta | null>(null);
  const [q, setQ] = useState("");
  const [area, setArea] = useState("");
  const [center, setCenter] = useState("");
  const [join, setJoin] = useState("");
  const [labs, setLabs] = useState<Lab[]>([]);
  const [interests, setInterests] = useState("");
  const [matches, setMatches] = useState<Match[] | null>(null);
  const [err, setErr] = useState("");

  useEffect(() => { getMeta().then(setMeta).catch(e => setErr(String(e))); }, []);
  useEffect(() => {
    const t = setTimeout(() => listLabs({ q, area, center, join }).then(r => setLabs(r.items)).catch(e => setErr(String(e))), 200);
    return () => clearTimeout(t);
  }, [q, area, center, join]);

  async function onMatch(e: React.FormEvent) {
    e.preventDefault();
    if (interests.trim().length < 2) return;
    try { setMatches(await matchLabs(interests, 12)); } catch (e) { setErr(String(e)); }
  }

  const shown: (Lab & { m?: Match })[] = matches
    ? matches.map(m => ({ ...m.lab, m })).filter(l => (!area || l.areas.includes(area)) && (!center || l.centers.includes(center)) && (!join || l.join_status === join))
    : labs;
  const top = matches?.[0]?.score || 1;

  return (
    <ViewTransition enter="page-in" exit="page-out" default="none">
    <div>
      <header className="hero"><div className="wrap">
        <h1>Find your <span>Berkeley lab</span></h1>
        <p>{meta ? `${meta.lab_count} EECS research groups.` : "Loading labs…"} Match them to what you care about.</p>
        <form onSubmit={onMatch}>
          <label htmlFor="interests">What do you want to work on?</label>
          <textarea id="interests" value={interests} onChange={e => setInterests(e.target.value)}
            placeholder="e.g. mechanistic interpretability, detecting deception in LLMs" />
          <div style={{ display: "flex", gap: 10 }}>
            <button type="submit">Match me</button>
            {matches && <button type="button" onClick={() => setMatches(null)} style={{ background: "transparent", color: "#fff", border: "1px solid #5b80a8" }}>Clear</button>}
          </div>
        </form>
      </div></header>

      <main className="wrap">
        <div className="bar">
          <input type="search" aria-label="Search" placeholder="Search labs, people, papers" value={q} onChange={e => setQ(e.target.value)} disabled={!!matches} />
          <select aria-label="Area" value={area} onChange={e => setArea(e.target.value)}>
            <option value="">All areas</option>{meta?.areas.map(a => <option key={a}>{a}</option>)}
          </select>
          <select aria-label="Center" value={center} onChange={e => setCenter(e.target.value)}>
            <option value="">All centers</option>{meta?.centers.map(c => <option key={c}>{c}</option>)}
          </select>
          <select aria-label="Joining info" value={join} onChange={e => setJoin(e.target.value)}>
            <option value="">Any joining status</option>
            {(["undergrad", "closed", "grad_only", "none"] as const).map(s => <option key={s} value={s}>{JOIN_LABEL[s]}</option>)}
          </select>
        </div>
        {err && <p role="alert">Couldn&apos;t reach the API ({err}). Is the backend running?</p>}
        <p className="muted">{shown.length} labs{matches ? ", ranked by match" : ""}</p>
        <div className="grid">
          {shown.map((l, i) => (
            <Link key={l.id} href={`/labs/${l.id}`} className="lab" style={{ "--i": Math.min(i, 12) } as React.CSSProperties}>
              <ViewTransition name={`pi-${l.id}`} share="morph" default="none"><h3>{l.pi}</h3></ViewTransition>
              <span className={`jb ${l.join_status}`}>{JOIN_LABEL[l.join_status]}</span>
              <div className="muted">{l.group} · {l.dept}</div>
              {l.m && <>
                <div className="meter"><i style={{ width: `${Math.round(100 * l.m.score / top)}%` }} /></div>
                <div className="muted">Matched on <b>{l.m.matched_on.join(", ")}</b></div>
              </>}
              <p>{l.summary}</p>
              <div className="tags">{[...l.areas, ...l.centers].map(t => <span key={t} className="tag">{t}</span>)}</div>
            </Link>
          ))}
        </div>
      </main>
    </div>
    </ViewTransition>
  );
}
