import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import AuthContext from './context/AuthContextValue';
import { useContext } from 'react';
import NavigationBar from './components/Navbar';
import Home from './pages/Home';
import Login from './pages/Login';
import Register from './pages/Register';
import StudentDashboard from './pages/student/StudentDashboard';
import AvailableJobs from './pages/student/AvailableJobs';
import MyApplications from './pages/student/MyApplications';
import RecruiterDashboard from './pages/recruiter/RecruiterDashboard';
import PostJob from './pages/recruiter/PostJob';
import JobApplications from './pages/recruiter/JobApplications';
import AdminDashboard from './pages/admin/AdminDashboard';
import 'bootstrap/dist/css/bootstrap.min.css';
import './index.css';
import './App.css';

const roleHome = {
  student: '/student/dashboard',
  recruiter: '/recruiter/dashboard',
  admin: '/admin/dashboard',
};

function ProtectedRoute({ role, children }) {
  const { user, loading } = useContext(AuthContext);

  if (loading) {
    return <div className="loading-state">Loading your workspace…</div>;
  }
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  if (user.role !== role && !(role === 'admin' && user.is_staff)) {
    return <Navigate to={roleHome[user.role] || '/'} replace />;
  }
  return children;
}

function App() {
  return (
    <AuthProvider>
      <Router>
        <div className="app-shell">
          <NavigationBar />
          <main className="app-main">
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Register />} />
            <Route path="/student/dashboard" element={<ProtectedRoute role="student"><StudentDashboard /></ProtectedRoute>} />
            <Route path="/student/jobs" element={<ProtectedRoute role="student"><AvailableJobs /></ProtectedRoute>} />
            <Route path="/student/applications" element={<ProtectedRoute role="student"><MyApplications /></ProtectedRoute>} />
            <Route path="/recruiter/dashboard" element={<ProtectedRoute role="recruiter"><RecruiterDashboard /></ProtectedRoute>} />
            <Route path="/recruiter/post-job" element={<ProtectedRoute role="recruiter"><PostJob /></ProtectedRoute>} />
            <Route path="/recruiter/jobs/:id/applications" element={<ProtectedRoute role="recruiter"><JobApplications /></ProtectedRoute>} />
            <Route path="/admin/dashboard" element={<ProtectedRoute role="admin"><AdminDashboard /></ProtectedRoute>} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
          </main>
          <footer className="app-footer">CampusBridge · A more connected campus-to-career journey</footer>
        </div>
      </Router>
    </AuthProvider>
  );
}

export default App;
