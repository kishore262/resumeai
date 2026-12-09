import { Card, SkillBadge } from '../ui';

function Entries({ items, empty, icon }) {
  if (!items?.length) return <p className="text-muted small mb-0">{empty}</p>;
  return items.map((e, i) => (
    <div key={i} className="mb-3">
      <div className="fw-semibold">
        <i className={`bi bi-${icon} me-2 text-primary`} />
        {e.title}
      </div>
      {(e.subtitle || e.duration) && <div className="small-muted ms-4">{[e.subtitle, e.duration && !e.subtitle?.includes(e.duration) ? e.duration : null].filter(Boolean).join(' · ')}</div>}
      {e.details?.length > 0 && (
        <ul className="small ms-2 mb-0 mt-1">
          {e.details.map((d, j) => (
            <li key={j}>{d}</li>
          ))}
        </ul>
      )}
    </div>
  ));
}

/** Structured information the NLP parser extracted from the resume. */
export default function OverviewPanel({ analysis }) {
  const c = analysis.candidate;
  const s = analysis.skills;
  return (
    <div className="row g-3">
      <div className="col-lg-4">
        <Card title="Candidate" icon="person-vcard" className="mb-3">
          <div className="fs-5 fw-bold">{c.name || <span className="text-muted">Name not detected</span>}</div>
          <div className="small mt-2"><i className="bi bi-envelope me-2 text-muted" />{c.email || 'Email not found'}</div>
          <div className="small mt-1"><i className="bi bi-telephone me-2 text-muted" />{c.phone || 'Phone not found'}</div>
          {c.links.map((l) => (
            <div className="small mt-1" key={l}>
              <i className={`bi bi-${l.includes('github') ? 'github' : l.includes('linkedin') ? 'linkedin' : 'link-45deg'} me-2 text-muted`} />
              <a href={l.startsWith('http') ? l : `https://${l}`} target="_blank" rel="noopener noreferrer">{l}</a>
            </div>
          ))}
          <hr />
          <div className="small-muted">Sections detected</div>
          <div className="mt-1">{c.sections_found.map((x) => <SkillBadge key={x} name={x} icon="" />)}</div>
        </Card>
        <Card title="Education" icon="mortarboard" className="mb-3">
          {c.education.length ? (
            c.education.map((e, i) => (
              <div key={i} className="mb-3">
                <div className="fw-semibold">{e.degree || 'Qualification'}{e.field ? ` - ${e.field}` : ''}</div>
                {e.institution && <div className="small">{e.institution}</div>}
                <div className="small-muted">{[e.year, e.grade].filter(Boolean).join(' · ')}</div>
              </div>
            ))
          ) : (
            <p className="text-muted small mb-0">No education details found.</p>
          )}
        </Card>
        <Card title="Certifications" icon="patch-check">
          {c.certifications.length ? (
            <ul className="small ps-3 mb-0">{c.certifications.map((x) => <li key={x}>{x}</li>)}</ul>
          ) : (
            <p className="text-muted small mb-0">No certifications section found.</p>
          )}
        </Card>
      </div>
      <div className="col-lg-8">
        <Card title="Technical Skills, Frameworks & Tools" icon="cpu" className="mb-3">
          <div className="small-muted mb-1">Programming languages</div>
          <div className="mb-2">{s.programming_languages.map((n) => <SkillBadge key={n} name={n} variant="have" />)}</div>
          <div className="small-muted mb-1">Frameworks, libraries &amp; tools</div>
          <div>{s.frameworks_tools.map((n) => <SkillBadge key={n} name={n} icon="" />)}</div>
        </Card>
        <Card title={`Projects (${c.projects.length})`} icon="kanban" className="mb-3">
          <Entries items={c.projects} icon="folder2" empty="No projects section detected." />
        </Card>
        <Card title={`Internships (${c.internships.length})`} icon="briefcase" className="mb-3">
          <Entries items={c.internships} icon="building" empty="No internships detected." />
        </Card>
        <Card title={`Work Experience (${c.experience.length})`} icon="person-workspace" className="mb-3">
          <Entries items={c.experience} icon="building" empty="No work experience detected." />
        </Card>
        {c.achievements.length > 0 && (
          <Card title="Achievements & Activities" icon="trophy">
            <ul className="small ps-3 mb-0">{c.achievements.map((x) => <li key={x}>{x}</li>)}</ul>
          </Card>
        )}
      </div>
    </div>
  );
}
