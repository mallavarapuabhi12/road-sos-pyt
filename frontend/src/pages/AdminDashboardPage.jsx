import { useCallback, useEffect, useState } from 'react';
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  CreditCard,
  LogOut,
  Shield,
  Users,
  Wrench,
  XCircle,
} from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { AppShell } from '../components/AppShell';
import { useAuth } from '../context/AuthContext';
import { useI18n } from '../context/I18nContext';
import { useToast } from '../context/ToastContext';
import { apiRequest } from '../lib/api';

const TABS = [
  { id: 'overview', label: 'Overview' },
  { id: 'mechanics', label: 'Mechanics' },
  { id: 'requests', label: 'Requests' },
  { id: 'sos', label: 'SOS Alerts' },
  { id: 'users', label: 'Users' },
  { id: 'payments', label: 'Payments' },
  { id: 'notifications', label: 'Notifications' },
  { id: 'feedback', label: 'Feedback' },
  { id: 'audit', label: 'Audit Logs' },
];

export default function AdminDashboardPage() {
  const { user, logout } = useAuth();
  const { t } = useI18n();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [tab, setTab] = useState('overview');
  const [overview, setOverview] = useState(null);
  const [mechanics, setMechanics] = useState([]);
  const [requests, setRequests] = useState([]);
  const [sosList, setSosList] = useState([]);
  const [users, setUsers] = useState([]);
  const [payments, setPayments] = useState([]);
  const [notifications, setNotifications] = useState([]);
  const [feedback, setFeedback] = useState([]);
  const [auditLogs, setAuditLogs] = useState([]);
  const [newAdmin, setNewAdmin] = useState({
    full_name: '', email: '', phone: '', password: '', admin_role: 'operations_admin',
  });

  const loadTab = useCallback(async () => {
    try {
      if (tab === 'overview') setOverview(await apiRequest('/api/v1/admin/overview'));
      else if (tab === 'mechanics') setMechanics(await apiRequest('/api/v1/admin/mechanics'));
      else if (tab === 'requests') setRequests(await apiRequest('/api/v1/admin/requests'));
      else if (tab === 'sos') setSosList(await apiRequest('/api/v1/admin/sos'));
      else if (tab === 'users') setUsers(await apiRequest('/api/v1/admin/users'));
      else if (tab === 'payments') setPayments(await apiRequest('/api/v1/admin/payments'));
      else if (tab === 'notifications') setNotifications(await apiRequest('/api/v1/admin/notifications'));
      else if (tab === 'feedback') setFeedback(await apiRequest('/api/v1/admin/feedback'));
      else if (tab === 'audit') setAuditLogs(await apiRequest('/api/v1/admin/audit-logs'));
    } catch (err) {
      showToast(err.message, 'error');
    }
  }, [tab, showToast]);

  useEffect(() => {
    if (user?.role === 'admin') loadTab();
  }, [user, loadTab]);

  if (!user || user.role !== 'admin') {
    return (
      <AppShell>
        <div className="max-w-md mx-auto bg-white rounded-4xl p-8 text-center shadow-soft mt-8">
          <Shield className="w-10 h-10 text-amberbrand-500 mx-auto mb-3" />
          <p className="font-bold text-charcoal-900">Administrator access required.</p>
        </div>
      </AppShell>
    );
  }

  const verifyMechanic = async (id, status) => {
    try {
      await apiRequest(`/api/v1/admin/mechanics/${id}/verify`, {
        method: 'PUT',
        body: JSON.stringify({ status, notes: `Marked ${status} via Admin Console` }),
      });
      showToast(`Mechanic ${status}.`, 'success');
      loadTab();
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  const resolveSos = async (id, status) => {
    try {
      await apiRequest(`/api/v1/admin/sos/${id}`, {
        method: 'PUT',
        body: JSON.stringify({ status, resolution_notes: `Updated to ${status}` }),
      });
      showToast(`SOS updated to ${status}.`, 'success');
      loadTab();
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  const createAdmin = async (e) => {
    e.preventDefault();
    try {
      await apiRequest('/api/v1/admin/admins', {
        method: 'POST',
        body: JSON.stringify(newAdmin),
      });
      setNewAdmin({ full_name: '', email: '', phone: '', password: '', admin_role: 'operations_admin' });
      showToast('Administrator created.', 'success');
      loadTab();
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  return (
    <AppShell>
      <div className="max-w-7xl mx-auto space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h1 className="text-2xl sm:text-3xl font-extrabold text-charcoal-900">{t('adminPortal')}</h1>
            <p className="text-xs text-charcoal-600 mt-0.5">
              Signed in as <strong>{user.admin_role || 'admin'}</strong> ({user.email})
            </p>
          </div>
          <button
            onClick={async () => {
              await logout();
              showToast('Signed out successfully.', 'info');
              navigate('/');
            }}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-full bg-white hover:bg-sos-50 shadow-card text-xs font-extrabold text-sos-600 transition"
          >
            <LogOut className="w-4 h-4" />
            {t('logout')}
          </button>
        </div>

        {/* Horizontal Tab Pills */}
        <div className="flex gap-2 overflow-x-auto no-scrollbar pb-1">
          {TABS.map((item) => (
            <button
              key={item.id}
              onClick={() => setTab(item.id)}
              className={`px-4 py-2 rounded-full text-xs font-extrabold whitespace-nowrap transition ${
                tab === item.id ? 'bg-charcoal-900 text-white' : 'bg-white text-charcoal-600 shadow-sm'
              }`}
            >
              {item.label}
            </button>
          ))}
        </div>

        {tab === 'overview' && overview && (
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            {[
              { label: 'Drivers', value: overview.users_total, icon: Users, accent: 'bg-white' },
              { label: 'Pending Mechanics', value: overview.mechanics_pending, icon: Wrench, accent: 'bg-amberbrand-50' },
              { label: 'Active Requests', value: overview.requests_active, icon: Activity, accent: 'bg-white' },
              { label: 'Active SOS', value: overview.sos_active, icon: AlertTriangle, accent: 'bg-sos-50' },
              { label: 'Approved Mechanics', value: overview.mechanics_approved, icon: CheckCircle2, accent: 'bg-white' },
              { label: 'Completed Jobs', value: overview.requests_completed, icon: CheckCircle2, accent: 'bg-white' },
              { label: 'Open Feedback', value: overview.feedback_open, icon: Users, accent: 'bg-white' },
              { label: 'Confirmed Revenue', value: `₹${overview.confirmed_revenue.toFixed(0)}`, icon: CreditCard, accent: 'bg-amberbrand-400' },
            ].map(({ label, value, icon: Icon, accent }) => (
              <div key={label} className={`${accent} rounded-3xl p-5 shadow-card border border-gray-100`}>
                <Icon className="w-5 h-5 text-charcoal-900/75 mb-2" />
                <div className="text-2xl font-extrabold text-charcoal-900">{value}</div>
                <div className="text-xs font-semibold text-charcoal-600 mt-0.5">{label}</div>
              </div>
            ))}
          </div>
        )}

        {tab === 'mechanics' && (
          <div className="space-y-3">
            {mechanics.map((m) => (
              <div key={m.id} className="bg-white rounded-3xl p-4 shadow-card border border-gray-100 flex flex-wrap items-center justify-between gap-3">
                <div>
                  <div className="font-extrabold text-sm text-charcoal-900">{m.workshop_name}</div>
                  <div className="text-xs text-charcoal-600">
                    {m.name} • {m.email} • {m.phone} • Status: <strong className="uppercase">{m.verification_status}</strong>
                  </div>
                </div>
                <div className="flex gap-2">
                  <button
                    onClick={() => verifyMechanic(m.id, 'approved')}
                    className="inline-flex items-center gap-1 px-3.5 py-2 rounded-full bg-emerald-600 text-white text-xs font-bold"
                  >
                    <CheckCircle2 className="w-3.5 h-3.5" /> Approve
                  </button>
                  <button
                    onClick={() => verifyMechanic(m.id, 'rejected')}
                    className="inline-flex items-center gap-1 px-3.5 py-2 rounded-full bg-sos-600 text-white text-xs font-bold"
                  >
                    <XCircle className="w-3.5 h-3.5" /> Reject
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}

        {tab === 'requests' && (
          <div className="space-y-2.5">
            {requests.map((r) => (
              <div key={r.id} className="bg-white rounded-3xl p-4 shadow-card border border-gray-100 flex flex-wrap justify-between gap-2 text-xs">
                <div>
                  <span className="font-extrabold text-charcoal-900">{r.request_code}</span> • {t(`svc_${r.service_type}`)}
                  <div className="text-charcoal-600 mt-0.5">{r.location_address || `${r.latitude}, ${r.longitude}`}</div>
                </div>
                <span className="px-3 py-1 rounded-full bg-canvas font-bold h-fit">{t(`status_${r.status}`)}</span>
              </div>
            ))}
          </div>
        )}

        {tab === 'sos' && (
          <div className="space-y-3">
            {sosList.map((s) => (
              <div key={s.id} className="bg-white rounded-3xl p-4 shadow-card border border-red-100 flex flex-wrap items-center justify-between gap-3 text-xs">
                <div>
                  <div className="font-extrabold text-sos-600 text-sm">{s.sos_code} ({s.status})</div>
                  <div className="text-charcoal-900 font-medium mt-0.5">{s.user_name} ({s.user_phone}) — {s.message}</div>
                  <div className="text-charcoal-600">Location ({s.location_source}): {s.latitude}, {s.longitude}</div>
                </div>
                <div className="flex gap-2">
                  <button onClick={() => resolveSos(s.id, 'acknowledged')} className="px-3 py-1.5 rounded-full bg-amberbrand-400 font-bold">
                    Acknowledge
                  </button>
                  <button onClick={() => resolveSos(s.id, 'resolved')} className="px-3 py-1.5 rounded-full bg-emerald-600 text-white font-bold">
                    Resolve
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}

        {tab === 'users' && (
          <div className="space-y-4">
            {user.admin_role === 'super_admin' && (
              <form onSubmit={createAdmin} className="bg-white rounded-3xl p-5 shadow-card border border-amberbrand-200 space-y-3">
                <h2 className="text-sm font-extrabold">Create Administrator (Super Admin only)</h2>
                <div className="grid grid-cols-1 sm:grid-cols-5 gap-2">
                  <input required value={newAdmin.full_name} onChange={(e) => setNewAdmin({ ...newAdmin, full_name: e.target.value })} placeholder="Name" className="bg-canvas rounded-2xl px-3 py-2 text-xs" />
                  <input required type="email" value={newAdmin.email} onChange={(e) => setNewAdmin({ ...newAdmin, email: e.target.value })} placeholder="Email" className="bg-canvas rounded-2xl px-3 py-2 text-xs" />
                  <input required value={newAdmin.phone} onChange={(e) => setNewAdmin({ ...newAdmin, phone: e.target.value })} placeholder="Phone" className="bg-canvas rounded-2xl px-3 py-2 text-xs" />
                  <input required type="password" minLength={10} value={newAdmin.password} onChange={(e) => setNewAdmin({ ...newAdmin, password: e.target.value })} placeholder="Password (10+)" className="bg-canvas rounded-2xl px-3 py-2 text-xs" />
                  <select value={newAdmin.admin_role} onChange={(e) => setNewAdmin({ ...newAdmin, admin_role: e.target.value })} className="bg-canvas rounded-2xl px-3 py-2 text-xs font-semibold">
                    <option value="operations_admin">Operations Admin</option>
                    <option value="mechanic_verification_admin">Verification Admin</option>
                    <option value="support_admin">Support Admin</option>
                    <option value="super_admin">Super Admin</option>
                  </select>
                </div>
                <button type="submit" className="px-5 py-2 rounded-full bg-charcoal-900 text-white text-xs font-extrabold">
                  Create Admin
                </button>
              </form>
            )}
            <div className="bg-white rounded-3xl p-4 shadow-card overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead>
                  <tr className="text-charcoal-600 border-b">
                    <th className="py-2 pr-4">Name</th>
                    <th className="py-2 pr-4">Email</th>
                    <th className="py-2 pr-4">Role</th>
                    <th className="py-2">Active</th>
                  </tr>
                </thead>
                <tbody>
                  {users.map((u) => (
                    <tr key={u.id} className="border-b last:border-0">
                      <td className="py-2.5 pr-4 font-bold">{u.full_name}</td>
                      <td className="py-2.5 pr-4">{u.email}</td>
                      <td className="py-2.5 pr-4 uppercase">{u.admin_role || u.role}</td>
                      <td className="py-2.5">{u.is_active ? 'Yes' : 'No'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {tab === 'payments' && (
          <div className="space-y-2.5">
            {payments.map((p) => (
              <div key={p.id} className="bg-white rounded-3xl p-4 shadow-card flex justify-between text-xs">
                <span><strong>{p.receipt_number}</strong> • {p.request_code} • {p.payment_method}</span>
                <span className="font-extrabold">₹{p.amount.toFixed(2)} ({p.status})</span>
              </div>
            ))}
          </div>
        )}

        {tab === 'notifications' && (
          <div className="space-y-2.5">
            {notifications.map((n) => (
              <div key={n.id} className="bg-white rounded-3xl p-4 shadow-card text-xs">
                <div className="font-bold">{n.subject || n.channel} — {n.recipient}</div>
                <div className="text-charcoal-600 mt-0.5">[{n.channel}] {n.delivery_status} {n.error_detail ? `• ${n.error_detail}` : ''}</div>
              </div>
            ))}
          </div>
        )}

        {tab === 'feedback' && (
          <div className="space-y-2.5">
            {feedback.map((f) => (
              <div key={f.id} className="bg-white rounded-3xl p-4 shadow-card text-xs space-y-1">
                <div className="font-extrabold">{f.subject} ({f.category}) — {f.status}</div>
                <div className="text-charcoal-600">{f.message}</div>
              </div>
            ))}
          </div>
        )}

        {tab === 'audit' && (
          <div className="space-y-2.5">
            {auditLogs.map((a) => (
              <div key={a.id} className="bg-white rounded-3xl p-4 shadow-card text-xs">
                <span className="font-extrabold">{a.action}</span> on {a.entity_type} ({a.entity_id}) •{' '}
                <span className="text-charcoal-600">{new Date(a.created_at).toLocaleString()}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
