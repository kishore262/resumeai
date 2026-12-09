export default function AuthHero() {
  const features = [
    ['file-earmark-text', 'Resume parsing', 'Upload PDF or DOCX; NLP extracts education, projects, internships and skills.'],
    ['diagram-3', 'Role recommendations', 'Semantic matching against 12 career roles with match percentages and reasons.'],
    ['bar-chart-line', 'Skill gap analysis', 'See exactly which skills you have and which ones employers expect.'],
    ['signpost-split', 'Learning roadmap', 'A prioritised, week-by-week plan with curated courses and resources.'],
  ];
  return (
    <div className="auth-hero">
      <div className="d-flex align-items-center gap-2 mb-4">
        <span className="brand-logo" style={{ width: 40, height: 40, borderRadius: 10, background: 'linear-gradient(135deg,#6366f1,#06b6d4)', display: 'grid', placeItems: 'center' }}>
          <i className="bi bi-stars text-white" />
        </span>
        <span className="fw-bold fs-5 text-white">ResumeAI</span>
      </div>
      <h1>Smart Resume Analyzer &amp; Career Recommendation System</h1>
      <p className="mt-2 mb-3" style={{ maxWidth: 520 }}>
        AI-powered resume analysis for students and job seekers. Understand your strengths, close your skill gaps and target the right roles.
      </p>
      {features.map(([icon, title, text]) => (
        <div className="feature" key={title}>
          <i className={`bi bi-${icon}`} />
          <div>
            <div className="fw-semibold text-white">{title}</div>
            <div className="small">{text}</div>
          </div>
        </div>
      ))}
    </div>
  );
}
