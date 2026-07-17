export default function Home() {
  const modules = [
    { name: "Research Hub", desc: "AI stock research, SEC filing analysis, and news summarization.", projects: "Projects 1, 3, 7", href: "/research" },
    { name: "Screener & Discovery", desc: "Hedge-fund-style screening and insider-trading tracking.", projects: "Projects 4, 9", href: "/screener" },
    { name: "Valuation & Strategy", desc: "DCF valuation and options strategy payoffs.", projects: "Projects 2, 8", href: "/valuation" },
    { name: "Portfolio Analytics", desc: "Risk dashboard and the (honest) earnings classifier.", projects: "Projects 5, 6", href: "/portfolio" },
    { name: "Trading Journal", desc: "Log trades and get AI feedback on execution and psychology.", projects: "Project 10", href: "/journal" },
  ];
  return (
    <div>
      <h1>QuantHub</h1>
      <p className="muted">Ten finance projects, five modules, one platform.</p>
      <div className="module-cards">
        {modules.map((m) => (
          <a key={m.href} href={m.href} className="module-card">
            <div className="module-card-projects">{m.projects}</div>
            <div className="module-card-name">{m.name}</div>
            <div className="module-card-desc">{m.desc}</div>
          </a>
        ))}
      </div>
    </div>
  );
}
