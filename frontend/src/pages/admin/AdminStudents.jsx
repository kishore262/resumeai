import { useState } from 'react';
import api, { errorMessage } from '../../api/client';
import { Card, ErrorAlert, Loader, PageHeader, SkillBadge, fmtDate, fmtDateTime, scoreColor } from '../../components/ui';
import useApi from '../../hooks/useApi';

function StudentModal({ id, onClose }) {
  const { data, loading, error } = useApi(`/admin/students/${id}`);
  return (
    <div className="modal d-block" tabIndex="-1" style={{ background: 'rgba(15,23,42,.5)' }} onClick={onClose}>
      <div className="modal-dialog modal-lg modal-dialog-scrollable" onClick={(e) => e.stopPropagation()}>
        <div className="modal-content">
          <div className="modal-header">
            <h5 className="modal-title">{data?.student?.name || 'Student'}</h5>
            <button className="btn-close" onClick={onClose} aria-label="Close" />
          </div>
          <div className="modal-body">
            {loading && <Loader />}
            <ErrorAlert message={error} />
            {data && (
              <>
                <div className="row small mb-3">
                  <div className="col-md-6"><b>Email:</b> {data.student.email}</div>
                  <div className="col-md-6"><b>Joined:</b> {fmtDate(data.student.created_at)}</div>
                  <div className="col-md-6"><b>College:</b> {data.student.profile.college || '-'}</div>
                  <div className="col-md-6"><b>Target role:</b> {data.student.profile.target_role || '-'}</div>
                  <div className="col-md-6"><b>Last login:</b> {fmtDateTime(data.student.last_login)}</div>
                </div>
                <h6 className="fw-bold">Analyses ({data.analyses.length})</h6>
                {data.analyses.map((a) => (
                  <div key={a.id} className="border rounded-3 p-3 mb-2">
                    <div className="d-flex justify-content-between">
                      <span className="fw-medium">{a.resume_filename}</span>
                      <span className="fw-bold" style={{ color: scoreColor(a.score.total) }}>Score {a.score.total}</span>
                    </div>
                    <div className="small-muted mb-1">{fmtDateTime(a.created_at)} · {a.recommendations.map((r) => `${r.title} (${r.match_percentage}%)`).join(', ')}</div>
                    <div>{a.skills.technical.slice(0, 15).map((s) => <SkillBadge key={s} name={s} icon="" />)}</div>
                  </div>
                ))}
                {!data.analyses.length && <p className="text-muted small">No analyses yet.</p>}
              </>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

export default function AdminStudents() {
  const [q, setQ] = useState('');
  const [search, setSearch] = useState('');
  const { data, loading, error, reload } = useApi(`/admin/students${search ? `?q=${encodeURIComponent(search)}` : ''}`);
  const [detail, setDetail] = useState(null);

  const toggle = async (s) => {
    const action = s.is_active ? 'deactivate' : 'reactivate';
    if (!window.confirm(`Do you want to ${action} ${s.name}'s account?`)) return;
    try {
      await api.patch(`/admin/students/${s.id}`, { is_active: !s.is_active });
      reload();
    } catch (err) {
      alert(errorMessage(err));
    }
  };

  return (
    <>
      <PageHeader title="Registered Students" subtitle="View students, their latest results, and manage account access." />
      <Card bodyClass="p-0">
        <form className="p-3 d-flex gap-2" onSubmit={(e) => { e.preventDefault(); setSearch(q.trim()); }}>
          <input className="form-control" placeholder="Search by name or email" value={q} onChange={(e) => setQ(e.target.value)} style={{ maxWidth: 360 }} aria-label="Search students" />
          <button className="btn btn-primary"><i className="bi bi-search" /></button>
          {search && <button type="button" className="btn btn-light" onClick={() => { setQ(''); setSearch(''); }}>Clear</button>}
        </form>
        {loading ? <Loader /> : error ? <div className="p-3"><ErrorAlert message={error} onRetry={reload} /></div> : (
          <div className="table-responsive">
            <table className="table table-x table-hover">
              <thead><tr><th>Student</th><th>College</th><th>Resumes</th><th>Analyses</th><th>Latest score</th><th>Top role</th><th>Joined</th><th>Status</th><th /></tr></thead>
              <tbody>
                {data.students.map((s) => (
                  <tr key={s.id}>
                    <td><div className="fw-medium">{s.name}</div><div className="small-muted">{s.email}</div></td>
                    <td className="small">{s.profile.college || '-'}</td>
                    <td>{s.resumes}</td>
                    <td>{s.analyses}</td>
                    <td className="fw-bold" style={{ color: s.latest_score != null ? scoreColor(s.latest_score) : undefined }}>{s.latest_score ?? '-'}</td>
                    <td className="small">{s.top_role || '-'}</td>
                    <td className="small">{fmtDate(s.created_at)}</td>
                    <td>{s.is_active ? <span className="badge text-bg-success">Active</span> : <span className="badge text-bg-secondary">Disabled</span>}</td>
                    <td className="text-end text-nowrap">
                      <button className="btn btn-sm btn-light me-1" onClick={() => setDetail(s.id)} title="View details"><i className="bi bi-eye" /></button>
                      <button className={`btn btn-sm btn-light ${s.is_active ? 'text-danger' : 'text-success'}`} onClick={() => toggle(s)} title={s.is_active ? 'Deactivate' : 'Reactivate'}>
                        <i className={`bi bi-${s.is_active ? 'person-slash' : 'person-check'}`} />
                      </button>
                    </td>
                  </tr>
                ))}
                {!data.students.length && <tr><td colSpan={9} className="text-center text-muted py-4">No students found.</td></tr>}
              </tbody>
            </table>
          </div>
        )}
      </Card>
      {detail && <StudentModal id={detail} onClose={() => setDetail(null)} />}
    </>
  );
}
