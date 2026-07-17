import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "QuantHub",
  description: "Unified finance research, valuation, and portfolio platform",
};

const MODULES = [
  { href: "/research", label: "Research Hub", projects: "1 · 3 · 7" },
  { href: "/screener", label: "Screener & Discovery", projects: "4 · 9" },
  { href: "/valuation", label: "DCF Valuation", projects: "8" },
  { href: "/valuation/options", label: "Options Builder", projects: "2" },
  { href: "/portfolio", label: "Portfolio Analytics", projects: "5 · 6" },
  { href: "/journal", label: "Trading Journal", projects: "10" },
];

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>
        <div className="shell">
          <aside className="sidebar">
            <div className="brand">QuantHub</div>
            <nav>
              {MODULES.map((m) => (
                <a key={m.href} href={m.href} className="nav-item">
                  <span>{m.label}</span>
                  <span className="nav-projects">{m.projects}</span>
                </a>
              ))}
            </nav>
          </aside>
          <main className="content">{children}</main>
        </div>
      </body>
    </html>
  );
}
