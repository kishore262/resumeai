import { Bar, Doughnut, Line } from 'react-chartjs-2';
import { PALETTE } from '../../components/charts/register';
import { Card, ErrorAlert, Loader, PageHeader, StatCard } from '../../components/ui';
import useApi from '../../hooks/useApi';

/** Application statistics computed live by GET /api/admin/stats. */
export default function AdminDashboard() {
  const { data, loading, error, reload } = useApi('/admin/stats');
  if (loading) return <Loader />;
  if (error) return <ErrorAlert message={error} onRetry={reload} />;
  const t = data.totals;

  const daily = {
    labels: data.daily_analyses.map((d) => d.date.slice(5)),
    datasets: [{ label: 'Analyses', data: data.daily_analyses.map((d) => d.count), borderColor: '#4f46e5', backgroundColor: 'rgba(79,70,229,.12)', fill: true, tension: 0.35 }],
  };
  const roles = {
    labels: data.top_roles.map((r) => r.role),
    datasets: [{ data: data.top_roles.map((r) => r.count), backgroundColor: PALETTE, borderWidth: 0 }],
  };
  const skills = {
    labels: data.top_skills.map((s) => s.skill),
    datasets: [{ label: 'Students with skill', data: data.top_skills.map((s) => s.count), backgroundColor: '#10b981', borderRadius: 6 }],
  };
  const missing = {
    labels: data.top_missing_skills.map((s) => s.skill),
    datasets: [{ label: 'Students missing skill', data: data.top_missing_skills.map((s) => s.count), backgroundColor: '#f87171', borderRadius: 6 }],
  };
  const dist = {
    labels: data.score_distribution.map((b) => b.range),
    datasets: [{ label: 'Resumes', data: data.score_distribution.map((b) => b.count), backgroundColor: '#0ea5e9', borderRadius: 6 }],
  };
  const barOpts = (horizontal) => ({ indexAxis: horizontal ? 'y' : 'x', maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { x: { ticks: { precision: 0 }, grid: { display: !horizontal } }, y: { ticks: { precision: 0 }, grid: { display: horizontal ? false : true } } } });

  return (
    <>
      <PageHeader title="Admin Overview" subtitle="Live statistics across all students and analyses." >
        <button className="btn btn-outline-primary" onClick={reload}><i className="bi bi-arrow-clockwise me-1" /> Refresh</button>
      </PageHeader>
      <div className="row g-3 mb-3">
        <div className="col-6 col-xl-3"><StatCard icon="people" label="Registered students" value={t.students} hint={`${t.active_students} active`} /></div>
        <div className="col-6 col-xl-3"><StatCard icon="file-earmark-text" tone="sky" label="Resumes uploaded" value={t.resumes} hint={`${t.analyses} analyses run`} /></div>
        <div className="col-6 col-xl-3"><StatCard icon="award" tone="green" label="Average resume score" value={t.average_score ?? '-'} /></div>
        <div className="col-6 col-xl-3"><StatCard icon="bullseye" tone="amber" label="JD matches" value={t.jd_matches} hint={`${t.job_roles} job roles configured`} /></div>
      </div>
      <div className="row g-3 mb-3">
        <div className="col-lg-8"><Card title="Resume Analyses - Last 14 Days" icon="graph-up" className="h-100"><div className="chart-box"><Line data={daily} options={{ maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true, ticks: { precision: 0 } } } }} /></div></Card></div>
        <div className="col-lg-4"><Card title="Top Recommended Roles" icon="briefcase" className="h-100">{data.top_roles.length ? <div className="chart-box"><Doughnut data={roles} options={{ maintainAspectRatio: false, cutout: '55%', plugins: { legend: { position: 'bottom' } } }} /></div> : <p className="text-muted">No analyses yet.</p>}</Card></div>
      </div>
      <div className="row g-3">
        <div className="col-lg-4"><Card title="Most Common Skills" icon="tags" className="h-100"><div className="chart-box"><Bar data={skills} options={barOpts(true)} /></div></Card></div>
        <div className="col-lg-4"><Card title="Most Common Skill Gaps" icon="exclamation-diamond" className="h-100"><div className="chart-box"><Bar data={missing} options={barOpts(true)} /></div></Card></div>
        <div className="col-lg-4"><Card title="Resume Score Distribution" icon="bar-chart" className="h-100"><div className="chart-box"><Bar data={dist} options={barOpts(false)} /></div></Card></div>
      </div>
    </>
  );
}
