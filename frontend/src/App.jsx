import { useCallback, useEffect, useState } from 'react';
import Sidebar from './components/Sidebar';
import DashboardPage from './pages/DashboardPage';
import JobsPage from './pages/JobsPage';
import CandidatesPage from './pages/CandidatesPage';
import AssistantPage from './pages/AssistantPage';
import CsvImportPage from './pages/CsvImportPage';
import LoginPage from './pages/LoginPage';
import {
  getCurrentUser,
  TOKEN_STORAGE_KEY,
  UNAUTHORIZED_EVENT,
  USER_STORAGE_KEY,
} from './services/api';

export default function App() {
  const [activePage, setActivePage] = useState('dashboard');
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [user, setUser] = useState(() => {
    try {
      const saved = sessionStorage.getItem(USER_STORAGE_KEY);
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });
  const [authLoading, setAuthLoading] = useState(Boolean(sessionStorage.getItem(TOKEN_STORAGE_KEY)));
  const [sessionNotice, setSessionNotice] = useState('');

  const clearSession = useCallback(() => {
    sessionStorage.removeItem(TOKEN_STORAGE_KEY);
    sessionStorage.removeItem(USER_STORAGE_KEY);
    setUser(null);
    setActivePage('dashboard');
  }, []);

  useEffect(() => {
    const handleUnauthorized = () => {
      clearSession();
      setSessionNotice('Your session has expired. Please sign in again.');
    };
    window.addEventListener(UNAUTHORIZED_EVENT, handleUnauthorized);
    return () => window.removeEventListener(UNAUTHORIZED_EVENT, handleUnauthorized);
  }, [clearSession]);

  useEffect(() => {
    const token = sessionStorage.getItem(TOKEN_STORAGE_KEY);
    if (!token) {
      setAuthLoading(false);
      return;
    }

    getCurrentUser()
      .then((currentUser) => {
        setUser(currentUser);
        sessionStorage.setItem(USER_STORAGE_KEY, JSON.stringify(currentUser));
      })
      .catch((error) => {
        // Only drop the session when the backend rejects the token. Network errors
        // (for example while the backend is waking up) keep the cached user.
        if (error.status === 401 || !sessionStorage.getItem(USER_STORAGE_KEY)) {
          clearSession();
          if (error.status === 401) setSessionNotice('Your session has expired. Please sign in again.');
          else setSessionNotice(error.message);
        }
      })
      .finally(() => setAuthLoading(false));
  }, [clearSession]);

  const logout = () => {
    setSessionNotice('');
    clearSession();
  };

  const handleLogin = (loggedInUser) => {
    setSessionNotice('');
    setUser(loggedInUser);
  };

  if (authLoading) {
    return <main className="state-content auth-loading"><div className="loading-state"><span className="spinner" />Verifying session...</div></main>;
  }

  if (!user) {
    return <LoginPage onLogin={handleLogin} notice={sessionNotice} />;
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
