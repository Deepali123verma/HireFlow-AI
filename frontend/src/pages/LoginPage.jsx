import { useState } from 'react';
import { login } from '../services/api';

export default function LoginPage({ onLogin }) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const submit = async (event) => {
    event.preventDefault();
    setLoading(true);
    setError('');

    try {
      const result = await login(email.trim(), password);
      sessionStorage.setItem('hireflow_access_token', result.access_token);
      sessionStorage.setItem('hireflow_user', JSON.stringify(result.user));
      onLogin(result.user);
    } catch (requestError) {
      setError(requestError.message || 'Unable to sign in.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="login-shell">
      <section className="login-card">
        <div className="login-brand">
          <div className="brand-mark">H</div>
          <div><strong>HireFlow</strong><span>AI</span></div>
        </div>
        <h1>Sign in to your workspace</h1>
        <p>Recruitment management with role-based access</p>

        {error && <div className="chat-error login-error" role="alert">{error}</div>}

        <form onSubmit={submit} className="login-form">
          <label>Email address
            <input type="email" value={email} onChange={(event) => setEmail(event.target.value)} placeholder="name@company.com" required />
          </label>
          <label>Password
            <input type="password" value={password} onChange={(event) => setPassword(event.target.value)} placeholder="Enter your password" minLength="1" required />
          </label>
          <button type="submit" className="primary-button" disabled={loading || !email || !password}>
            {loading ? 'Signing in...' : 'Sign in'}
          </button>
        </form>
      </section>
    </main>
  );
}
