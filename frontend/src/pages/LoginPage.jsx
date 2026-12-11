import { useEffect, useState } from 'react';
import { login, register, TOKEN_STORAGE_KEY, USER_STORAGE_KEY } from '../services/api';

const SLOW_REQUEST_HINT_MS = 6000;

export default function LoginPage({ onLogin, notice = '' }) {
  const [mode, setMode] = useState('signin');
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [slow, setSlow] = useState(false);
  const [error, setError] = useState('');

  const isSignUp = mode === 'signup';

  useEffect(() => {
    if (!loading) {
      setSlow(false);
      return undefined;
    }
    const timer = setTimeout(() => setSlow(true), SLOW_REQUEST_HINT_MS);
    return () => clearTimeout(timer);
  }, [loading]);

  const switchMode = () => {
    setMode(isSignUp ? 'signin' : 'signup');
    setError('');
  };

  const submit = async (event) => {
    event.preventDefault();
    setLoading(true);
    setError('');

    try {
      const normalizedEmail = email.trim();
      if (isSignUp) {
        await register(name.trim(), normalizedEmail, password);
      }
      const result = await login(normalizedEmail, password);
      if (!result?.access_token || !result?.user) {
        throw new Error('The server returned an unexpected sign-in response. Please try again.');
      }
      sessionStorage.setItem(TOKEN_STORAGE_KEY, result.access_token);
      sessionStorage.setItem(USER_STORAGE_KEY, JSON.stringify(result.user));
      onLogin(result.user);
    } catch (requestError) {
      const fallback = isSignUp ? 'Unable to create your account.' : 'Unable to sign in.';
      setError(requestError.message || fallback);
    } finally {
      setLoading(false);
    }
  };

  const canSubmit = Boolean(email && password && (!isSignUp || (name.trim() && password.length >= 8)));
  const submitLabel = isSignUp
    ? (loading ? 'Creating account...' : 'Create account')
    : (loading ? 'Signing in...' : 'Sign in');

  return (
    <main className="login-shell">
      <section className="login-card">
        <div className="login-brand">
          <div className="brand-mark">H</div>
          <div><strong>HireFlow</strong><span>AI</span></div>
        </div>
        <h1>{isSignUp ? 'Create your account' : 'Sign in to your workspace'}</h1>
        <p>Recruitment management with role-based access</p>

        {notice && !error && <div className="inline-warning login-notice" role="status">{notice}</div>}
        {error && <div className="chat-error login-error" role="alert">{error}</div>}

        <form onSubmit={submit} className="login-form">
          {isSignUp && (
            <label>Full name
              <input type="text" value={name} onChange={(event) => setName(event.target.value)} placeholder="Jane Doe" maxLength="100" autoComplete="name" required />
            </label>
          )}
          <label>Email address
            <input type="email" value={email} onChange={(event) => setEmail(event.target.value)} placeholder="name@company.com" autoComplete="email" required />
          </label>
          <label>Password
            <input
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              placeholder={isSignUp ? 'At least 8 characters' : 'Enter your password'}
              minLength={isSignUp ? 8 : 1}
              maxLength="128"
              autoComplete={isSignUp ? 'new-password' : 'current-password'}
              required
            />
          </label>
          <button type="submit" className="primary-button" disabled={loading || !canSubmit}>
            {submitLabel}
          </button>
          {slow && (
            <p className="login-hint" role="status">
              The server is waking up. This can take up to a minute on the first request.
            </p>
          )}
        </form>

        <p className="login-switch">
          {isSignUp ? 'Already have an account?' : 'New to HireFlow?'}{' '}
          <button type="button" className="link-button" onClick={switchMode} disabled={loading}>
            {isSignUp ? 'Sign in' : 'Create an account'}
          </button>
        </p>
      </section>
    </main>
  );
}
