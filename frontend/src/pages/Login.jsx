import { useState } from 'react';
import { Link, Navigate, useNavigate, useSearchParams } from 'react-router-dom';
import { errorMessage } from '../api/client';
import GoogleSignInButton from '../components/GoogleSignInButton';
import { useAuth } from '../context/AuthContext';
import AuthHero from './AuthHero';

export default function Login() {
  const { login, loginWithGoogle, user } = useAuth();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const [form, setForm] = useState({ email: '', password: '' });
  const [error, setError] = useState(params.get('expired') ? 'Your session expired. Please log in again.' : '');
  const [busy, setBusy] = useState(false);

  if (user) return <Navigate to={user.role === 'admin' ? '/admin' : '/dashboard'} replace />;

  const submit = async (e) => {
    e.preventDefault();
    if (!form.email || !form.password) return setError('Please enter your email and password.');
    setBusy(true);
    setError('');
    try {
      const u = await login(form.email.trim(), form.password);
      navigate(u.role === 'admin' ? '/admin' : '/dashboard');
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const google = async (credential) => {
    setBusy(true);
    setError('');
    try {
      const { user: u, created } = await loginWithGoogle(credential);
      navigate(u.role === 'admin' ? '/admin' : created ? '/upload' : '/dashboard');
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="auth-page">
      <AuthHero />
      <div className="auth-form-wrap">
        <form className="auth-form" onSubmit={submit} noValidate>
          <div className="text-center mb-3">
            <span className="auth-logo"><i className="bi bi-stars" /></span>
          </div>
          <h2 className="fw-bold mb-2 text-center">Welcome back</h2>
          <p className="lead-text mb-4">
            Sign in with Google. Students can use their college email; anyone else can use any Google account, such as Gmail, and start free.
          </p>
          {error && <div className="alert alert-danger py-2">{error}</div>}
          <GoogleSignInButton onCredential={google} onError={setError} />
          <div className="auth-divider">or sign in with email</div>
          <div className="mb-3">
            <label className="form-label fw-medium" htmlFor="email">Email</label>
            <input id="email" type="email" className="form-control form-control-lg" autoComplete="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
          </div>
          <div className="mb-4">
            <label className="form-label fw-medium" htmlFor="password">Password</label>
            <input id="password" type="password" className="form-control form-control-lg" autoComplete="current-password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
          </div>
          <button className="btn btn-primary btn-lg w-100" disabled={busy}>
            {busy ? <span className="spinner-border spinner-border-sm me-2" /> : <i className="bi bi-box-arrow-in-right me-2" />}
            Log in
          </button>
          <p className="text-center mt-4 mb-0 text-muted">
            New here? Continuing with Google creates your free account, or <Link to="/register">register with email</Link>.
          </p>
        </form>
      </div>
    </div>
  );
}
