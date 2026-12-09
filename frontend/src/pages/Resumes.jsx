import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import api, { errorMessage } from '../api/client';
import { Card, EmptyState, ErrorAlert, Loader, PageHeader, fmtDateTime, scoreColor } from '../components/ui';
import useApi from '../hooks/useApi';

/** All uploaded resumes plus the full analysis history. */
export default function Resumes() {
  const resumes = useApi('/resumes');
  const analyses = useApi('/analyses');
  const navigate = useNavigate();
  const [busyId, setBusyId] = useState(null);

  const download = async (r) => {
    try {
      const res = await api.get(`/resumes/${r.id}/download`, { responseType: 'blob' });
      const url = URL.createObjectURL(res.data);
      const a = document.createElement('a');
      a.href = url;
      a.download = r.filename;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      alert(errorMessage(err));
    }
  };

  const reanalyze = async (r) => {
    setBusyId(r.id);
    try {
      const res = await api.post(`/resumes/${r.id}/reanalyze`);
      navigate(`/analysis/${res.data.analysis.id}`);
    } catch (err) {
      alert(errorMessage(err));
      setBusyId(null);
    }
  };

  const remove = async (r) => {
    if (!window.confirm(`Delete "${r.filename}" and all of its analyses and JD matches? This cannot be undone.`)) return;
    try {
      await api.delete(`/resumes/${r.id}`);
      resumes.reload();
      analyses.reload();
    } catch (err) {
      alert(errorMessage(err));
    }
  };

  if (resumes.loading) return <Loader />;
  if (resumes.error) return <ErrorAlert message={resumes.error} onRetry={resumes.reload} />;

  return (
    <>
      <PageHeader title="My Resumes" subtitle="Uploaded resumes and analysis history.">
        <Link to="/upload" className="btn btn-primary"><i className="bi bi-cloud-arrow-up me-1" /> Upload</Link>
      </PageHeader>
      {!resumes.data.resumes.length ? (
        <Card><EmptyState icon="folder2-open" title="No resumes yet" actionTo="/upload" actionLabel="Upload resume" /></Card>
      ) : (
        <Card title="Uploaded Resumes" icon="folder2-open" bodyClass="p-0" className="mb-3">
          <div className="table-responsive">
            <table className="table table-x table-hover">
              <thead><tr><th>File</th><th>Uploaded</th><th>Words</th><th>Latest score</th><th>Top role</th><th className="text-end">Actions</th></tr></thead>
              <tbody>
                {resumes.data.resumes.map((r) => (
                  <tr key={r.id}>
                    <td className="fw-medium"><i className={`bi bi-file-earmark-${r.file_type === 'pdf' ? 'pdf text-danger' : 'word text-primary'} me-2`} />{r.filename}<div className="small-muted">{(r.file_size / 1024).toFixed(1)} KB</div></td>
                    <td className="small">{fmtDateTime(r.uploaded_at)}</td>
                    <td className="small">{r.word_count}</td>
                    <td className="fw-bold" style={{ color: r.score != null ? scoreColor(r.score) : undefined }}>{r.score ?? '-'}</td>
                    <td className="small">{r.top_role || '-'}</td>
                    <td className="text-end text-nowrap">
                      {r.analysis_id && <Link className="btn btn-sm btn-light me-1" to={`/analysis/${r.analysis_id}`} title="View analysis"><i className="bi bi-eye" /></Link>}
                      <button className="btn btn-sm btn-light me-1" onClick={() => reanalyze(r)} title="Re-analyse" disabled={busyId === r.id}>{busyId === r.id ? <span className="spinner-border spinner-border-sm" /> : <i className="bi bi-arrow-repeat" />}</button>
                      <button className="btn btn-sm btn-light me-1" onClick={() => download(r)} title="Download"><i className="bi bi-download" /></button>
                      <button className="btn btn-sm btn-light text-danger" onClick={() => remove(r)} title="Delete"><i className="bi bi-trash" /></button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
      {analyses.data?.analyses?.length > 0 && (
        <Card title="Analysis History" icon="clock-history" bodyClass="p-0">
          <div className="table-responsive">
            <table className="table table-x table-hover">
              <thead><tr><th>Date</th><th>Resume</th><th>Score</th><th>Skills</th><th>Top role</th><th /></tr></thead>
              <tbody>
                {analyses.data.analyses.map((a) => (
                  <tr key={a.id} className="cursor-pointer" onClick={() => navigate(`/analysis/${a.id}`)}>
                    <td className="small">{fmtDateTime(a.created_at)}</td>
                    <td className="small">{a.resume_filename}</td>
                    <td><span className="fw-bold" style={{ color: scoreColor(a.score) }}>{a.score}</span> <span className="small-muted">{a.grade}</span></td>
                    <td className="small">{a.skills_count}</td>
                    <td className="small">{a.top_role} {a.top_match != null && <span className="text-muted">({a.top_match}%)</span>}</td>
                    <td className="text-end"><i className="bi bi-chevron-right text-muted" /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </>
  );
}
