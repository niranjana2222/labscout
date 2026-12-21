const PUBLIC = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
// Server components run inside the web container, where the API is reachable by service name.
export const API = typeof window === "undefined" ? (process.env.API_URL_INTERNAL ?? PUBLIC) : PUBLIC;

export type JoinStatus = "undergrad" | "closed" | "grad_only" | "none" | "unchecked";
export const JOIN_LABEL: Record<JoinStatus, string> = {
  undergrad: "Undergrad path posted", closed: "Not hiring undergrads now", grad_only: "Grad admissions only",
  none: "Nothing posted on joining", unchecked: "Joining info not checked",
};
export type JoinInfo = {
  status: JoinStatus; summary: string; steps: string[]; signals: string[]; avoid: string[];
  links: { label: string; url: string }[]; source: string | null; checked: string | null;
};
export type Lab = {
  id: string; join_status: JoinStatus; pi: string; title: string; dept: string; group: string;
  areas: string[]; centers: string[]; summary: string;
};
export type Paper = { kind: "key" | "recent"; title: string; year: number | null; url: string | null; summary: string; cited_by: number };
export type Student = { name: string; url?: string | null; note?: string | null };
export type LabDetail = Lab & {
  papers: Paper[]; email_starter: string;
  students: Student[]; join: JoinInfo | null; roster_url: string | null; roster_note: string | null;
};
export type Match = { lab: Lab; score: number; matched_on: string[] };
export type Meta = { areas: string[]; centers: string[]; lab_count: number };

async function get<T>(path: string): Promise<T> {
  const r = await fetch(`${API}${path}`, { cache: "no-store" });
  if (!r.ok) throw new Error(`${r.status} ${path}`);
  return r.json();
}

export const getMeta = () => get<Meta>("/meta");
export const getLab = (id: string) => get<LabDetail>(`/labs/${encodeURIComponent(id)}`);
export const listLabs = (p: { q?: string; area?: string; center?: string; join?: string }) => {
  const qs = new URLSearchParams(Object.entries(p).filter(([, v]) => v) as [string, string][]);
  return get<{ total: number; items: Lab[] }>(`/labs?${qs}`);
};
export async function matchLabs(interests: string, k = 10): Promise<Match[]> {
  const r = await fetch(`${API}/match`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ interests, k }),
  });
  if (!r.ok) throw new Error(`match failed: ${r.status}`);
  return r.json();
}
