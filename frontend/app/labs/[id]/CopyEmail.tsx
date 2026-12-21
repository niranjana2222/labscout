"use client";
import { useState } from "react";

export default function CopyEmail({ text }: { text: string }) {
  const [value, setValue] = useState(text);
  const [note, setNote] = useState("Fill in the brackets. Consider emailing a PhD student in the group too.");
  return (
    <>
      <textarea className="email" aria-label="Email draft" value={value} onChange={e => setValue(e.target.value)} />
      <div style={{ display: "flex", gap: 10, alignItems: "center", marginTop: 8 }}>
        <button onClick={() => navigator.clipboard.writeText(value).then(() => setNote("Copied."), () => setNote("Copy failed. Select the text instead."))}>
          Copy email
        </button>
        <span className="muted">{note}</span>
      </div>
    </>
  );
}
