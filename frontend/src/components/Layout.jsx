import { useState } from 'react';
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

const STUDENT_NAV = [
  { to: '/dashboard', icon: 'grid-1x2', label: 'Dashboard' },
  { to: '/upload', icon: 'cloud-arrow-up', label: 'Upload Resume' },
  { to: '/analysis', icon: 'cpu', label: 'AI Analysis' },
  { to: '/job-match', icon: 'bullseye', label: 'JD Matching' },
  { to: '/jobs', icon: 'mortarboard', label: 'Fresher Jobs' },
  { to: '/resumes', icon: 'folder2-open', label: 'My Resumes' },
  { to: '/profile', icon: 'person-circle', label: 'Profile' },
];
const ADMIN_NAV = [
  { to: '/admin', icon: 'speedometer2', label: 'Overview', end: true },
  { to: '/admin/students', icon: 'people', label: 'Students' },
  { to: '/admin/roles', icon: 'briefcase', label: 'Job Roles' },
  { to: '/admin/activity', icon: 'activity', label: 'Activity Log' },
  { to: '/profile', icon: 'person-circle', label: 'Profile' },
];

export default function Layout() {
  const { user, logout } = useAuth();
  const [open, setOpen] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();
  const nav = user?.role === 'admin' ? ADMIN_NAV : STUDENT_NAV;
  const initials = (user?.name || '?').split(' ').map((p) => p[0]).slice(0, 2).join('').toUpperCase();

  const doLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <div className="app-shell">
      <aside className={`sidebar ${open ? 'open' : ''}`} aria-label="Main navigation">
        <NavLink to={user?.role === 'admin' ? '/admin' : '/dashboard'} className="brand" onClick={() => setOpen(false)}>
          <span className="brand-logo">
            <i className="bi bi-stars" />
          </span>
          ResumeAI
        </NavLink>
        <div className="nav-section">{user?.role === 'admin' ? 'Administration' : 'Career Toolkit'}</div>
        <nav className="nav flex-column">
          {nav.map((n) => (
            <NavLink key={n.to} to={n.to} end={n.end} className="nav-link" onClick={() => setOpen(false)}>
              <i className={`bi bi-${n.icon}`} />
              {n.label}
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-footer">
          <button className="btn btn-sm btn-outline-light w-100" onClick={doLogout}>
            <i className="bi bi-box-arrow-right me-1" /> Log out
          </button>
        </div>
      </aside>
      <div className={`sidebar-backdrop ${open ? 'show' : ''}`} onClick={() => setOpen(false)} />

      <div className="main">
        <header className="topbar">
          <div className="d-flex align-items-center gap-2">
            <button className="btn btn-light d-lg-none" onClick={() => setOpen(true)} aria-label="Open menu">
              <i className="bi bi-list" />
            </button>
            <span className="text-muted d-none d-md-inline small">
              AI-Powered Smart Resume Analyzer &amp; Career Recommendation System
            </span>
          </div>
          <div className="d-flex align-items-center gap-2" key={location.pathname}>
            <div className="text-end d-none d-sm-block">
              <div className="fw-semibold small">{user?.name}</div>
              <div className="small-muted text-capitalize">{user?.role}</div>
            </div>
            {user?.picture ? (
              <img src={user.picture} alt="" className="avatar" referrerPolicy="no-referrer" />
            ) : (
              <div className="avatar">{initials}</div>
            )}
          </div>
        </header>
        <main className="content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
