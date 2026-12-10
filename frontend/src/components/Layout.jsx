export default function Layout({ title, subtitle, onMenu, children }) {
  return (
    <main className="main-content">
      <header className="topbar">
        <button className="menu-button" type="button" aria-label="Open navigation" onClick={onMenu}>
          ☰
        </button>
        <div>
          <h1>{title}</h1>
          {subtitle && <p>{subtitle}</p>}
        </div>
      </header>
      <div className="page-content">{children}</div>
    </main>
  );
}
