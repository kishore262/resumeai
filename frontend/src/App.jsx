import { Navigate, Route, Routes } from 'react-router-dom';
import Layout from './components/Layout';
import { Loader } from './components/ui';
import { useAuth } from './context/AuthContext';
import AdminActivity from './pages/admin/AdminActivity';
import AdminDashboard from './pages/admin/AdminDashboard';
import AdminRoles from './pages/admin/AdminRoles';
import AdminStudents from './pages/admin/AdminStudents';
import Analysis from './pages/Analysis';
import Dashboard from './pages/Dashboard';
import JobMatch from './pages/JobMatch';
import FresherJobs from './pages/FresherJobs';
import Login from './pages/Login';
import NotFound from './pages/NotFound';
import Profile from './pages/Profile';
import Register from './pages/Register';
import Resumes from './pages/Resumes';
import UploadResume from './pages/UploadResume';

/** Route guard: requires login, and optionally a specific role. */
function Protected({ role, children }) {
  const { user, loading } = useAuth();
  if (loading) return <Loader text="Restoring your session..." />;
  if (!user) return <Navigate to="/login" replace />;
  if (role && user.role !== role) return <Navigate to={user.role === 'admin' ? '/admin' : '/dashboard'} replace />;
  return children;
}

function Home() {
  const { user, loading } = useAuth();
  if (loading) return <Loader />;
  if (!user) return <Navigate to="/login" replace />;
  return <Navigate to={user.role === 'admin' ? '/admin' : '/dashboard'} replace />;
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Home />} />
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route
        element={
          <Protected>
            <Layout />
          </Protected>
        }
      >
        <Route path="/profile" element={<Profile />} />
        <Route path="/dashboard" element={<Protected role="student"><Dashboard /></Protected>} />
        <Route path="/upload" element={<Protected role="student"><UploadResume /></Protected>} />
        <Route path="/analysis" element={<Protected role="student"><Analysis /></Protected>} />
        <Route path="/analysis/:id" element={<Protected role="student"><Analysis /></Protected>} />
        <Route path="/job-match" element={<Protected role="student"><JobMatch /></Protected>} />
        <Route path="/resumes" element={<Protected role="student"><Resumes /></Protected>} />
        <Route path="/jobs" element={<Protected role="student"><FresherJobs /></Protected>} />
        <Route path="/admin" element={<Protected role="admin"><AdminDashboard /></Protected>} />
        <Route path="/admin/students" element={<Protected role="admin"><AdminStudents /></Protected>} />
        <Route path="/admin/roles" element={<Protected role="admin"><AdminRoles /></Protected>} />
        <Route path="/admin/activity" element={<Protected role="admin"><AdminActivity /></Protected>} />
      </Route>
      <Route path="*" element={<NotFound />} />
    </Routes>
  );
}
