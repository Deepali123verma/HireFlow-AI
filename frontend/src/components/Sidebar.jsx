const navigation = [
  { id: 'dashboard', label: 'Dashboard' },
  { id: 'jobs', label: 'Jobs' },
  { id: 'candidates', label: 'Candidates' },
  { id: 'csv-import', label: 'CSV Import' },
  { id: 'assistant', label: 'AI Assistant' },
];

export default function Sidebar({ activePage, onNavigate, open, onClose, user, onLogout }) {
  return (
    <aside className={`sidebar ${open ? 'sidebar-open' : ''}`}>
      <div className="brand">
        <div className="brand-mark">H</div>
        <div>
          <strong>HireFlow</strong>
          <span>AI</span>
        </div>
      </div>

      <nav className="nav-list" aria-label="Primary navigation">
        {navigation
          .filter((item) => item.id !== 'csv-import' || ['Admin', 'Recruiter'].includes(user?.role))
          .map((item) => (
            <button
              key={item.id}
              type="button"
              className={`nav-item ${activePage === item.id ? 'active' : ''}`}
              onClick={() => {
                onNavigate(item.id);
                onClose();
              }}
            >
              <span className="nav-dot" />
              {item.label}
            </button>
          ))}
      </nav>

      <div className="sidebar-user">
        <div className="avatar">{user.name.charAt(0)}</div>
        <div>
          <strong>{user.name}</strong>
          <small>{user.role}</small>
        </div>
        <button className="logout-button" onClick={onLogout}>
          Logout
        </button>
      </div>
    </aside>
  );
}
