import { useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import api, { errorMessage } from '../api/client';
import { Card, PageHeader } from '../components/ui';

const MAX_MB = Number(import.meta.env.VITE_MAX_UPLOAD_MB) || 5;
const STEPS = ['Uploading file', 'Extracting text', 'Running NLP entity extraction', 'Detecting skills', 'Matching job roles', 'Building learning roadmap'];

/** Resume upload with drag-and-drop, client-side validation and analysis progress. */
export default function UploadResume() {
  const [file, setFile] = useState(null);
  const [drag, setDrag] = useState(false);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [step, setStep] = useState(0);
  const [uploadPct, setUploadPct] = useState(0);
  const inputRef = useRef();
  const navigate = useNavigate();

  const pick = (f) => {
    setError('');
    if (!f) return;
    const ext = f.name.split('.').pop().toLowerCase();
    if (!['pdf', 'docx'].includes(ext)) return setError('Only PDF and DOCX files are supported.');
    if (f.size > MAX_MB * 1024 * 1024) return setError(`File is too large. Maximum size is ${MAX_MB} MB.`);
    if (f.size === 0) return setError('The selected file is empty.');
    setFile(f);
  };

  const upload = async () => {
    if (!file) return setError('Please choose a resume file first.');
    setBusy(true);
    setError('');
    setStep(0);
    // Advance the status text while the server processes the resume.
    const timer = setInterval(() => setStep((s) => Math.min(s + 1, STEPS.length - 1)), 900);
    try {
      const form = new FormData();
      form.append('file', file);
      const res = await api.post('/resumes', form, { onUploadProgress: (e) => setUploadPct(Math.round((e.loaded / (e.total || 1)) * 100)) });
      navigate(`/analysis/${res.data.analysis.id}`);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      clearInterval(timer);
      setBusy(false);
    }
  };

  return (
    <>
      <PageHeader title="Upload Resume" subtitle="Upload a PDF or DOCX resume to run the AI analysis." />
      <div className="row g-3">
        <div className="col-lg-8">
          <Card>
            <div
              className={`dropzone ${drag ? 'drag' : ''}`}
              onClick={() => !busy && inputRef.current.click()}
              onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
              onDragLeave={() => setDrag(false)}
              onDrop={(e) => { e.preventDefault(); setDrag(false); if (!busy) pick(e.dataTransfer.files[0]); }}
              role="button"
              tabIndex={0}
              onKeyDown={(e) => e.key === 'Enter' && inputRef.current.click()}
            >
              <i className="bi bi-cloud-arrow-up" />
              <h5 className="mt-2 mb-1">Drag &amp; drop your resume here</h5>
              <p className="text-muted mb-2">or click to browse · PDF or DOCX · max {MAX_MB} MB</p>
              <input ref={inputRef} type="file" accept=".pdf,.docx" hidden onChange={(e) => pick(e.target.files[0])} data-testid="resume-input" />
            </div>

            {file && (
              <div className="d-flex align-items-center justify-content-between border rounded-3 p-3 mt-3">
                <div className="d-flex align-items-center gap-3">
                  <i className={`bi bi-file-earmark-${file.name.endsWith('.pdf') ? 'pdf text-danger' : 'word text-primary'} fs-2`} />
                  <div>
                    <div className="fw-semibold">{file.name}</div>
                    <div className="small-muted">{(file.size / 1024).toFixed(1)} KB</div>
                  </div>
                </div>
                {!busy && (
                  <button className="btn btn-sm btn-light" onClick={() => setFile(null)} aria-label="Remove file"><i className="bi bi-x-lg" /></button>
                )}
              </div>
            )}

            {error && <div className="alert alert-danger mt-3 mb-0"><i className="bi bi-exclamation-triangle me-2" />{error}</div>}

            {busy && (
              <div className="mt-3">
                <div className="d-flex justify-content-between small mb-1">
                  <span><span className="spinner-border spinner-border-sm text-primary me-2" />{STEPS[step]}...</span>
                  <span className="text-muted">upload {uploadPct}%</span>
                </div>
                <div className="progress"><div className="progress-bar progress-bar-striped progress-bar-animated" style={{ width: `${((step + 1) / STEPS.length) * 100}%` }} /></div>
              </div>
            )}

            <button className="btn btn-primary btn-lg mt-3 w-100" onClick={upload} disabled={busy || !file}>
              <i className="bi bi-cpu me-2" /> {busy ? 'Analysing...' : 'Analyse resume'}
            </button>
          </Card>
        </div>
        <div className="col-lg-4">
          <Card title="What happens next" icon="diagram-3" className="mb-3">
            <ol className="small ps-3 mb-0">
              <li className="mb-1">Text is extracted from your PDF/DOCX.</li>
              <li className="mb-1">spaCy NLP identifies your name, contact details, education, projects, internships and certifications.</li>
              <li className="mb-1">Skills are matched against a taxonomy of 120+ skills; soft skills are also inferred with Sentence Transformers.</li>
              <li className="mb-1">Your profile is compared with 12 job roles to compute match percentages and skill gaps.</li>
              <li>A personalised learning roadmap and resume score are generated.</li>
            </ol>
          </Card>
          <Card title="Tips for best results" icon="lightbulb">
            <ul className="small ps-3 mb-0">
              <li>Use a text-based PDF (not a scanned image).</li>
              <li>Use clear headings: Education, Skills, Projects, Experience.</li>
              <li>Set your target role in your Profile to focus the gap analysis.</li>
            </ul>
          </Card>
        </div>
      </div>
    </>
  );
}
