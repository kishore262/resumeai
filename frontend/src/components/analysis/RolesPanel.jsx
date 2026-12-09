import { Bar } from 'react-chartjs-2';
import { Card, ProgressBar, SkillBadge, scoreColor } from '../ui';

export function RoleCard({ rec, rank, onShowGap }) {
  return (
    <div className="card-x h-100">
      <div className="card-x-body">
        <div className="d-flex justify-content-between align-items-start mb-2">
          <div>
            <span className="badge text-bg-light me-2">#{rank}</span>
            <span className="fw-bold fs-6">{rec.title}</span>
            <div className="small-muted">{rec.category}</div>
          </div>
          <div className="text-end">
            <div className="fs-4 fw-bold" style={{ color: scoreColor(rec.match_percentage) }}>{rec.match_percentage}%</div>
            <div className="small-muted">match</div>
          </div>
        </div>
        <ProgressBar value={rec.skill_coverage} label="Skill coverage" />
        <ProgressBar value={rec.semantic_similarity} label="Content similarity (AI)" color="#0ea5e9" />
        <p className="small mt-2 mb-2">{rec.explanation}</p>
        <div className="small fw-semibold text-muted mb-1">Matching skills ({rec.matching_skills.length})</div>
        <div className="mb-2">{rec.matching_skills.map((s) => <SkillBadge key={s} name={s} variant="have" />)}</div>
        <div className="small fw-semibold text-muted mb-1">Missing skills ({rec.missing_skills.length})</div>
        <div>{rec.missing_skills.length ? rec.missing_skills.map((s) => <SkillBadge key={s.name} name={s.name} variant="missing" level={s.importance === 'core' ? 'core' : null} />) : <span className="small text-success">None - you meet every listed requirement.</span>}</div>
        {onShowGap && (
          <button className="btn btn-sm btn-outline-primary mt-2" onClick={() => onShowGap(rec.slug)}>
            <i className="bi bi-signpost-split me-1" /> Gap analysis &amp; roadmap
          </button>
        )}
      </div>
    </div>
  );
}

export function AllRolesChart({ scores }) {
  const sorted = [...scores].sort((a, b) => b.match_percentage - a.match_percentage);
  const data = {
    labels: sorted.map((s) => s.title),
    datasets: [{ label: 'Match %', data: sorted.map((s) => s.match_percentage), backgroundColor: sorted.map((s) => scoreColor(s.match_percentage)), borderRadius: 6 }],
  };
  return (
    <div className="chart-box" style={{ height: Math.max(260, sorted.length * 30) }}>
      <Bar data={data} options={{ indexAxis: 'y', maintainAspectRatio: false, scales: { x: { max: 100, grid: { color: '#f1f5f9' } }, y: { grid: { display: false } } }, plugins: { legend: { display: false } } }} />
    </div>
  );
}

export default function RolesPanel({ analysis, onShowGap }) {
  return (
    <div className="row g-3">
      {analysis.recommendations.map((rec, i) => (
        <div className="col-lg-6" key={rec.slug}>
          <RoleCard rec={rec} rank={i + 1} onShowGap={onShowGap} />
        </div>
      ))}
      <div className="col-12">
        <Card title="Match Across All Career Roles" icon="bar-chart-steps">
          <AllRolesChart scores={analysis.all_role_scores} />
          <p className="small-muted mt-2 mb-0">Match = 75% weighted skill coverage (core skills weigh 3x, important 2x, nice-to-have 1x) + 25% semantic similarity between your resume and the role description, computed with Sentence Transformers.</p>
        </Card>
      </div>
    </div>
  );
}
