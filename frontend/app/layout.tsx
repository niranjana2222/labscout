import "./globals.css";
import type { ReactNode } from "react";

export const metadata = {
  title: "LabScout Berkeley",
  description: "Find undergraduate research labs at UC Berkeley that match your interests.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        <div className="page">{children}</div>
        <footer className="foot">
          Student-built, not affiliated with UC Berkeley. Check each lab&apos;s own site before reaching out.
        </footer>
      </body>
    </html>
  );
}
