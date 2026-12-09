import { Card, ErrorAlert, Loader, PageHeader, fmtDateTime } from '../../components/ui';
import useApi from '../../hooks/useApi';

const LABELS = {
  register: ['person-plus', 'success', 'Registered'],
  login: ['box-arrow-in-right', 'secondary', 'Logged in'],
  resume_analyzed: ['cpu', 'primary', 'Resume analysed'],
  resume_deleted: ['trash', 'danger', 'Resume deleted'],
  jd_match: ['bullseye', 'warning', 'JD matched'],
  profile_update: ['person-gear', 'info', 'Profile updated'],
  password_change: ['shield-lock', 'info', 'Password changed'],
  admin_role_created: ['briefcase', 'dark', 'Role created'],
  admin_role_updated: ['briefcase', 'dark', 'Role updated'],
  admin_role_deleted: ['briefcase', 'dark', 'Role deleted'],
  admin_student_status: ['person-slash', 'dark', 'Student status changed'],
};

function describe(a) {
  const d = a.details || {};
  if (a.action === 'resume_analyzed') return `${d.filename} - score ${d.score}${d.reanalysis ? ' (re-analysis)' : ''}`;
  if (a.action === 'jd_match') return `${d.title} - ${d.score}% match`;
  if (a.action?.startsWith('admin_role')) return d.title;
  if (a.action === 'admin_student_status') return d.is_active ? 'Reactivated a student' : 'Deactivated a student';
  if (a.action === 'resume_deleted') return d.filename;
  return '';
}

export default function AdminActivity() {
  const { data, loading, error, reload } = useApi('/admin/activity?limit=200');
  if (loading) return <Loader />;
  if (error) return <ErrorAlert message={error} onRetry={reload} />;
  return (
    <>
      <PageHeader title="Activity Log" subtitle="Most recent 200 events across the application.">
        <button className="btn btn-outline-primary" onClick={reload}><i className="bi bi-arrow-clockwise me-1" /> Refresh</button>
      </PageHeader>
      <Card bodyClass="p-0">
        <div className="table-responsive">
          <table className="table table-x table-hover">
            <thead><tr><th>Time</th><th>User</th><th>Event</th><th>Details</th></tr></thead>
            <tbody>
              {data.activity.map((a) => {
                const [icon, tone, label] = LABELS[a.action] || ['dot', 'secondary', a.action];
                return (
                  <tr key={a.id}>
                    <td className="small text-nowrap">{fmtDateTime(a.created_at)}</td>
                    <td className="small">{a.user_name || '-'}</td>
                    <td><span className={`badge text-bg-${tone}`}><i className={`bi bi-${icon} me-1`} />{label}</span></td>
                    <td className="small">{describe(a)}</td>
                  </tr>
                );
              })}
              {!data.activity.length && <tr><td colSpan={4} className="text-center text-muted py-4">No activity yet.</td></tr>}
            </tbody>
          </table>
        </div>
      </Card>
    </>
  );
}
