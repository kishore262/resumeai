import { useEffect, useState } from 'react';
import { Doughnut } from 'react-chartjs-2';
import api, { errorMessage, fieldErrors } from '../api/client';
import { Card, EmptyState, ErrorAlert, Loader, PageHeader, ProgressBar, SkillBadge, fmtDate, scoreColor } from '../components/ui';
import useApi from '../hooks/useApi';

function MatchResult({ match }) {
  const color = scoreColor(match.match_score);
  const data = {
    labels: ['Matching skills', 'Missing skills'],
    datasets: [{ data: [match.matching_skills.length, match.missing_skills.length], backgroundColor: ['#10b981', '#f87171'], borderWidth: 0 }],
  };
  return (
    <div className="row g-3">
      <div className="col-md-5">
        <Card title="Match Score" icon="bullseye" className="h-100">
          <div className="text-center">
            <div className="stat-value" style={{ fontSize: '2.6rem', color }}>{match.match_score}%</div>
            <span className="badge" style={{ background: color }}>{match.verdict}</span>
          </div>
          <div className="mt-3">
            <ProgressBar label="Skill coverage" value={match.skill_coverage} />
            <ProgressBar label="Content similarity (AI)" value={match.semantic_similarity} color="#0ea5e9" />
          </div>
          {match.jd_skills.length > 0 && (
            <div className="chart-box sm mt-2"><Doughnut data={data} options={{ maintainAspectRatio: false, cutout: '62%', plugins: { legend: { position: 'bottom' } } }} /></div>
          )}
        </Card>
      </div>
      <div className="col-md-7">
        <Card title={`Skills required by the job (${match.jd_skills.length})`} icon="list-check" className="mb-3">
          <div className="small fw-semibold text-muted mb-1">Matching ({match.matching_skills.length})</div>
          <div className="mb-2">{match.matching_skills.length ? match.matching_skills.map((s) => <SkillBadge key={s} name={s} variant="have" />) : <span className="small text-muted">None</span>}</div>
          <div className="small fw-semibold text-muted mb-1">Missing ({match.missing_skills.length})</div>
          <div>{match.missing_skills.length ? match.missing_skills.map((s) => <SkillBadge key={s} name={s} variant="missing" />) : <span className="small text-success">None</span>}</div>
        </Card>
        <Card title="Suggested Resume Improvements" icon="lightbulb">
          <ul className="mb-0 ps-3">
            {match.suggestions.map((s, i) => <li key={i} className="mb-2">{s}</li>)}
          </ul>
        </Card>
      </div>
    </div>
  );
}

export default function JobMatch() {
  const resumes = useApi('/resumes');
  const history = useApi('/jd-matches');
  const [form, setForm] = useState({ resume_id: '', title: '', company: '', jd_text: '' });
  const [jdFile, setJdFile] = useState(null);
  const [errors, setErrors] = useState({});
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState(null);

  useEffect(() => {
    const list = resumes.data?.resumes;
    if (list?.length && !form.resume_id) setForm((f) => ({ ...f, resume_id: list[0].id }));
  }, [resumes.data]); // eslint-disable-line react-hooks/exhaustive-deps

  const submit = async (e) => {
    e.preventDefault();
    const errs = {};
    if (!form.resume_id) errs.resume_id = 'Select a resume.';
    if (!jdFile && form.jd_text.trim().length < 50) errs.jd_text = 'Paste the full job description (50+ characters) or upload a file.';
    setErrors(errs);
    if (Object.keys(errs).length) return;
    setBusy(true);
    setError('');
    try {
      let res;
      if (jdFile) {
        const fd = new FormData();
        Object.entries(form).forEach(([k, v]) => k !== 'jd_text' && fd.append(k, v));
        fd.append('jd_file', jdFile);
        res = await api.post('/jd-matches', fd);
      } else {
        res = await api.post('/jd-matches', form);
      }
      setResult(res.data.match);
      history.reload();
      window.scrollTo({ top: document.getElementById('jd-result')?.offsetTop - 80 || 0, behavior: 'smooth' });
    } catch (err) {
      setErrors(fieldErrors(err));
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const remove = async (id) => {
    if (!window.confirm('Delete this match from your history?')) return;
    try {
      await api.delete(`/jd-matches/${id}`);
      if (result?.id === id) setResult(null);
      history.reload();
    } catch (err) {
      alert(errorMessage(err));
    }
  };

  const open = async (id) => {
    try {
      const res = await api.get(`/jd-matches/${id}`);
      setResult(res.data.match);
      window.scrollTo({ top: 0, behavior: 'smooth' });
    } catch (err) {
      alert(errorMessage(err));
    }
  };

  if (resumes.loading) return <Loader />;
  if (resumes.error) return <ErrorAlert message={resumes.error} onRetry={resumes.reload} />;
  if (!resumes.data.resumes.length)
    return <EmptyState icon="bullseye" title="Upload a resume first" text="Job description matching compares a job posting with one of your analysed resumes." actionTo="/upload" actionLabel="Upload resume" />;

  return (
    <>
      <PageHeader title="Job Description Matching" subtitle="Paste or upload a job description to see how well your resume fits it." />
      <Card className="mb-3">
        <form onSubmit={submit} noValidate>
          {error && <div className="alert alert-danger py-2">{error}</div>}
          <div className="row g-3">
            <div className="col-md-4">
              <label className="form-label fw-medium" htmlFor="resume">Resume</label>
              <select id="resume" className={`form-select ${errors.resume_id ? 'is-invalid' : ''}`} value={form.resume_id} onChange={(e) => setForm({ ...form, resume_id: e.target.value })}>
                {resumes.data.resumes.map((r) => <option key={r.id} value={r.id}>{r.filename} ({fmtDate(r.uploaded_at)})</option>)}
              </select>
              {errors.resume_id && <div className="invalid-feedback">{errors.resume_id}</div>}
            </div>
            <div className="col-md-4">
              <label className="form-label fw-medium" htmlFor="title">Job title <span className="text-muted">(optional)</span></label>
              <input id="title" className="form-control" value={form.title} maxLength={120} onChange={(e) => setForm({ ...form, title: e.target.value })} placeholder="e.g. Junior Data Scientist" />
            </div>
            <div className="col-md-4">
              <label className="form-label fw-medium" htmlFor="company">Company <span className="text-muted">(optional)</span></label>
              <input id="company" className="form-control" value={form.company} maxLength={120} onChange={(e) => setForm({ ...form, company: e.target.value })} />
            </div>
            <div className="col-12">
              <label className="form-label fw-medium" htmlFor="jd">Job description</label>
              <textarea id="jd" rows={8} className={`form-control ${errors.jd_text ? 'is-invalid' : ''}`} value={form.jd_text} disabled={!!jdFile} onChange={(e) => setForm({ ...form, jd_text: e.target.value })} placeholder="Paste the job description here..." />
              {errors.jd_text && <div className="invalid-feedback">{errors.jd_text}</div>}
            </div>
            <div className="col-md-8">
              <label className="form-label fw-medium" htmlFor="jdfile">...or upload the job description <span className="text-muted">(PDF, DOCX or TXT)</span></label>
              <input id="jdfile" type="file" className="form-control" accept=".pdf,.docx,.txt" onChange={(e) => setJdFile(e.target.files[0] || null)} />
            </div>
            <div className="col-md-4 d-flex align-items-end">
              <button className="btn btn-primary w-100" disabled={busy}>
                {busy ? <span className="spinner-border spinner-border-sm me-2" /> : <i className="bi bi-lightning-charge me-2" />}
                Compare with resume
              </button>
            </div>
          </div>
        </form>
      </Card>

      <div id="jd-result">{result && (<><h6 className="fw-bold mb-2">Result: {result.title}{result.company ? ` · ${result.company}` : ''}</h6><MatchResult match={result} /></>)}</div>

      <Card title="Matching History" icon="clock-history" className="mt-3" bodyClass="p-0">
        {history.data?.matches?.length ? (
          <div className="table-responsive">
            <table className="table table-x table-hover">
              <thead><tr><th>Job</th><th>Resume</th><th>Match</th><th>Verdict</th><th>Date</th><th /></tr></thead>
              <tbody>
                {history.data.matches.map((m) => (
                  <tr key={m.id}>
                    <td className="fw-medium">{m.title}{m.company && <div className="small-muted">{m.company}</div>}</td>
                    <td className="small">{m.resume_filename}</td>
                    <td className="fw-bold" style={{ color: scoreColor(m.match_score) }}>{m.match_score}%</td>
                    <td className="small">{m.verdict}</td>
                    <td className="small">{fmtDate(m.created_at)}</td>
                    <td className="text-end text-nowrap">
                      <button className="btn btn-sm btn-light me-1" onClick={() => open(m.id)} title="View"><i className="bi bi-eye" /></button>
                      <button className="btn btn-sm btn-light text-danger" onClick={() => remove(m.id)} title="Delete"><i className="bi bi-trash" /></button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="text-muted small p-3 mb-0">No matches yet.</p>
        )}
      </Card>
    </>
  );
}
