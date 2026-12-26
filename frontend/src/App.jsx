import { Navigate, Route, Routes } from 'react-router-dom';
import { useAuth } from './context/AuthContext';
import AdminDashboardPage from './pages/AdminDashboardPage';
import AuthPage from './pages/AuthPage';
import ContactsPage from './pages/ContactsPage';
import DiscoverPage from './pages/DiscoverPage';
import HomePage from './pages/HomePage';
import LandingPage from './pages/LandingPage';
import LiveTrackingPage from './pages/LiveTrackingPage';
import MechanicDashboardPage from './pages/MechanicDashboardPage';
import NotificationsPage from './pages/NotificationsPage';
import PaymentsPage from './pages/PaymentsPage';
import ProfilePage from './pages/ProfilePage';
import RequestServicePage from './pages/RequestServicePage';
import SosPage from './pages/SosPage';

function RootRoute() {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen bg-canvas flex items-center justify-center text-sm font-bold text-charcoal-600">
        Loading ROAD SOS…
      </div>
    );
  }
  if (!user) return <LandingPage />;
  if (user.role === 'mechanic') return <Navigate to="/mechanic" replace />;
  if (user.role === 'admin') return <Navigate to="/admin" replace />;
  return <Navigate to="/dashboard" replace />;
}

function RequireAuth({ children }) {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen bg-canvas flex items-center justify-center text-sm font-bold text-charcoal-600">
        Loading…
      </div>
    );
  }
  if (!user) return <Navigate to="/auth?mode=login" replace />;
  return children;
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<RootRoute />} />
      <Route
        path="/dashboard"
        element={
          <RequireAuth>
            <HomePage />
          </RequireAuth>
        }
      />
      <Route path="/auth" element={<AuthPage />} />
      <Route path="/discover" element={<DiscoverPage />} />
      <Route path="/request" element={<RequestServicePage />} />
      <Route path="/track" element={<LiveTrackingPage />} />
      <Route path="/track/:requestId" element={<LiveTrackingPage />} />
      <Route path="/sos" element={<SosPage />} />
      <Route path="/profile" element={<ProfilePage />} />
      <Route path="/contacts" element={<RequireAuth><ContactsPage /></RequireAuth>} />
      <Route path="/payments" element={<RequireAuth><PaymentsPage /></RequireAuth>} />
      <Route path="/notifications" element={<RequireAuth><NotificationsPage /></RequireAuth>} />
      <Route path="/mechanic" element={<MechanicDashboardPage />} />
      <Route path="/admin" element={<AdminDashboardPage />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
