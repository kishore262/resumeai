import { Line } from 'react-chartjs-2';
import { Link } from 'react-router-dom';
import { RoleGapsChart } from '../components/analysis/GapPanel';
import { ScoreBreakdown, ScoreRing } from '../components/analysis/ScorePanels';
import { Card, EmptyState, ErrorAlert, ImportanceTag, Loader, PageHeader, ProgressBar, SkillBadge, StatCard, fmtDate, scoreColor } from '../components/ui';
import { useAuth } from '../context/AuthContext';
import useApi from '../hooks/useApi';

/** Student dashboard - every number comes from GET /api/dashboard (the student's stored analyses). */
export default function Dashboard() {
  const { user } = useAuth();
  const { data, loading, error, reload } = useApi('/dashboard');

  if (loading) return <Loader text="Loading your dashboard..." />;
  if (error) return <ErrorAlert message={error} onRetry={reload} />;

  const { stats, latest, score_history: history, jd_history: jd } = data;
  const first = user.name.split(' ')[0];

  if (!latest) {
    return (
      <>
        <PageHeader title={`Welcome, ${first}`} subtitle="Let's analyse your resume." />
        <Card>
          <EmptyState icon="file-earmark-arrow-up" title="Upload your first resume" text="Your dashboard fills in automatically once your resume is analysed: score, skills, recommended roles, skill gaps and a learning roadmap." actionTo="/upload" actionLabel="Upload resume" />
        </Card>
      </>
    );
  }

  const historyData = {
    labels: history.map((h) => fmtDate(h.date)),
    datasets: [{ label: 'Resume score', data: history.map((h) => h.score), borderColor: '#4f46e5', backgroundColor: 'rgba(79,70,229,.12)', fill: true, tension: 0.35, pointRadius: 4 }],
  };
  const plan = latest.learning_plan;
  const gap = latest.skill_gap;

  return (
    <>
      <PageHeader title={`Welcome back, ${first}`} subtitle={`Latest analysis: ${latest.resume_filename} · ${fmtDate(latest.created_at)}`}>
        <Link to="/upload" className="btn btn-primary"><i className="bi bi-cloud-arrow-up me-1" /> Analyse new resume</Link>
      </PageHeader>

      <div className="row g-3 mb-3">
        <div className="col-6 col-xl-3"><StatCard icon="file-earmark-text" label="Resumes analysed" value={stats.analyses_run} hint={`${stats.resumes_uploaded} uploaded`} /></div>
        <div className="col-6 col-xl-3"><StatCard icon="award" tone="green" label="Latest resume score" value={stats.latest_score} hint={`Best: ${stats.best_score}`} /></div>
        <div className="col-6 col-xl-3"><StatCard icon="tags" tone="violet" label="Skills detected" value={stats.skills_detected} /></div>
        <div className="col-6 col-xl-3"><StatCard icon="bullseye" tone="amber" label="Top role match" value={stats.top_match != null ? `${stats.top_match}%` : '-'} hint={latest.recommendations[0]?.title} /></div>
      </div>

      <div className="row g-3 mb-3">
        <div className="col-lg-4">
          <Card title="Resume Score" icon="award" className="h-100" actions={<Link to={`/analysis/${latest.id}?tab=score`} className="small">Details</Link>}>
            <ScoreRing score={latest.score.total} grade={latest.score.grade} size={160} />
            <div className="mt-3"><ScoreBreakdown score={latest.score} /></div>
          </Card>
        </div>
        <div className="col-lg-8">
          <Card title="Top Recommended Career Roles" icon="briefcase" className="h-100" actions={<Link to={`/analysis/${latest.id}?tab=roles`} className="small">All roles</Link>}>
            {latest.recommendations.map((r) => (
              <div key={r.slug} className="mb-3">
                <ProgressBar label={r.title} value={r.match_percentage} />
                <div className="small-muted">
                  {r.matching_skills.length} matching · {r.missing_skills.length} missing
                  {r.missing_skills.length > 0 && <> · next: {r.missing_skills.slice(0, 3).map((m) => m.name).join(', ')}</>}
                </div>
              </div>
            ))}
          </Card>
        </div>
      </div>

      <div className="row g-3 mb-3">
        <div className="col-lg-6">
          <Card title="Skill Analysis" icon="cpu" className="h-100" actions={<Link to={`/analysis/${latest.id}?tab=skills`} className="small">Details</Link>}>
            {Object.entries(latest.skills.by_category).slice(0, 6).map(([cat, list]) => (
              <div key={cat} className="mb-2">
                <div className="small fw-semibold text-muted">{cat}</div>
                {list.map((n) => <SkillBadge key={n} name={n} variant={cat === 'Soft Skills' ? 'soft' : 'neutral'} icon="" />)}
              </div>
            ))}
          </Card>
        </div>
        <div className="col-lg-6">
          <Card title="Skill Gap - Top Roles" icon="bar-chart-steps" className="h-100" actions={<Link to={`/analysis/${latest.id}?tab=gap`} className="small">Details</Link>}>
            <RoleGapsChart gaps={latest.role_gaps} />
            {gap && (
              <div className="mt-2 small">
                <span className="fw-semibold">{gap.role}</span> readiness: <span style={{ color: scoreColor(gap.readiness) }} className="fw-bold">{gap.readiness}%</span>
                <div className="mt-1">{gap.missing_skills.slice(0, 8).map((s) => <SkillBadge key={s} name={s} variant="missing" />)}</div>
              </div>
            )}
          </Card>
        </div>
      </div>

      <div className="row g-3 mb-3">
        <div className="col-lg-6">
          <Card title={`Learning Roadmap${plan ? ` - ${plan.target_role}` : ''}`} icon="signpost-split" className="h-100" actions={<Link to={`/analysis/${latest.id}?tab=roadmap`} className="small">Full roadmap</Link>}>
            {plan && plan.phases.length ? (
              <>
                <div className="small-muted mb-2">Estimated {plan.total_weeks} weeks</div>
                {plan.phases.flatMap((p) => p.items).slice(0, 6).map((it, i) => (
                  <div key={it.skill} className="d-flex align-items-center justify-content-between border-bottom py-2">
                    <div><span className="badge text-bg-light me-2">{i + 1}</span>{it.skill} <ImportanceTag value={it.priority} /></div>
                    <span className="small-muted">Wk {it.start_week}-{it.end_week}</span>
                  </div>
                ))}
              </>
            ) : (
              <p className="text-success mb-0">No missing skills for your target role.</p>
            )}
          </Card>
        </div>
        <div className="col-lg-6">
          <Card title="Score History" icon="graph-up" className="h-100">
            {history.length > 1 ? (
              <div className="chart-box sm"><Line data={historyData} options={{ maintainAspectRatio: false, scales: { y: { min: 0, max: 100 } }, plugins: { legend: { display: false } } }} /></div>
            ) : (
              <p className="text-muted small">Upload an improved version of your resume to start tracking your progress over time.</p>
            )}
          </Card>
        </div>
      </div>

      <Card title="Job Description Matching History" icon="bullseye" actions={<Link to="/job-match" className="small">Match a new JD</Link>} bodyClass="p-0">
        {jd.length ? (
          <div className="table-responsive">
            <table className="table table-x table-hover">
              <thead><tr><th>Job</th><th>Resume</th><th>Match</th><th>Missing skills</th><th>Date</th></tr></thead>
              <tbody>
                {jd.map((m) => (
                  <tr key={m.id}>
                    <td className="fw-medium">{m.title}{m.company && <div className="small-muted">{m.company}</div>}</td>
                    <td className="small">{m.resume_filename}</td>
                    <td><span className="fw-bold" style={{ color: scoreColor(m.match_score) }}>{m.match_score}%</span></td>
                    <td className="small">{m.missing_skills.slice(0, 4).join(', ') || '-'}</td>
                    <td className="small">{fmtDate(m.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="text-muted small p-3 mb-0">No job descriptions compared yet.</p>
        )}
      </Card>
    </>
  );
}
