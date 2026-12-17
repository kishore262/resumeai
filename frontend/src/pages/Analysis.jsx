import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import api, { errorMessage } from '../api/client';
import { GapPanel } from '../components/analysis/GapPanel';
import OverviewPanel from '../components/analysis/OverviewPanel';
import RoadmapPanel from '../components/analysis/RoadmapPanel';
import RolesPanel from '../components/analysis/RolesPanel';
import { ScoreTab } from '../components/analysis/ScorePanels';
import SkillsPanel from '../components/analysis/SkillsPanel';
import { CadrePanel, FacultyOverview, PublicationsPanel } from '../components/analysis/FacultyPanels';
import { EmptyState, ErrorAlert, Loader, PageHeader, fmtDateTime } from '../components/ui';
import useApi from '../hooks/useApi';

// Faculty (teaching) resumes are evaluated on the academic track and get their own tabs.
const FACULTY_TABS = [
  ['overview', 'Faculty Profile', 'person-badge'],
  ['publications', 'Publications', 'journal-text'],
  ['eligibility', 'Cadre Eligibility', 'award'],
  ['roadmap', 'Career Roadmap', 'signpost-split'],
  ['skills', 'Skills', 'cpu'],
  ['score', 'Resume Score', 'clipboard-check'],
];

const TABS = [
  ['overview', 'Resume Details', 'person-lines-fill'],
  ['skills', 'Skills Analysis', 'cpu'],
  ['roles', 'Job Roles', 'briefcase'],
  ['gap', 'Skill Gap', 'bar-chart-steps'],
  ['roadmap', 'Learning Roadmap', 'signpost-split'],
  ['score', 'Resume Score', 'award'],
];

export default function Analysis() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const tab = params.get('tab') || 'overview';
  const { data, loading, error, reload } = useApi(id ? `/analyses/${id}` : '/analyses/latest');
  const { data: rolesData } = useApi('/roles');
  const analysis = data?.analysis;

  // The selected target role for gap + roadmap; defaults to the one computed at analysis time.
  const [roleSlug, setRoleSlug] = useState('');
  const [gapState, setGapState] = useState({ gap: null, plan: null, loading: false, error: '' });
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (analysis) {
      setRoleSlug(analysis.target_role || '');
      setGapState({ gap: analysis.skill_gap, plan: analysis.learning_plan, loading: false, error: '' });
    }
  }, [analysis]);

  const selectRole = async (slug) => {
    setRoleSlug(slug);
    if (!slug || !analysis) return;
    setGapState((s) => ({ ...s, loading: true, error: '' }));
    try {
      const res = await api.get(`/analyses/${analysis.id}/gap`, { params: { role: slug } });
      setGapState({ gap: res.data.skill_gap, plan: res.data.learning_plan, loading: false, error: '' });
    } catch (err) {
      setGapState((s) => ({ ...s, loading: false, error: errorMessage(err) }));
    }
  };

  const showGapFor = (slug) => {
    selectRole(slug);
    setParams({ tab: 'gap' });
  };

  const reanalyze = async () => {
    setBusy(true);
    try {
      const res = await api.post(`/resumes/${analysis.resume_id}/reanalyze`);
      navigate(`/analysis/${res.data.analysis.id}?tab=${tab}`);
    } catch (err) {
      alert(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  if (loading) return <Loader text="Loading analysis..." />;
  if (error) return <ErrorAlert message={error} onRetry={reload} />;
  if (!analysis)
    return <EmptyState icon="cpu" title="No analysis yet" text="Upload your resume and the AI engine will extract your skills, recommend roles and build a learning roadmap." actionTo="/upload" actionLabel="Upload resume" />;

  const roleSelector = (
    <div className="d-flex align-items-center gap-2 mb-3 flex-wrap">
      <label className="fw-medium small" htmlFor="role-select">Target role:</label>
      <select id="role-select" className="form-select form-select-sm" style={{ maxWidth: 280 }} value={roleSlug} onChange={(e) => selectRole(e.target.value)}>
        {(rolesData?.roles || []).map((r) => (
          <option key={r.slug} value={r.slug}>{r.title}</option>
        ))}
      </select>
      {gapState.loading && <span className="spinner-border spinner-border-sm text-primary" />}
      <span className="small-muted">Default comes from your profile's target role, or your best match.</span>
    </div>
  );

  const faculty = analysis.profile_type === 'academic';

  return (
    <>
      <PageHeader
        title={faculty ? 'Faculty Resume Analysis' : 'AI Resume Analysis'}
        subtitle={`${analysis.resume_filename} · ${faculty ? `Faculty profile${analysis.academic.branch ? ` · ${analysis.academic.branch.name}` : ''} · ` : ''}analysed ${fmtDateTime(analysis.created_at)}`}
      >
        <button className="btn btn-outline-primary" onClick={reanalyze} disabled={busy}>
          {busy ? <span className="spinner-border spinner-border-sm me-1" /> : <i className="bi bi-arrow-repeat me-1" />} Re-analyse
        </button>
        <Link to="/upload" className="btn btn-primary"><i className="bi bi-cloud-arrow-up me-1" /> New resume</Link>
      </PageHeader>

      <div className="card-x mb-3">
        <div className="nav-tabs-x px-2" role="tablist">
          {(faculty ? FACULTY_TABS : TABS).map(([key, label, icon]) => (
            <button key={key} role="tab" aria-selected={tab === key} className={tab === key ? 'active' : ''} onClick={() => setParams({ tab: key })}>
              <i className={`bi bi-${icon} me-1`} /> {label}
            </button>
          ))}
        </div>
      </div>

      {faculty && tab === 'overview' && <FacultyOverview analysis={analysis} />}
      {faculty && tab === 'publications' && <PublicationsPanel academic={analysis.academic} />}
      {faculty && tab === 'eligibility' && <CadrePanel academic={analysis.academic} />}
      {faculty && tab === 'roadmap' && <RoadmapPanel plan={analysis.learning_plan} />}
      {!faculty && tab === 'overview' && <OverviewPanel analysis={analysis} />}
      {tab === 'skills' && <SkillsPanel skills={analysis.skills} />}
      {!faculty && tab === 'roles' && <RolesPanel analysis={analysis} onShowGap={showGapFor} />}
      {!faculty && tab === 'gap' && (
        <>
          {roleSelector}
          <ErrorAlert message={gapState.error} />
          {gapState.gap && <GapPanel gap={gapState.gap} />}
        </>
      )}
      {!faculty && tab === 'roadmap' && (
        <>
          {roleSelector}
          <ErrorAlert message={gapState.error} />
          <RoadmapPanel plan={gapState.plan} />
        </>
      )}
      {tab === 'score' && <ScoreTab score={analysis.score} />}

      <p className="small-muted mt-4 mb-0">
        <i className="bi bi-info-circle me-1" />
        Engine: {analysis.engine.similarity === 'sentence-transformers' ? 'Sentence Transformers (all-MiniLM-L6-v2)' : 'TF-IDF (scikit-learn) fallback'} for semantic similarity; {analysis.engine.ner === 'spacy' ? 'spaCy NER' : 'rule-based'} for entity extraction.
      </p>
    </>
  );
}
