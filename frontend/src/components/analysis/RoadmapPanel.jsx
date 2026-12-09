import { Card, ImportanceTag } from '../ui';

/** Step-by-step learning roadmap with courses and resources for each missing skill. */
export default function RoadmapPanel({ plan }) {
  if (!plan || !plan.phases.length) {
    return (
      <Card>
        <p className="mb-0 text-success">
          <i className="bi bi-trophy me-2" />
          You already have every skill listed for {plan?.target_role || 'this role'}. Focus on deeper projects and interview preparation.
        </p>
      </Card>
    );
  }
  return (
    <div className="row g-3">
      <div className="col-lg-8">
        <Card title={`Learning Roadmap - ${plan.target_role}`} icon="signpost-split" actions={<span className="badge text-bg-primary">~{plan.total_weeks} weeks</span>}>
          {plan.phases.map((phase, i) => (
            <div className="roadmap-phase" key={phase.key}>
              <span className="roadmap-dot">{i + 1}</span>
              <div className="fw-bold">{phase.title}</div>
              <div className="small-muted mb-2">{phase.description}</div>
              {phase.items.map((item) => (
                <div className="roadmap-item" key={item.skill}>
                  <div className="d-flex flex-wrap justify-content-between align-items-center gap-2">
                    <div className="fw-semibold">
                      {item.skill} <ImportanceTag value={item.priority} />
                    </div>
                    <span className="small-muted">
                      <i className="bi bi-calendar-week me-1" />
                      Week {item.start_week}
                      {item.end_week > item.start_week ? `-${item.end_week}` : ''} · {item.weeks} wk
                    </span>
                  </div>
                  <ul className="small mb-2 mt-2 ps-3">
                    {item.topics.map((t) => (
                      <li key={t}>{t}</li>
                    ))}
                  </ul>
                  {item.resources.length > 0 && (
                    <div className="d-flex flex-wrap gap-2 mb-2">
                      {item.resources.map((r) => (
                        <a key={r.url} href={r.url} target="_blank" rel="noopener noreferrer" className="btn btn-sm btn-light border text-start">
                          <i className={`bi bi-${r.type === 'Course' ? 'mortarboard' : r.type === 'Practice' ? 'controller' : r.type === 'Tutorial' ? 'journal-code' : 'book'} me-1 text-primary`} />
                          {r.title} <span className="text-muted">· {r.provider}</span>
                          {r.free ? <span className="badge text-bg-success ms-1">Free</span> : <span className="badge text-bg-secondary ms-1">Paid/Audit</span>}
                        </a>
                      ))}
                    </div>
                  )}
                  <div className="small">
                    <i className="bi bi-tools me-1 text-warning" />
                    <span className="fw-medium">Practice:</span> {item.practice}
                  </div>
                </div>
              ))}
            </div>
          ))}
        </Card>
      </div>
      <div className="col-lg-4">
        <Card title="Recommended Topics" icon="journal-check" className="mb-3">
          <ol className="small ps-3 mb-0">
            {plan.recommended_topics.map((t) => (
              <li key={t} className="mb-1">{t}</li>
            ))}
          </ol>
        </Card>
        <Card title="How to use this roadmap" icon="info-circle">
          <ul className="small ps-3 mb-0">
            <li>Phases are ordered by importance for the target role: core skills first.</li>
            <li>Finish each item with the practice project and add it to your resume.</li>
            <li>Upload your updated resume to re-run the analysis and track your score.</li>
          </ul>
        </Card>
      </div>
    </div>
  );
}
