import { useEffect, useState } from 'react';
import Sidebar from './components/Sidebar';
import DashboardPage from './pages/DashboardPage';
import JobsPage from './pages/JobsPage';
import CandidatesPage from './pages/CandidatesPage';
import AssistantPage from './pages/AssistantPage';
import CsvImportPage from './pages/CsvImportPage';
import LoginPage from './pages/LoginPage';
import { getCurrentUser } from './services/api';

export default function App() {
  const [activePage, setActivePage] = useState('dashboard');
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [user, setUser] = useState(() => {
    const saved = sessionStorage.getItem('hireflow_user');
    return saved ? JSON.parse(saved) : null;
  });
  const [authLoading, setAuthLoading] = useState(Boolean(sessionStorage.getItem('hireflow_access_token')));

  useEffect(() => {
    const token = sessionStorage.getItem('hireflow_access_token');
    if (!token) {
      setAuthLoading(false);
      return;
    }

    getCurrentUser()
      .then((currentUser) => {
        setUser(currentUser);
        sessionStorage.setItem('hireflow_user', JSON.stringify(currentUser));
      })
      .catch(() => {
        sessionStorage.removeItem('hireflow_access_token');
        sessionStorage.removeItem('hireflow_user');
        setUser(null);
      })
      .finally(() => setAuthLoading(false));
  }, []);

  const logout = () => {
    sessionStorage.removeItem('hireflow_access_token');
    sessionStorage.removeItem('hireflow_user');
    setUser(null);
    setActivePage('dashboard');
  };

  if (authLoading) {
    return <main className="state-content auth-loading"><div className="loading-state"><span className="spinner" />Verifying session...</div></main>;
  }

  if (!user) {
    return <LoginPage onLogin={setUser} />;
  }

  const pageProps = { onMenu: () => setSidebarOpen(true), user };

  return (
    <div className="app-shell">
      <Sidebar
        activePage={activePage}
        onNavigate={setActivePage}
        open={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        user={user}
        onLogout={logout}
      />
      {sidebarOpen && <button className="sidebar-backdrop" aria-label="Close navigation" onClick={() => setSidebarOpen(false)} />}

      {activePage === 'dashboard' && <DashboardPage {...pageProps} />}
      {activePage === 'jobs' && <JobsPage {...pageProps} />}
      {activePage === 'candidates' && <CandidatesPage {...pageProps} />}
      {activePage === 'csv-import' && <CsvImportPage {...pageProps} />}
      {activePage === 'assistant' && <AssistantPage onMenu={() => setSidebarOpen(true)} />}
    </div>
  );
}
