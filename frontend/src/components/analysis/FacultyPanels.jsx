// Views for faculty (teaching) resumes evaluated on the academic track.
import { Bar, Doughnut } from 'react-chartjs-2';
import { Card, ProgressBar, SkillBadge, StatCard, scoreColor } from '../ui';

const TYPE_LABEL = { journal: 'Journal', conference: 'Conference', book: 'Book / chapter', patent: 'Patent' };
const TYPE_COLOR = { journal: '#4f46e5', conference: '#0ea5e9', book: '#f59e0b', patent: '#10b981' };

const TIER_STYLE = { Outstanding: 'success', Strong: 'primary', Active: 'info', Emerging: 'warning', 'Not yet started': 'secondary' };

export function TierBadge({ tier }) {
  if (!tier) return null;
  return <span className={`badge text-bg-${TIER_STYLE[tier.level] || 'secondary'}`} title={tier.description}><i className="bi bi-stars me-1" />{tier.level} researcher</span>;
}

function List({ items, empty }) {
  if (!items?.length) return <p className="small text-muted mb-0">{empty}</p>;
  return <ul className="small ps-3 mb-0">{items.map((x, i) => <li key={i} className="mb-1">{x}</li>)}</ul>;
}

/** Faculty profile summary: branch, qualifications, teaching record and research IDs. */
export function FacultyOverview({ analysis }) {
  const { academic: ac, candidate: c } = analysis;
  const p = ac.profile;
  const ids = p.research_ids;
  const idList = [['orcid', 'ORCID'], ['google_scholar', 'Google Scholar'], ['scopus', 'Scopus ID'], ['vidwan', 'Vidwan'], ['researchgate', 'ResearchGate']];
  return (
    <div className="row g-3">
      <div className="col-6 col-xl-3"><StatCard icon="building" label="Department / branch" value={ac.branch?.code || '-'} hint={ac.branch?.name} /></div>
      <div className="col-6 col-xl-3"><StatCard icon="mortarboard" tone="violet" label="Ph.D." value={p.phd_status ? p.phd_status[0].toUpperCase() + p.phd_status.slice(1) : 'Not found'} hint={p.has_pg ? "Master's degree: yes" : "Master's degree: not found"} /></div>
      <div className="col-6 col-xl-3"><StatCard icon="person-workspace" tone="green" label="Teaching experience" value={`${p.teaching_years} yrs`} hint={p.industry_years ? `+ ${p.industry_years} yrs industry` : undefined} /></div>
      <div className="col-6 col-xl-3"><StatCard icon="journal-text" tone="amber" label="Journal papers" value={ac.counts.journals} hint={`${ac.counts.journals_sci} SCI/WoS · ${ac.counts.journals_indexed} indexed in total`} /></div>
      {ac.research_tier && (
        <div className="col-12">
          <div className="card-x"><div className="card-x-body py-2 d-flex flex-wrap align-items-center gap-2">
            <TierBadge tier={ac.research_tier} />
            <span className="small">{ac.research_tier.description}</span>
            {ac.counts.stated && <span className="small text-muted">(includes totals stated in the resume: {ac.counts.stated.listed_journals} papers are listed individually)</span>}
          </div></div>
        </div>
      )}

      <div className="col-lg-4">
        <Card title="Candidate" icon="person-vcard" className="mb-3">
          <div className="fs-5 fw-bold">{c.name || <span className="text-muted">Name not detected</span>}</div>
          <div className="small mt-2"><i className="bi bi-envelope me-2 text-muted" />{c.email || 'Email not found'}</div>
          <div className="small mt-1"><i className="bi bi-telephone me-2 text-muted" />{c.phone || 'Phone not found'}</div>
          <hr />
          <div className="small-muted mb-1">Research profiles</div>
          {idList.map(([k, label]) => (
            <div key={k} className="small">
              <i className={`bi bi-${ids[k] ? 'check-circle-fill text-success' : 'x-circle text-danger'} me-2`} />{label}
            </div>
          ))}
          {c.links.length > 0 && <div className="mt-2">{c.links.map((l) => <div key={l} className="small text-truncate"><a href={l.startsWith('http') ? l : `https://${l}`} target="_blank" rel="noopener noreferrer">{l}</a></div>)}</div>}
        </Card>
        <Card title="Qualifications" icon="mortarboard" className="mb-3">
          {c.education.map((e, i) => (
            <div key={i} className="mb-2">
              <div className="fw-semibold">{e.degree || 'Qualification'}{e.field ? ` - ${e.field}` : ''}</div>
              {e.institution && <div className="small">{e.institution}</div>}
              <div className="small-muted">{[e.year, e.grade].filter(Boolean).join(' · ')}</div>
            </div>
          ))}
          <div className="small mt-2"><span className="text-muted">NET / SET / GATE:</span> {p.exams.length ? p.exams.join(', ') : 'Not mentioned'}</div>
        </Card>
        <Card title="Professional memberships" icon="people">
          {p.memberships.length ? p.memberships.map((m) => <SkillBadge key={m} name={m} variant="have" />) : <p className="small text-muted mb-0">None found.</p>}
        </Card>
      </div>

      <div className="col-lg-8">
        <Card title="Teaching posts" icon="person-workspace" className="mb-3">
          {p.teaching_roles.length ? p.teaching_roles.map((r, i) => (
            <div key={i} className="mb-2">
              <div className="fw-semibold">{r.title}</div>
              <div className="small-muted">{[r.subtitle, r.duration].filter(Boolean).join(' · ')}{r.months ? ` · ${(r.months / 12).toFixed(1)} yrs` : ''}</div>
            </div>
          )) : <p className="small text-muted mb-0">No teaching posts with dates were found.</p>}
        </Card>
        <div className="row g-3 mb-3">
          <div className="col-md-6">
            <Card title="Subjects taught" icon="book" className="h-100">
              {p.subjects_taught.length ? p.subjects_taught.map((s) => <SkillBadge key={s} name={s} icon="" />) : <p className="small text-muted mb-0">Add a 'Subjects Taught' section.</p>}
            </Card>
          </div>
          <div className="col-md-6">
            <Card title="Research interests" icon="lightbulb" className="h-100">
              {p.research_interests.length ? p.research_interests.map((s) => <SkillBadge key={s} name={s} variant="soft" icon="" />) : <p className="small text-muted mb-0">Add a 'Research Interests' section.</p>}
            </Card>
          </div>
        </div>
        <div className="row g-3">
          <div className="col-md-6">
            <Card title={`FDPs / workshops (${p.fdps.length}) · NPTEL (${p.nptel_certifications})`} icon="easel" className="h-100">
              <List items={p.fdps} empty="No FDPs or workshops listed." />
            </Card>
          </div>
          <div className="col-md-6">
            <Card title="Research projects & Ph.D. guidance" icon="clipboard-data" className="h-100">
              <div className="small mb-2">Ph.D. scholars guided: <b>{p.phd_guided}</b> · currently guiding: <b>{p.phd_guiding}</b></div>
              <List items={p.research_projects} empty="No funded projects listed." />
              {p.administration.length > 0 && <><div className="small-muted mt-2 mb-1">Administrative roles</div><List items={p.administration} /></>}
            </Card>
          </div>
        </div>
      </div>
    </div>
  );
}

/** Publications record with charts: type mix, indexing and papers per year. */
export function PublicationsPanel({ academic }) {
  const { counts, publications } = academic;
  const types = ['journal', 'conference', 'book', 'patent'];
  const mix = {
    labels: types.map((t) => TYPE_LABEL[t]),
    datasets: [{ data: [counts.journals, counts.conferences, counts.books, counts.patents], backgroundColor: types.map((t) => TYPE_COLOR[t]), borderWidth: 0 }],
  };
  const cls = counts.journals_by_class || counts.by_index;
  const idx = {
    labels: Object.keys(cls),
    datasets: [{ label: 'Journal papers', data: Object.values(cls), backgroundColor: ['#10b981', '#4f46e5', '#0ea5e9', '#cbd5e1'], borderRadius: 6 }],
  };
  const years = {
    labels: Object.keys(counts.by_year),
    datasets: [{ label: 'Papers', data: Object.values(counts.by_year), backgroundColor: '#0ea5e9', borderRadius: 6 }],
  };
  const barOpts = { maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true, ticks: { precision: 0 } }, x: { grid: { display: false } } } };
  return (
    <div className="row g-3">
      <div className="col-lg-4">
        <Card title="Publication mix" icon="pie-chart" className="h-100">
          <div className="chart-box sm"><Doughnut data={mix} options={{ maintainAspectRatio: false, cutout: '60%', plugins: { legend: { position: 'bottom' } } }} /></div>
          <ProgressBar label="Journal papers that are indexed" value={counts.journals ? Math.round((100 * counts.journals_indexed) / counts.journals) : 0} right={`${counts.journals_indexed} / ${counts.journals}`} />
        </Card>
      </div>
      <div className="col-lg-4">
        <Card title="Journal papers by indexing" icon="patch-check" className="h-100" actions={<TierBadge tier={academic.research_tier} />}>
          <div className="chart-box sm"><Bar data={idx} options={barOpts} /></div>
          <p className="small-muted mt-2 mb-0">Each paper is counted once, by its highest index. Scoring weight per paper: SCI/SCIE/WoS 5, Scopus 4, UGC-CARE 3, other journals 2.</p>
          {counts.stated && <p className="small text-warning-emphasis mt-1 mb-0"><i className="bi bi-info-circle me-1" />Includes totals stated in the resume ({counts.stated.listed_journals} papers listed individually).</p>}
        </Card>
      </div>
      <div className="col-lg-4">
        <Card title="Papers per year" icon="graph-up" className="h-100">
          {years.labels.length ? <div className="chart-box sm"><Bar data={years} options={barOpts} /></div> : <p className="small text-muted">No years found in the publication entries.</p>}
        </Card>
      </div>
      <div className="col-12">
        <Card title={`All publications (${publications.length})`} icon="journal-text" bodyClass="p-0">
          {publications.length ? (
            <div className="table-responsive">
              <table className="table table-x">
                <thead><tr><th>Type</th><th>Publication</th><th>Indexing</th><th>Year</th></tr></thead>
                <tbody>
                  {publications.map((p, i) => (
                    <tr key={i}>
                      <td><span className="badge" style={{ background: TYPE_COLOR[p.type] }}>{TYPE_LABEL[p.type]}</span></td>
                      <td className="small">{p.text}</td>
                      <td className="small text-nowrap">
                        {p.indexing.length ? p.indexing.map((x) => <span key={x} className="badge text-bg-success me-1">{x}</span>) : p.type === 'journal' ? <span className="badge text-bg-warning">Not stated</span> : '-'}
                        {p.publishers.map((x) => <span key={x} className="badge text-bg-light border me-1">{x}</span>)}
                      </td>
                      <td className="small">{p.year || '-'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p className="small text-muted p-3 mb-0">No publications were found. Add a 'Journal Publications' section listing each paper in citation format (authors, title, journal, volume, pages, year) and its indexing.</p>
          )}
        </Card>
      </div>
    </div>
  );
}

/** Eligibility for each faculty cadre against the configured norms. */
export function CadrePanel({ academic }) {
  return (
    <div className="row g-3">
      {academic.cadres.map((c) => (
        <div className="col-lg-4" key={c.slug}>
          <div className="card-x h-100">
            <div className="card-x-body d-flex flex-column h-100">
              <div className="d-flex justify-content-between align-items-start mb-2">
                <div>
                  <div className="fw-bold">{c.title}</div>
                  {c.eligible ? <span className="badge text-bg-success">Eligible</span> : <span className="badge text-bg-secondary">Not yet eligible</span>}
                </div>
                <div className="text-end">
                  <div className="fs-4 fw-bold" style={{ color: scoreColor(c.match_percentage) }}>{Math.round(c.match_percentage)}%</div>
                  <div className="small-muted">criteria met</div>
                </div>
              </div>
              <table className="table table-sm small mb-2">
                <thead><tr><th>Criterion</th><th>Need</th><th>You</th></tr></thead>
                <tbody>
                  {c.criteria.map((k) => (
                    <tr key={k.label}>
                      <td><i className={`bi bi-${k.met ? 'check-circle-fill text-success' : 'x-circle-fill text-danger'} me-1`} />{k.label}</td>
                      <td className="text-nowrap">{k.required}</td>
                      <td className="text-nowrap fw-medium">{k.actual}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <p className="small mb-2">{c.explanation}</p>
              <p className="small-muted mt-auto mb-0">{c.notes}</p>
            </div>
          </div>
        </div>
      ))}
      <div className="col-12">
        <p className="small-muted mb-0"><i className="bi bi-info-circle me-1" />{academic.norms_note}</p>
      </div>
    </div>
  );
}
