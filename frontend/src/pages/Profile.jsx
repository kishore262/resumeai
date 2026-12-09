import { useState } from 'react';
import api, { errorMessage, fieldErrors } from '../api/client';
import { Card, PageHeader, fmtDate } from '../components/ui';
import { useAuth } from '../context/AuthContext';
import useApi from '../hooks/useApi';

const FIELDS = [
  ['phone', 'Phone', 'tel'],
  ['location', 'Location', 'text'],
  ['college', 'College / University', 'text'],
  ['degree', 'Degree', 'text'],
  ['branch', 'Branch / Major', 'text'],
  ['graduation_year', 'Graduation year', 'text'],
  ['linkedin', 'LinkedIn URL', 'url'],
  ['github', 'GitHub URL', 'url'],
];

export default function Profile() {
  const { user, setUser } = useAuth();
  const { data: rolesData } = useApi('/roles');
  const [form, setForm] = useState({ name: user.name, ...user.profile });
  const [errors, setErrors] = useState({});
  const [msg, setMsg] = useState({ type: '', text: '' });
  const [busy, setBusy] = useState(false);
  const [pw, setPw] = useState({ current_password: '', new_password: '', confirm: '' });
  const [pwMsg, setPwMsg] = useState({ type: '', text: '' });

  const save = async (e) => {
    e.preventDefault();
    setBusy(true);
    setMsg({});
    setErrors({});
    try {
      const res = await api.put('/profile', form);
      setUser(res.data.user);
      setMsg({ type: 'success', text: 'Profile saved. Re-analyse your resume to apply a new target role.' });
    } catch (err) {
      setErrors(fieldErrors(err));
      setMsg({ type: 'danger', text: errorMessage(err) });
    } finally {
      setBusy(false);
    }
  };

  const changePassword = async (e) => {
    e.preventDefault();
    if (pw.new_password !== pw.confirm) return setPwMsg({ type: 'danger', text: 'New passwords do not match.' });
    try {
      await api.put('/profile/password', { current_password: pw.current_password, new_password: pw.new_password });
      setPw({ current_password: '', new_password: '', confirm: '' });
      setPwMsg({ type: 'success', text: 'Password updated.' });
      if (!user.has_password) setUser({ ...user, has_password: true, auth_providers: [...new Set([...(user.auth_providers || []), 'password'])] });
    } catch (err) {
      setPwMsg({ type: 'danger', text: errorMessage(err) });
    }
  };

  const input = (name, label, type = 'text') => (
    <div className="col-md-6" key={name}>
      <label className="form-label fw-medium" htmlFor={name}>{label}</label>
      <input id={name} type={type} className={`form-control ${errors[name] ? 'is-invalid' : ''}`} value={form[name] || ''} onChange={(e) => setForm({ ...form, [name]: e.target.value })} />
      {errors[name] && <div className="invalid-feedback">{errors[name]}</div>}
    </div>
  );

  return (
    <>
      <PageHeader title="Profile" subtitle={`${user.email} · member since ${fmtDate(user.created_at)}`} />
      <div className="row g-3">
        <div className="col-lg-8">
          <Card title="Personal & Academic Details" icon="person-vcard">
            <form onSubmit={save} noValidate>
              {msg.text && <div className={`alert alert-${msg.type} py-2`}>{msg.text}</div>}
              <div className="row g-3">
                {input('name', 'Full name')}
                {user.role === 'student' && (
                  <div className="col-md-6">
                    <label className="form-label fw-medium" htmlFor="target_role">Target career role</label>
                    <select id="target_role" className={`form-select ${errors.target_role ? 'is-invalid' : ''}`} value={form.target_role || ''} onChange={(e) => setForm({ ...form, target_role: e.target.value })}>
                      <option value="">Let the AI pick my best match</option>
                      {(rolesData?.roles || []).map((r) => <option key={r.slug} value={r.slug}>{r.title}</option>)}
                    </select>
                    {errors.target_role && <div className="invalid-feedback">{errors.target_role}</div>}
                  </div>
                )}
                {FIELDS.map(([n, l, t]) => input(n, l, t))}
                <div className="col-12">
                  <label className="form-label fw-medium" htmlFor="bio">About me</label>
                  <textarea id="bio" rows={3} maxLength={600} className="form-control" value={form.bio || ''} onChange={(e) => setForm({ ...form, bio: e.target.value })} />
                </div>
              </div>
              <button className="btn btn-primary mt-3" disabled={busy}>{busy && <span className="spinner-border spinner-border-sm me-2" />}Save profile</button>
            </form>
          </Card>
        </div>
        <div className="col-lg-4">
          <Card title="Sign-in Methods" icon="key" className="mb-3">
            <div className="d-flex align-items-center justify-content-between small mb-2">
              <span><i className="bi bi-google me-2" />Google</span>
              {user.auth_providers?.includes('google') ? <span className="badge text-bg-success">Linked</span> : <span className="text-muted">Not linked - sign in with Google using {user.email} to link</span>}
            </div>
            <div className="d-flex align-items-center justify-content-between small">
              <span><i className="bi bi-asterisk me-2" />Password</span>
              {user.has_password ? <span className="badge text-bg-success">Set</span> : <span className="text-muted">Not set</span>}
            </div>
          </Card>
          <Card title={user.has_password ? 'Change Password' : 'Set a Password'} icon="shield-lock">
            <form onSubmit={changePassword}>
              {pwMsg.text && <div className={`alert alert-${pwMsg.type} py-2`}>{pwMsg.text}</div>}
              {!user.has_password && <p className="small-muted">Your account uses Google sign-in. Set a password to also log in with email and password.</p>}
              {[['current_password', 'Current password', 'current-password'], ['new_password', 'New password', 'new-password'], ['confirm', 'Confirm new password', 'new-password']].filter(([n]) => user.has_password || n !== 'current_password').map(([n, l, a]) => (
                <div className="mb-3" key={n}>
                  <label className="form-label fw-medium" htmlFor={n}>{l}</label>
                  <input id={n} type="password" autoComplete={a} className="form-control" value={pw[n]} onChange={(e) => setPw({ ...pw, [n]: e.target.value })} required />
                </div>
              ))}
              <div className="small-muted mb-2">8+ characters with a letter and a number.</div>
              <button className="btn btn-outline-primary w-100">Update password</button>
            </form>
          </Card>
        </div>
      </div>
    </>
  );
}
