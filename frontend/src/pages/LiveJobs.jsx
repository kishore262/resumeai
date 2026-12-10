import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import api, { errorMessage } from '../api/client';
import { Card, EmptyState, ErrorAlert, Loader, PageHeader, SkillBadge, scoreColor } from '../components/ui';
import useApi from '../hooks/useApi';

function timeAgo(iso) {
  if (!iso) return '';
  const days = Math.floor((Date.now() - new Date(iso).getTime()) / 86400000);
  if (days <= 0) return 'Today';
  if (days === 1) return 'Yesterday';
  return `${days} days ago`;
}

function JobCard({ job }) {
  return (
    <div className="card-x h-100">
      <div className="card-x-body d-flex flex-column h-100">
        <div className="d-flex justify-content-between gap-2">
          <div className="min-w-0">
            <div className="fw-bold">{job.title}</div>
            <div className="small">
              <i className="bi bi-building me-1 text-muted" />
              {job.company}
            </div>
            <div className="small-muted">
              <i className="bi bi-geo-alt me-1" />
              {job.location || 'Location not listed'}
              {job.posted && <> · {timeAgo(job.posted)}</>}
            </div>
          </div>
          {job.match != null && (
            <div className="text-end flex-shrink-0">
              <div className="fs-5 fw-bold" style={{ color: scoreColor(job.match) }}>{job.match}%</div>
              <div className="small-muted">skill match</div>
            </div>
          )}
        </div>
        <div className="d-flex flex-wrap gap-2 my-2 small">
          {job.salary && <span className="badge text-bg-light border"><i className="bi bi-cash me-1" />{job.salary}</span>}
          {job.contract && <span className="badge text-bg-light border text-capitalize">{job.contract.replace('_', ' ')}</span>}
          {job.category && <span className="badge text-bg-light border">{job.category}</span>}
        </div>
        <p className="small text-muted mb-2">{job.description}{job.description.length >= 400 ? '…' : ''}</p>
        {job.skills.length > 0 && (
          <div className="mb-2">
            {job.matching_skills.map((s) => <SkillBadge key={s} name={s} variant="have" />)}
            {job.missing_skills.map((s) => <SkillBadge key={s} name={s} variant="missing" />)}
          </div>
        )}
        <div className="mt-auto">
          <a href={job.url} target="_blank" rel="noopener noreferrer" className="btn btn-primary btn-sm">
            View &amp; apply <i className="bi bi-box-arrow-up-right ms-1" />
          </a>
        </div>
      </div>
    </div>
  );
}

/** Live job openings from Adzuna, ranked by how well they match the student's resume skills. */
export default function LiveJobs() {
  const cfg = useApi('/jobs/config');
  const latest = useApi('/analyses/latest');
  const roles = useApi('/roles');
  const [form, setForm] = useState({ role: '', location: '', country: '' });
  const [page, setPage] = useState(1);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const topRoles = latest.data?.analysis?.recommendations?.slice(0, 3).map((r) => r.title) || [];

  const search = useCallback(async (f, p = 1) => {
    if (!f.role.trim()) return setError('Enter a job role or keyword.');
    setBusy(true);
    setError('');
    try {
      const res = await api.get('/jobs/live', { params: { role: f.role.trim(), location: f.location.trim(), country: f.country, page: p } });
      setResult(res.data);
      setPage(p);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }, []);

  // First load: search for the student's best-matching role automatically.
  useEffect(() => {
    if (!cfg.data?.enabled || latest.loading || result || busy) return;
    const first = { role: topRoles[0] || '', location: '', country: cfg.data.default_country };
    setForm(first);
    if (first.role) search(first);
  }, [cfg.data, latest.loading]); // eslint-disable-line react-hooks/exhaustive-deps

  if (cfg.loading || latest.loading) return <Loader />;
  if (cfg.error) return <ErrorAlert message={cfg.error} onRetry={cfg.reload} />;
  if (!cfg.data.enabled)
    return (
      <>
        <PageHeader title="Live Jobs" subtitle="Current openings matched to your skills." />
        <Card>
          <EmptyState icon="briefcase" title="Live jobs are not set up yet" text="The administrator needs to add a free Adzuna API key (ADZUNA_APP_ID and ADZUNA_APP_KEY). See DEPLOYMENT.md." />
        </Card>
      </>
    );

  const submit = (e) => {
    e.preventDefault();
    search(form, 1);
  };
  const quick = (role) => {
    const f = { ...form, role };
    setForm(f);
    search(f, 1);
  };

  return (
    <>
      <PageHeader title="Live Jobs" subtitle="Current openings from job boards across the web, ranked by how well they match your resume skills." />
      {!latest.data?.analysis && (
        <div className="alert alert-info">
          <i className="bi bi-info-circle me-2" />
          <Link to="/upload">Upload your resume</Link> to see how well each job matches your skills.
        </div>
      )}
      <Card className="mb-3">
        <form onSubmit={submit} className="row g-2 align-items-end">
          <div className="col-md-5">
            <label className="form-label fw-medium small" htmlFor="jrole">Job role or keyword</label>
            <input id="jrole" className="form-control" list="role-list" value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })} placeholder="e.g. Data Analyst, React developer" />
            <datalist id="role-list">{(roles.data?.roles || []).map((r) => <option key={r.slug} value={r.title} />)}</datalist>
          </div>
          <div className="col-md-3">
            <label className="form-label fw-medium small" htmlFor="jloc">Location <span className="text-muted">(optional)</span></label>
            <input id="jloc" className="form-control" value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} placeholder="e.g. Hyderabad" />
          </div>
          <div className="col-md-2">
            <label className="form-label fw-medium small" htmlFor="jcountry">Country</label>
            <select id="jcountry" className="form-select" value={form.country} onChange={(e) => setForm({ ...form, country: e.target.value })}>
              {cfg.data.countries.map((c) => <option key={c.code} value={c.code}>{c.name}</option>)}
            </select>
          </div>
          <div className="col-md-2">
            <button className="btn btn-primary w-100" disabled={busy}>
              {busy ? <span className="spinner-border spinner-border-sm" /> : <><i className="bi bi-search me-1" />Search</>}
            </button>
          </div>
        </form>
        {topRoles.length > 0 && (
          <div className="mt-2 small">
            <span className="text-muted me-2">Your top matches:</span>
            {topRoles.map((r) => (
              <button key={r} type="button" className="btn btn-sm btn-outline-primary rounded-pill me-1 mb-1" onClick={() => quick(r)} disabled={busy}>{r}</button>
            ))}
          </div>
        )}
      </Card>

      <ErrorAlert message={error} />
      {busy && !result && <Loader text="Searching live job openings..." />}
      {result && (
        <>
          <div className="d-flex justify-content-between align-items-center mb-2 small text-muted">
            <span>
              {result.total.toLocaleString()} openings for <b>{result.query.role}</b>
              {result.query.location && <> in <b>{result.query.location}</b></>} · page {page}
            </span>
          </div>
          {result.jobs.length ? (
            <div className="row g-3">
              {result.jobs.map((j) => (
                <div className="col-lg-6" key={j.id}>
                  <JobCard job={j} />
                </div>
              ))}
            </div>
          ) : (
            <Card><EmptyState icon="search" title="No openings found" text="Try a broader keyword or remove the location." /></Card>
          )}
          <div className="d-flex justify-content-center gap-2 mt-3">
            <button className="btn btn-light border" disabled={busy || page <= 1} onClick={() => search(form, page - 1)}><i className="bi bi-chevron-left" /> Previous</button>
            <button className="btn btn-light border" disabled={busy || result.jobs.length < 20} onClick={() => search(form, page + 1)}>Next <i className="bi bi-chevron-right" /></button>
          </div>
        </>
      )}
      <p className="small-muted text-center mt-3 mb-0">
        Jobs by <a href="https://www.adzuna.in" target="_blank" rel="noopener noreferrer">Adzuna</a>. Listings open on the original job site; ResumeAI is not the employer.
      </p>
    </>
  );
}
