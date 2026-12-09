import { Bar, Doughnut } from 'react-chartjs-2';
import { Card, ImportanceTag, ProgressBar, SkillBadge } from '../ui';

const IMPORTANCE = [
  ['core', 'Core'],
  ['important', 'Important'],
  ['nice', 'Nice to have'],
];

/** Skill gap analysis for one target role: readiness, charts and grouped skill lists. */
export function GapPanel({ gap }) {
  const doughnut = {
    labels: ['Skills you have', 'Missing skills'],
    datasets: [{ data: [gap.counts.have, gap.counts.missing], backgroundColor: ['#10b981', '#f87171'], borderWidth: 0 }],
  };
  const grouped = {
    labels: IMPORTANCE.map(([, l]) => l),
    datasets: [
      { label: 'Have', data: IMPORTANCE.map(([k]) => gap.by_importance[k].have.length), backgroundColor: '#10b981', borderRadius: 6 },
      { label: 'Missing', data: IMPORTANCE.map(([k]) => gap.by_importance[k].missing.length), backgroundColor: '#f87171', borderRadius: 6 },
    ],
  };
  return (
    <div className="row g-3">
      <div className="col-lg-4">
        <Card title={`Readiness for ${gap.role}`} icon="speedometer" className="h-100">
          <div className="text-center mb-2">
            <div className="stat-value" style={{ fontSize: '2.4rem' }}>{gap.readiness}%</div>
            <div className="small-muted">weighted by skill importance</div>
          </div>
          <ProgressBar value={gap.readiness} />
          <div className="chart-box sm mt-3">
            <Doughnut data={doughnut} options={{ maintainAspectRatio: false, cutout: '62%', plugins: { legend: { position: 'bottom' } } }} />
          </div>
        </Card>
      </div>
      <div className="col-lg-8">
        <Card title="Skills by Importance" icon="bar-chart" className="h-100">
          <div className="chart-box">
            <Bar data={grouped} options={{ maintainAspectRatio: false, scales: { y: { beginAtZero: true, ticks: { precision: 0 } }, x: { grid: { display: false } } }, plugins: { legend: { position: 'bottom' } } }} />
          </div>
        </Card>
      </div>
      <div className="col-md-6">
        <Card title={`Existing Skills (${gap.existing_skills.length})`} icon="check2-circle" className="h-100">
          {gap.existing_skills.length ? gap.existing_skills.map((s) => <SkillBadge key={s} name={s} variant="have" />) : <span className="text-muted">None of this role's skills were detected yet.</span>}
        </Card>
      </div>
      <div className="col-md-6">
        <Card title={`Missing Skills (${gap.missing_skills.length})`} icon="exclamation-diamond" className="h-100">
          {IMPORTANCE.map(([k]) =>
            gap.by_importance[k].missing.length ? (
              <div key={k} className="mb-2">
                <ImportanceTag value={k} />
                <div className="mt-1">{gap.by_importance[k].missing.map((s) => <SkillBadge key={s} name={s} variant="missing" />)}</div>
              </div>
            ) : null
          )}
          {!gap.missing_skills.length && <span className="text-success">You have every skill listed for this role.</span>}
        </Card>
      </div>
    </div>
  );
}

/** Side-by-side readiness for the top recommended roles. */
export function RoleGapsChart({ gaps }) {
  const data = {
    labels: gaps.map((g) => g.role),
    datasets: [
      { label: 'Skills you have', data: gaps.map((g) => g.counts.have), backgroundColor: '#10b981', borderRadius: 6 },
      { label: 'Missing skills', data: gaps.map((g) => g.counts.missing), backgroundColor: '#f87171', borderRadius: 6 },
    ],
  };
  return (
    <div className="chart-box">
      <Bar data={data} options={{ maintainAspectRatio: false, scales: { x: { stacked: true, grid: { display: false } }, y: { stacked: true, ticks: { precision: 0 } } }, plugins: { legend: { position: 'bottom' } } }} />
    </div>
  );
}
