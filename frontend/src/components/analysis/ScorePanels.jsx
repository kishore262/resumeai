import { Bar, Doughnut } from 'react-chartjs-2';
import { Card, ProgressBar, scoreColor } from '../ui';

/** Circular gauge for the overall resume score. */
export function ScoreRing({ score, grade, size = 180 }) {
  const color = scoreColor(score);
  const data = { datasets: [{ data: [score, 100 - score], backgroundColor: [color, '#eef2f7'], borderWidth: 0, cutout: '78%' }] };
  return (
    <div className="position-relative mx-auto" style={{ width: size, height: size }}>
      <Doughnut data={data} options={{ plugins: { tooltip: { enabled: false }, legend: { display: false } }, maintainAspectRatio: false }} />
      <div className="score-ring-label">
        <span className="num" style={{ color }}>{score}</span>
        <span className="small-muted">out of 100</span>
        {grade && <span className="badge mt-1" style={{ background: color }}>{grade}</span>}
      </div>
    </div>
  );
}

const LABELS = {
  skills: 'Skills', education: 'Education', projects: 'Projects', experience: 'Internships & Experience', certifications: 'Certifications', structure: 'Resume Structure',
  // Faculty (academic) resume categories
  qualifications: 'Qualifications (Ph.D., M.Tech, NET/SET)', publications: 'Journal & Conference Publications', teaching: 'Teaching Experience',
  research: 'Patents, Projects & Ph.D. Guidance', development: 'FDPs, NPTEL & Memberships', profile: 'Academic Profile & IDs',
};

export function ScoreBreakdown({ score }) {
  return (
    <>
      {score.breakdown.map((b) => {
        const pct = Math.round((b.score / b.max) * 100);
        return <ProgressBar key={b.category} label={LABELS[b.category]} value={pct} right={`${b.score} / ${b.max}`} />;
      })}
    </>
  );
}

export function ScoreBreakdownChart({ score }) {
  const data = {
    labels: score.breakdown.map((b) => LABELS[b.category]),
    datasets: [
      { label: 'Your score', data: score.breakdown.map((b) => b.score), backgroundColor: '#4f46e5', borderRadius: 6 },
      { label: 'Maximum', data: score.breakdown.map((b) => b.max - b.score), backgroundColor: '#e0e7ff', borderRadius: 6 },
    ],
  };
  return (
    <div className="chart-box">
      <Bar data={data} options={{ indexAxis: 'y', maintainAspectRatio: false, scales: { x: { stacked: true, grid: { display: false } }, y: { stacked: true, grid: { display: false } } }, plugins: { legend: { position: 'bottom' } } }} />
    </div>
  );
}

export function Suggestions({ suggestions }) {
  const tone = { high: 'danger', medium: 'warning', low: 'info' };
  if (!suggestions?.length) return <p className="text-success mb-0"><i className="bi bi-check2-circle me-1" /> No major issues found. Great job!</p>;
  return (
    <ul className="list-unstyled mb-0">
      {suggestions.map((s, i) => (
        <li key={i} className="d-flex gap-2 mb-3">
          <span className={`badge text-bg-${tone[s.priority]} align-self-start text-capitalize`} style={{ minWidth: 62 }}>{s.priority}</span>
          <div>
            <div className="small fw-semibold text-muted">{s.category}</div>
            <div>{s.text}</div>
          </div>
        </li>
      ))}
    </ul>
  );
}

export function ScoreTab({ score }) {
  return (
    <div className="row g-3">
      <div className="col-lg-4">
        <Card title="Overall Resume Score" icon="award" className="h-100">
          <ScoreRing score={score.total} grade={score.grade} />
          <div className="row text-center mt-3 small">
            {(score.stats_display || [['Words', score.stats.word_count], ['Action verbs', score.stats.action_verbs], ['Metrics', score.stats.quantified_achievements]]).map(([label, value]) => (
              <div className="col" key={label}><div className="fw-bold fs-5">{value}</div><div className="text-muted">{label}</div></div>
            ))}
          </div>
        </Card>
      </div>
      <div className="col-lg-8">
        <Card title="Score Breakdown" icon="bar-chart" className="h-100">
          <ScoreBreakdownChart score={score} />
        </Card>
      </div>
      <div className="col-12">
        <Card title="Actionable Improvement Suggestions" icon="lightbulb">
          <Suggestions suggestions={score.suggestions} />
        </Card>
      </div>
    </div>
  );
}
