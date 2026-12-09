import { useState } from 'react';
import { Link, Navigate, useNavigate } from 'react-router-dom';
import { errorMessage, fieldErrors } from '../api/client';
import GoogleSignInButton from '../components/GoogleSignInButton';
import { useAuth } from '../context/AuthContext';
import AuthHero from './AuthHero';

export default function Register() {
  const { register, loginWithGoogle, user } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({ name: '', email: '', password: '', confirm: '' });
  const [errors, setErrors] = useState({});
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  if (user) return <Navigate to="/dashboard" replace />;

  // Client-side validation mirrors the API rules; the server validates again.
  const validate = () => {
    const e = {};
    if (form.name.trim().length < 2) e.name = 'Enter your full name.';
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(form.email.trim())) e.email = 'Enter a valid email address.';
    if (form.password.length < 8 || !/[A-Za-z]/.test(form.password) || !/\d/.test(form.password)) e.password = 'At least 8 characters with a letter and a number.';
    if (form.confirm !== form.password) e.confirm = 'Passwords do not match.';
    return e;
  };

  const submit = async (ev) => {
    ev.preventDefault();
    const e = validate();
    setErrors(e);
    if (Object.keys(e).length) return;
    setBusy(true);
    setError('');
    try {
      await register({ name: form.name.trim(), email: form.email.trim(), password: form.password });
      navigate('/upload');
    } catch (err) {
      setErrors(fieldErrors(err));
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

  const field = (name, label, type = 'text', auto) => (
    <div className="mb-3">
      <label className="form-label fw-medium" htmlFor={name}>{label}</label>
      <input id={name} type={type} autoComplete={auto} className={`form-control ${errors[name] ? 'is-invalid' : ''}`} value={form[name]} onChange={(e) => setForm({ ...form, [name]: e.target.value })} />
      {errors[name] && <div className="invalid-feedback">{errors[name]}</div>}
    </div>
  );

  return (
    <div className="auth-page">
      <AuthHero />
      <div className="auth-form-wrap">
        <form className="auth-form" onSubmit={submit} noValidate>
          <div className="text-center mb-3">
            <span className="auth-logo"><i className="bi bi-stars" /></span>
          </div>
          <h2 className="fw-bold mb-2 text-center">Create your account</h2>
          <p className="lead-text mb-4">Free for students and job seekers. The fastest way: continue with your college email or Gmail.</p>
          {error && <div className="alert alert-danger py-2">{error}</div>}
          <GoogleSignInButton onCredential={google} onError={setError} />
          <div className="auth-divider">or register with email</div>
          {field('name', 'Full name', 'text', 'name')}
          {field('email', 'Email', 'email', 'email')}
          {field('password', 'Password', 'password', 'new-password')}
          {field('confirm', 'Confirm password', 'password', 'new-password')}
          <button className="btn btn-primary btn-lg w-100 mt-2" disabled={busy}>
            {busy && <span className="spinner-border spinner-border-sm me-2" />}
            Create account
          </button>
          <p className="text-center mt-4 mb-0 text-muted">
            Already registered? <Link to="/login">Log in</Link>
          </p>
        </form>
      </div>
    </div>
  );
}
