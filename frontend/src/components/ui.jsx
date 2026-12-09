// Small reusable presentational components used across pages.
import { Link } from 'react-router-dom';

export function Card({ title, icon, actions, children, className = '', bodyClass = '' }) {
  return (
    <div className={`card-x ${className}`}>
      {(title || actions) && (
        <div className="card-x-header">
          <h6>
            {icon && <i className={`bi bi-${icon} me-2 text-primary`} />}
            {title}
          </h6>
          {actions}
        </div>
      )}
      <div className={`card-x-body ${bodyClass}`}>{children}</div>
    </div>
  );
}

export function StatCard({ icon, label, value, tone = 'indigo', hint }) {
  return (
    <div className="card-x stat-card">
      <div className={`stat-icon tone-${tone}`}>
        <i className={`bi bi-${icon}`} />
      </div>
      <div className="min-w-0">
        <div className="stat-value">{value ?? '-'}</div>
        <div className="stat-label">{label}</div>
        {hint && <div className="small-muted">{hint}</div>}
      </div>
    </div>
  );
}

export function SkillBadge({ name, variant = 'neutral', level, icon }) {
  const ic = icon ?? (variant === 'have' ? 'check-circle-fill' : variant === 'missing' ? 'x-circle' : null);
  return (
    <span className={`skill-badge ${variant}`}>
      {ic && <i className={`bi bi-${ic}`} />}
      {name}
      {level && <span className="lvl">· {level}</span>}
    </span>
  );
}

export function scoreColor(v) {
  if (v >= 75) return '#10b981';
  if (v >= 50) return '#4f46e5';
  if (v >= 35) return '#f59e0b';
  return '#ef4444';
}

export function ProgressBar({ value, color, label, right, height = 8 }) {
  const v = Math.max(0, Math.min(100, Number(value) || 0));
  return (
    <div className="mb-2">
      {(label || right) && (
        <div className="d-flex justify-content-between small mb-1">
          <span className="fw-medium">{label}</span>
          <span className="text-muted">{right ?? `${v}%`}</span>
        </div>
      )}
      <div className="progress" style={{ height }} role="progressbar" aria-valuenow={v} aria-valuemin="0" aria-valuemax="100" aria-label={label}>
        <div className="progress-bar" style={{ width: `${v}%`, background: color || scoreColor(v) }} />
      </div>
    </div>
  );
}

export function Loader({ text = 'Loading...' }) {
  return (
    <div className="d-flex flex-column align-items-center justify-content-center py-5 text-muted">
      <div className="spinner-border text-primary mb-2" role="status" />
      <div>{text}</div>
    </div>
  );
}

export function ErrorAlert({ message, onRetry }) {
  if (!message) return null;
  return (
    <div className="alert alert-danger d-flex align-items-center justify-content-between" role="alert">
      <span>
        <i className="bi bi-exclamation-triangle me-2" />
        {message}
      </span>
      {onRetry && (
        <button className="btn btn-sm btn-outline-danger" onClick={onRetry}>
          Retry
        </button>
      )}
    </div>
  );
}

export function EmptyState({ icon = 'inbox', title, text, actionTo, actionLabel }) {
  return (
    <div className="text-center py-5 px-3">
      <div className="stat-icon tone-indigo mx-auto mb-3" style={{ width: 64, height: 64, fontSize: '1.8rem' }}>
        <i className={`bi bi-${icon}`} />
      </div>
      <h5 className="fw-semibold">{title}</h5>
      {text && <p className="text-muted mx-auto" style={{ maxWidth: 440 }}>{text}</p>}
      {actionTo && (
        <Link to={actionTo} className="btn btn-primary">
          {actionLabel}
        </Link>
      )}
    </div>
  );
}

export function PageHeader({ title, subtitle, children }) {
  return (
    <div className="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-4">
      <div>
        <h1 className="page-title">{title}</h1>
        {subtitle && <p className="page-subtitle">{subtitle}</p>}
      </div>
      <div className="d-flex gap-2 flex-wrap">{children}</div>
    </div>
  );
}

export function ImportanceTag({ value }) {
  const label = { core: 'Core', important: 'Important', nice: 'Nice to have', capstone: 'Capstone' }[value] || value;
  return <span className={`badge rounded-pill imp-${value} fw-medium`}>{label}</span>;
}

export const fmtDate = (iso) => (iso ? new Date(iso).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' }) : '-');
export const fmtDateTime = (iso) => (iso ? new Date(iso).toLocaleString(undefined, { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }) : '-');
