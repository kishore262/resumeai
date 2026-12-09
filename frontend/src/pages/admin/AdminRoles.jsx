import { useState } from 'react';
import api, { errorMessage, fieldErrors } from '../../api/client';
import { Card, ErrorAlert, ImportanceTag, Loader, PageHeader } from '../../components/ui';
import useApi from '../../hooks/useApi';

const EMPTY = { title: '', category: '', description: '', active: true, required_skills: [] };

/** Create / edit a job role and its weighted skill requirements. */
function RoleEditor({ initial, skills, onSaved, onCancel }) {
  const [form, setForm] = useState(initial);
  const [newSkill, setNewSkill] = useState('');
  const [newImp, setNewImp] = useState('important');
  const [errors, setErrors] = useState({});
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const addSkill = () => {
    if (!newSkill || form.required_skills.some((s) => s.name === newSkill)) return;
    setForm({ ...form, required_skills: [...form.required_skills, { name: newSkill, importance: newImp }] });
    setNewSkill('');
  };
  const setImp = (name, importance) => setForm({ ...form, required_skills: form.required_skills.map((s) => (s.name === name ? { ...s, importance } : s)) });
  const removeSkill = (name) => setForm({ ...form, required_skills: form.required_skills.filter((s) => s.name !== name) });

  const save = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError('');
    try {
      const body = { title: form.title, category: form.category, description: form.description, active: form.active, required_skills: form.required_skills };
      if (form.id) await api.put(`/admin/roles/${form.id}`, body);
      else await api.post('/admin/roles', body);
      onSaved();
    } catch (err) {
      setErrors(fieldErrors(err));
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Card title={form.id ? `Edit role: ${initial.title}` : 'New job role'} icon="pencil-square" className="mb-3">
      <form onSubmit={save} noValidate>
        {error && <div className="alert alert-danger py-2">{error}</div>}
        <div className="row g-3">
          <div className="col-md-6">
            <label className="form-label fw-medium" htmlFor="rt">Title</label>
            <input id="rt" className={`form-control ${errors.title ? 'is-invalid' : ''}`} value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
            {errors.title && <div className="invalid-feedback">{errors.title}</div>}
          </div>
          <div className="col-md-4">
            <label className="form-label fw-medium" htmlFor="rc">Category</label>
            <input id="rc" className="form-control" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} />
          </div>
          <div className="col-md-2 d-flex align-items-end">
            <div className="form-check form-switch mb-2">
              <input id="ra" className="form-check-input" type="checkbox" checked={form.active} onChange={(e) => setForm({ ...form, active: e.target.checked })} />
              <label className="form-check-label" htmlFor="ra">Active</label>
            </div>
          </div>
          <div className="col-12">
            <label className="form-label fw-medium" htmlFor="rd">Description <span className="text-muted small">(used for semantic matching)</span></label>
            <textarea id="rd" rows={2} className="form-control" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
          </div>
          <div className="col-12">
            <label className="form-label fw-medium">Required skills</label>
            {errors.required_skills && <div className="text-danger small mb-1">{errors.required_skills}</div>}
            <div className="d-flex gap-2 mb-2 flex-wrap">
              <input className="form-control" list="skill-options" placeholder="Type to search skills..." value={newSkill} onChange={(e) => setNewSkill(e.target.value)} style={{ maxWidth: 300 }} aria-label="Skill" />
              <datalist id="skill-options">{skills.map((s) => <option key={s.name} value={s.name}>{s.category}</option>)}</datalist>
              <select className="form-select" value={newImp} onChange={(e) => setNewImp(e.target.value)} style={{ maxWidth: 170 }} aria-label="Importance">
                <option value="core">Core (x3)</option><option value="important">Important (x2)</option><option value="nice">Nice to have (x1)</option>
              </select>
              <button type="button" className="btn btn-outline-primary" onClick={addSkill} disabled={!skills.some((s) => s.name === newSkill)}><i className="bi bi-plus-lg" /> Add</button>
            </div>
            <div className="d-flex flex-wrap gap-2">
              {form.required_skills.map((s) => (
                <div key={s.name} className="border rounded-pill ps-3 pe-1 py-1 d-flex align-items-center gap-2 small">
                  {s.name}
                  <select className="form-select form-select-sm border-0 py-0" value={s.importance} onChange={(e) => setImp(s.name, e.target.value)} style={{ width: 'auto' }} aria-label={`Importance of ${s.name}`}>
                    <option value="core">core</option><option value="important">important</option><option value="nice">nice</option>
                  </select>
                  <button type="button" className="btn btn-sm btn-link text-danger p-0" onClick={() => removeSkill(s.name)} aria-label={`Remove ${s.name}`}><i className="bi bi-x-circle" /></button>
                </div>
              ))}
            </div>
          </div>
        </div>
        <div className="mt-3 d-flex gap-2">
          <button className="btn btn-primary" disabled={busy}>{busy && <span className="spinner-border spinner-border-sm me-2" />}Save role</button>
          <button type="button" className="btn btn-light" onClick={onCancel}>Cancel</button>
        </div>
      </form>
    </Card>
  );
}

export default function AdminRoles() {
  const { data, loading, error, reload } = useApi('/admin/roles');
  const { data: skillsData } = useApi('/admin/skills');
  const [editing, setEditing] = useState(null);

  const remove = async (r) => {
    if (!window.confirm(`Delete the role "${r.title}"? Students targeting it will fall back to their best match.`)) return;
    try {
      await api.delete(`/admin/roles/${r.id}`);
      reload();
    } catch (err) {
      alert(errorMessage(err));
    }
  };

  if (loading) return <Loader />;
  if (error) return <ErrorAlert message={error} onRetry={reload} />;

  return (
    <>
      <PageHeader title="Job Roles & Skill Requirements" subtitle="These definitions drive role recommendations, skill gap analysis and learning roadmaps.">
        {!editing && <button className="btn btn-primary" onClick={() => setEditing(EMPTY)}><i className="bi bi-plus-lg me-1" /> New role</button>}
      </PageHeader>
      {editing && <RoleEditor key={editing.id || 'new'} initial={editing} skills={skillsData?.skills || []} onCancel={() => setEditing(null)} onSaved={() => { setEditing(null); reload(); }} />}
      <div className="row g-3">
        {data.roles.map((r) => (
          <div className="col-md-6 col-xl-4" key={r.id}>
            <div className="card-x h-100">
              <div className="card-x-body d-flex flex-column h-100">
                <div className="d-flex justify-content-between align-items-start">
                  <div>
                    <div className="fw-bold">{r.title} {!r.active && <span className="badge text-bg-secondary ms-1">Inactive</span>}</div>
                    <div className="small-muted">{r.category} · {r.required_skills.length} skills</div>
                  </div>
                  <div className="text-nowrap">
                    <button className="btn btn-sm btn-light me-1" onClick={() => { setEditing(r); window.scrollTo({ top: 0, behavior: 'smooth' }); }} title="Edit"><i className="bi bi-pencil" /></button>
                    <button className="btn btn-sm btn-light text-danger" onClick={() => remove(r)} title="Delete"><i className="bi bi-trash" /></button>
                  </div>
                </div>
                <p className="small mt-2 mb-2">{r.description}</p>
                <div className="mt-auto">
                  {['core', 'important', 'nice'].map((imp) => {
                    const list = r.required_skills.filter((s) => s.importance === imp);
                    return list.length ? (
                      <div key={imp} className="mb-1 small"><ImportanceTag value={imp} /> {list.map((s) => s.name).join(', ')}</div>
                    ) : null;
                  })}
                </div>
              </div>
            </div>
          </div>
        ))}
      </div>
    </>
  );
}
