import { Navigate, Route, Routes } from 'react-router-dom';
import AdminDashboardPage from './pages/AdminDashboardPage';
import AuthPage from './pages/AuthPage';
import ContactsPage from './pages/ContactsPage';
import DiscoverPage from './pages/DiscoverPage';
import HomePage from './pages/HomePage';
import LiveTrackingPage from './pages/LiveTrackingPage';
import MechanicDashboardPage from './pages/MechanicDashboardPage';
import NotificationsPage from './pages/NotificationsPage';
import PaymentsPage from './pages/PaymentsPage';
import ProfilePage from './pages/ProfilePage';
import RequestServicePage from './pages/RequestServicePage';
import SosPage from './pages/SosPage';

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<HomePage />} />
      <Route path="/auth" element={<AuthPage />} />
      <Route path="/discover" element={<DiscoverPage />} />
      <Route path="/request" element={<RequestServicePage />} />
      <Route path="/track" element={<LiveTrackingPage />} />
      <Route path="/track/:requestId" element={<LiveTrackingPage />} />
      <Route path="/sos" element={<SosPage />} />
      <Route path="/profile" element={<ProfilePage />} />
      <Route path="/contacts" element={<ContactsPage />} />
      <Route path="/payments" element={<PaymentsPage />} />
      <Route path="/notifications" element={<NotificationsPage />} />
      <Route path="/mechanic" element={<MechanicDashboardPage />} />
      <Route path="/admin" element={<AdminDashboardPage />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
