import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import api, { errorMessage } from '../api/client';
import { Card, ErrorAlert, Loader, PageHeader, SkillBadge, scoreColor } from '../components/ui';
import useApi from '../hooks/useApi';

const enc = encodeURIComponent;
const slug = (s) => s.trim().toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');

/**
 * Job portals where freshers apply. `url(role, location)` builds a search pre-filled with the
 * role and, where the portal supports it, entry-level / 0-experience filters. Portals without a
 * reliable search link open their fresher section instead (`prefilled: false`).
 */
const PORTALS = [
  {
    name: 'LinkedIn Jobs', icon: 'linkedin', color: '#0a66c2', prefilled: true,
    note: 'Internship + Entry level filters',
    url: (r, l) => `https://www.linkedin.com/jobs/search/?keywords=${enc(r)}&location=${enc(l || 'India')}&f_E=1%2C2`,
  },
  {
    name: 'Naukri', icon: 'search', color: '#4a90e2', prefilled: true,
    note: '0 years experience filter',
    url: (r, l) => `https://www.naukri.com/${slug(r)}-jobs${l ? `-in-${slug(l)}` : ''}?k=${enc(r)}${l ? `&l=${enc(l)}` : ''}&experience=0`,
  },
  {
    name: 'Indeed', icon: 'briefcase', color: '#2557a7', prefilled: true,
    note: 'Fresher keyword search',
    url: (r, l) => `https://in.indeed.com/jobs?q=${enc(`${r} fresher`)}&l=${enc(l)}`,
  },
  {
    name: 'Foundit (Monster)', icon: 'binoculars', color: '#6e00be', prefilled: true,
    note: '0-1 years experience filter',
    url: (r, l) => `https://www.foundit.in/srp/results?query=${enc(r)}${l ? `&locations=${enc(l)}` : ''}&experienceRanges=0~1`,
  },
  {
    name: 'Glassdoor', icon: 'door-open', color: '#0caa41', prefilled: true,
    note: 'Fresher keyword search',
    url: (r) => `https://www.glassdoor.co.in/Job/jobs.htm?sc.keyword=${enc(`${r} fresher`)}`,
  },
  {
    name: 'Internshala', icon: 'mortarboard', color: '#008bdc', prefilled: false,
    note: 'Fresher jobs & internships for students',
    url: () => 'https://internshala.com/fresher-jobs/',
  },
  {
    name: 'Unstop', icon: 'trophy', color: '#1c4980', prefilled: false,
    note: 'Campus hiring, hackathons, graduate programs',
    url: () => 'https://unstop.com/jobs',
  },
  {
    name: 'Wellfound (startups)', icon: 'rocket-takeoff', color: '#000000', prefilled: false,
    note: 'Startup jobs, many open to freshers',
    url: () => 'https://wellfound.com/jobs',
  },
  {
    name: 'National Career Service', icon: 'bank', color: '#d35400', prefilled: false,
    note: 'Government of India job portal (free)',
    url: () => 'https://www.ncs.gov.in/',
  },
];

function timeAgo(iso) {
  if (!iso) return '';
  const days = Math.floor((Date.now() - new Date(iso).getTime()) / 86400000);
  if (days <= 0) return 'Today';
  if (days === 1) return 'Yesterday';
  return `${days} days ago`;
}

function PortalCard({ portal, role, location }) {
  return (
    <a href={portal.url(role, location)} target="_blank" rel="noopener noreferrer" className="card-x d-block h-100 text-decoration-none text-reset portal-card">
      <div className="card-x-body d-flex gap-3 align-items-start">
        <div className="stat-icon flex-shrink-0" style={{ background: `${portal.color}15`, color: portal.color }}>
          <i className={`bi bi-${portal.icon}`} />
        </div>
        <div className="min-w-0 flex-grow-1">
          <div className="fw-semibold d-flex justify-content-between gap-2">
            {portal.name}
            <i className="bi bi-box-arrow-up-right text-muted small" />
          </div>
          <div className="small-muted">{portal.note}</div>
          <div className="small mt-1 text-primary">
            {portal.prefilled ? <>Search “{role}”{location ? ` in ${location}` : ''}</> : 'Open fresher section'}
          </div>
        </div>
      </div>
    </a>
  );
}

function JobCard({ job }) {
  return (
    <div className="card-x h-100">
      <div className="card-x-body d-flex flex-column h-100">
        <div className="d-flex justify-content-between gap-2">
          <div className="min-w-0">
            <div className="fw-bold">{job.title}</div>
            <div className="small"><i className="bi bi-building me-1 text-muted" />{job.company}</div>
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
          {job.fresher_friendly && <span className="badge text-bg-success"><i className="bi bi-mortarboard me-1" />Fresher friendly</span>}
          {job.salary && <span className="badge text-bg-light border"><i className="bi bi-cash me-1" />{job.salary}</span>}
          {job.contract && <span className="badge text-bg-light border text-capitalize">{job.contract.replace('_', ' ')}</span>}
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

/**
 * Fresher Jobs: one-click searches on job portals (works without any setup), plus live
 * in-app listings from Adzuna once ADZUNA_APP_ID / ADZUNA_APP_KEY are configured.
 */
export default function FresherJobs() {
  const cfg = useApi('/jobs/config');
  const latest = useApi('/analyses/latest');
  const roles = useApi('/roles');
  const [form, setForm] = useState({ role: '', location: '', country: 'in' });
  const [active, setActive] = useState({ role: '', location: '' }); // what the portal links use
  const [page, setPage] = useState(1);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const topRoles = latest.data?.analysis?.recommendations?.slice(0, 3).map((r) => r.title) || [];
  const liveEnabled = !!cfg.data?.enabled;

  const searchLive = useCallback(async (f, p = 1) => {
    setBusy(true);
    setError('');
    try {
      const res = await api.get('/jobs/live', { params: { role: f.role, location: f.location, country: f.country, page: p, fresher: 1 } });
      setResult(res.data);
      setPage(p);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }, []);

  const run = (f) => {
    const clean = { ...f, role: f.role.trim(), location: f.location.trim() };
    if (!clean.role) return setError('Enter a job role or keyword.');
    setError('');
    setForm(clean);
    setActive({ role: clean.role, location: clean.location });
    if (liveEnabled) searchLive(clean, 1);
  };

  // First load: use the student's best-matching role.
  useEffect(() => {
    if (latest.loading || cfg.loading || active.role) return;
    const first = { role: topRoles[0] || 'Software Developer', location: '', country: cfg.data?.default_country || 'in' };
    run(first);
  }, [latest.loading, cfg.loading]); // eslint-disable-line react-hooks/exhaustive-deps

  if (latest.loading || cfg.loading) return <Loader />;

  return (
    <>
      <PageHeader title="Fresher Jobs" subtitle="Find entry-level jobs and internships for your matched roles, and apply on the job portals." />
      {!latest.data?.analysis && (
        <div className="alert alert-info">
          <i className="bi bi-info-circle me-2" />
          <Link to="/upload">Upload your resume</Link> to get searches for your best-matching roles.
        </div>
      )}

      <Card className="mb-3">
        <form onSubmit={(e) => { e.preventDefault(); run(form); }} className="row g-2 align-items-end">
          <div className="col-md-5">
            <label className="form-label fw-medium small" htmlFor="jrole">Job role or keyword</label>
            <input id="jrole" className="form-control" list="role-list" value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })} placeholder="e.g. Data Analyst, React developer" />
            <datalist id="role-list">{(roles.data?.roles || []).map((r) => <option key={r.slug} value={r.title} />)}</datalist>
          </div>
          <div className="col-md-4">
            <label className="form-label fw-medium small" htmlFor="jloc">City <span className="text-muted">(optional)</span></label>
            <input id="jloc" className="form-control" value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} placeholder="e.g. Hyderabad, Bengaluru" />
          </div>
          <div className="col-md-3">
            <button className="btn btn-primary w-100" disabled={busy}>
              {busy ? <span className="spinner-border spinner-border-sm" /> : <><i className="bi bi-search me-1" />Find fresher jobs</>}
            </button>
          </div>
        </form>
        {topRoles.length > 0 && (
          <div className="mt-2 small">
            <span className="text-muted me-2">Your top matches:</span>
            {topRoles.map((r) => (
              <button key={r} type="button" className={`btn btn-sm rounded-pill me-1 mb-1 ${active.role === r ? 'btn-primary' : 'btn-outline-primary'}`} onClick={() => run({ ...form, role: r })} disabled={busy}>{r}</button>
            ))}
          </div>
        )}
      </Card>
      <ErrorAlert message={error} />

      {active.role && (
        <>
          <h6 className="fw-bold mb-2"><i className="bi bi-globe2 me-2 text-primary" />Apply on job portals</h6>
          <p className="small-muted mb-2">Each link opens the portal in a new tab with your search ready. Apply directly on the portal.</p>
          <div className="row g-3 mb-4">
            {PORTALS.map((p) => (
              <div className="col-md-6 col-xl-4" key={p.name}>
                <PortalCard portal={p} role={active.role} location={active.location} />
              </div>
            ))}
          </div>

          <h6 className="fw-bold mb-2"><i className="bi bi-lightning-charge me-2 text-primary" />Live fresher openings</h6>
          {!liveEnabled ? (
            <Card>
              <p className="small text-muted mb-0">
                <i className="bi bi-info-circle me-1" />
                Live listings with skill-match scores will appear here once the administrator adds the free Adzuna API key. Until then, use the job portal links above.
              </p>
            </Card>
          ) : busy && !result ? (
            <Loader text="Searching live fresher openings..." />
          ) : result ? (
            <>
              <div className="small text-muted mb-2">
                {result.total.toLocaleString()} openings for <b>{result.query.role}</b>
                {result.query.location && <> in <b>{result.query.location}</b></>} (senior roles excluded) · page {page}
              </div>
              {result.jobs.length ? (
                <div className="row g-3">
                  {result.jobs.map((j) => (
                    <div className="col-lg-6" key={j.id}><JobCard job={j} /></div>
                  ))}
                </div>
              ) : (
                <Card><p className="small text-muted mb-0">No live openings found. Try a broader keyword or remove the city, or use the portal links above.</p></Card>
              )}
              <div className="d-flex justify-content-center gap-2 mt-3">
                <button className="btn btn-light border" disabled={busy || page <= 1} onClick={() => searchLive(form, page - 1)}><i className="bi bi-chevron-left" /> Previous</button>
                <button className="btn btn-light border" disabled={busy || result.jobs.length < 20} onClick={() => searchLive(form, page + 1)}>Next <i className="bi bi-chevron-right" /></button>
              </div>
              <p className="small-muted text-center mt-3 mb-0">
                Live listings by <a href="https://www.adzuna.in" target="_blank" rel="noopener noreferrer">Adzuna</a>. Listings open on the original job site; ResumeAI is not the employer.
              </p>
            </>
          ) : null}
        </>
      )}
    </>
  );
}
