import { Doughnut, PolarArea } from 'react-chartjs-2';
import { PALETTE } from '../charts/register';
import { Card, SkillBadge } from '../ui';

/** Detected skills grouped by domain, with charts. */
export default function SkillsPanel({ skills }) {
  const categories = Object.entries(skills.by_category);
  const byName = Object.fromEntries(skills.all.map((s) => [s.name, s]));

  const catData = {
    labels: categories.map(([c]) => c),
    datasets: [{ data: categories.map(([, list]) => list.length), backgroundColor: PALETTE.map((c) => c + 'cc'), borderWidth: 1 }],
  };
  const levels = ['Advanced', 'Intermediate', 'Beginner'];
  const levelData = {
    labels: levels,
    datasets: [{ data: levels.map((l) => skills.all.filter((s) => s.level === l).length), backgroundColor: ['#10b981', '#4f46e5', '#cbd5e1'], borderWidth: 0 }],
  };

  return (
    <div className="row g-3">
      <div className="col-md-4">
        <Card title="Summary" icon="clipboard-data" className="h-100">
          <div className="d-flex justify-content-around text-center mb-3">
            <div><div className="stat-value text-primary">{skills.counts.technical}</div><div className="stat-label">Technical</div></div>
            <div><div className="stat-value" style={{ color: '#7c3aed' }}>{skills.counts.soft}</div><div className="stat-label">Soft skills</div></div>
            <div><div className="stat-value">{categories.length}</div><div className="stat-label">Domains</div></div>
          </div>
          <div className="chart-box sm">
            <Doughnut data={levelData} options={{ maintainAspectRatio: false, cutout: '60%', plugins: { legend: { position: 'bottom' } } }} />
          </div>
          <p className="small-muted mt-2 mb-0">Proficiency is estimated from how often and where a skill appears (skills list vs. projects and experience).</p>
        </Card>
      </div>
      <div className="col-md-8">
        <Card title="Skills by Domain" icon="pie-chart" className="h-100">
          <div className="chart-box">
            <PolarArea data={catData} options={{ maintainAspectRatio: false, plugins: { legend: { position: 'right' } }, scales: { r: { ticks: { display: false } } } }} />
          </div>
        </Card>
      </div>
      <div className="col-lg-6">
        <Card title="Programming Languages" icon="code-slash">
          {skills.programming_languages.length ? skills.programming_languages.map((n) => <SkillBadge key={n} name={n} variant="have" level={byName[n]?.level} />) : <span className="text-muted">None detected</span>}
        </Card>
      </div>
      <div className="col-lg-6">
        <Card title="Soft Skills" icon="people">
          {skills.soft.length ? (
            skills.all.filter((s) => s.type === 'soft').map((s) => (
              <SkillBadge key={s.name} name={s.name} variant="soft" icon={s.source === 'semantic' ? 'stars' : 'person-check'} level={s.source === 'semantic' ? 'AI inferred' : null} />
            ))
          ) : (
            <span className="text-muted">No soft skills detected. Describe teamwork, leadership and communication in your bullet points.</span>
          )}
        </Card>
      </div>
      <div className="col-12">
        <Card title="All Detected Skills by Domain" icon="tags">
          <div className="row g-3">
            {categories.map(([cat, list]) => (
              <div className="col-md-6 col-xl-4" key={cat}>
                <div className="fw-semibold small text-muted mb-2">{cat} ({list.length})</div>
                {list.map((n) => (
                  <SkillBadge key={n} name={n} variant={byName[n]?.type === 'soft' ? 'soft' : 'neutral'} level={byName[n]?.level} icon="" />
                ))}
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}
