import { useCallback, useEffect, useState } from 'react';
import {
  CheckCircle2,
  Crosshair,
  LogOut,
  Navigation,
  Phone,
  Power,
  ShieldAlert,
  Wrench,
  XCircle,
} from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { AppShell } from '../components/AppShell';
import { useAuth } from '../context/AuthContext';
import { useI18n } from '../context/I18nContext';
import { useToast } from '../context/ToastContext';
import { apiRequest, getWsUrl } from '../lib/api';
import { SERVICE_CATALOG } from '../lib/i18n';

const NEXT_STATUS_MAP = {
  accepted: { status: 'on_the_way', label: 'Start Heading to Customer' },
  on_the_way: { status: 'arrived', label: 'Mark Arrived' },
  arrived: { status: 'service_in_progress', label: 'Start Service' },
  service_in_progress: { status: 'completed', label: 'Complete Service' },
};

export default function MechanicDashboardPage() {
  const { user, logout } = useAuth();
  const { t } = useI18n();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [profile, setProfile] = useState(null);
  const [offers, setOffers] = useState([]);
  const [jobs, setJobs] = useState([]);
  const [payments, setPayments] = useState([]);
  const [newService, setNewService] = useState('battery_problem');
  const [newPrice, setNewPrice] = useState('399');

  const loadAll = useCallback(async () => {
    try {
      const [me, o, j, p] = await Promise.all([
        apiRequest('/api/v1/mechanics/me'),
        apiRequest('/api/v1/mechanics/me/offers'),
        apiRequest('/api/v1/mechanics/me/jobs'),
        apiRequest('/api/v1/payments'),
      ]);
      setProfile(me);
      setOffers(o || []);
      setJobs(j || []);
      setPayments(p || []);
    } catch (err) {
      showToast(err.message, 'error');
    }
  }, [showToast]);

  useEffect(() => {
    if (user?.role === 'mechanic') loadAll();
  }, [user, loadAll]);

  useEffect(() => {
    if (!profile?.id) return;
    const ws = new WebSocket(getWsUrl(`/ws/mechanics/${profile.id}`));
    ws.onmessage = () => loadAll();
    ws.onerror = () => {};
    return () => {
      try {
        ws.close();
      } catch {
        // ignore
      }
    };
  }, [profile?.id, loadAll]);

  const toggleOnline = async () => {
    if (!profile) return;
    const next = !profile.availability?.is_online;
    try {
      await apiRequest('/api/v1/mechanics/me/availability', {
        method: 'PUT',
        body: JSON.stringify({ is_online: next, is_available: true }),
      });
      showToast(next ? 'You are now online and eligible for requests.' : 'You are now offline.', 'success');
      loadAll();
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  const shareGps = (requestId = null) => {
    if (!navigator.geolocation) {
      showToast('Browser GPS unavailable.', 'error');
      return;
    }
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        const lat = Number(pos.coords.latitude.toFixed(6));
        const lng = Number(pos.coords.longitude.toFixed(6));
        try {
          await apiRequest('/api/v1/tracking/location', {
            method: 'POST',
            body: JSON.stringify({
              request_id: requestId,
              latitude: lat,
              longitude: lng,
              accuracy_meters: pos.coords.accuracy,
              source: 'browser_gps',
            }),
          });
          showToast('Live GPS location shared!', 'success');
          loadAll();
        } catch (err) {
          showToast(err.message, 'error');
        }
      },
      () => showToast('Allow location permission to share GPS.', 'error'),
      { enableHighAccuracy: true, timeout: 10000 },
    );
  };

  const respondOffer = async (offerId, accept) => {
    try {
      if (accept) {
        await apiRequest(`/api/v1/mechanics/me/offers/${offerId}/accept`, { method: 'POST' });
        showToast('Offer accepted!', 'success');
      } else {
        await apiRequest(`/api/v1/mechanics/me/offers/${offerId}/reject`, {
          method: 'POST',
          body: JSON.stringify({ reason: 'Unavailable right now' }),
        });
        showToast('Offer declined and passed to next mechanic.', 'info');
      }
      loadAll();
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  const advanceJob = async (job, nextStatus) => {
    try {
      await apiRequest(`/api/v1/requests/${job.id}/status`, {
        method: 'PUT',
        body: JSON.stringify({ status: nextStatus }),
      });
      showToast(`Job updated to ${t(`status_${nextStatus}`)}.`, 'success');
      loadAll();
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  const addService = async (e) => {
    e.preventDefault();
    try {
      await apiRequest('/api/v1/mechanics/me/services', {
        method: 'POST',
        body: JSON.stringify({ service_type: newService, base_price: Number(newPrice || 299) }),
      });
      showToast('Service updated.', 'success');
      loadAll();
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  const confirmCash = async (paymentId) => {
    try {
      await apiRequest(`/api/v1/payments/${paymentId}/confirm-cash`, { method: 'POST' });
      showToast('Cash payment confirmed!', 'success');
      loadAll();
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  if (!user || user.role !== 'mechanic') {
    return (
      <AppShell>
        <div className="max-w-md mx-auto bg-white rounded-4xl p-8 text-center shadow-soft mt-8">
          <Wrench className="w-10 h-10 text-amberbrand-500 mx-auto mb-3" />
          <p className="font-bold text-charcoal-900">Sign in with a mechanic account to open the Mechanic Hub.</p>
        </div>
      </AppShell>
    );
  }

  return (
    <AppShell>
      <div className="max-w-5xl mx-auto space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl sm:text-3xl font-extrabold text-charcoal-900">
              {profile?.workshop_name || t('mechanicPortal')}
            </h1>
            <p className="text-xs text-charcoal-600 mt-0.5">
              Verification: <strong className="uppercase">{profile?.verification_status}</strong> •{' '}
              Completed Jobs: <strong>{profile?.completed_jobs || 0}</strong>
            </p>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={() => shareGps(null)}
              className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-full bg-white shadow-card text-xs font-extrabold text-charcoal-900"
            >
              <Crosshair className="w-4 h-4 text-amberbrand-500" />
              Share GPS
            </button>
            <button
              onClick={toggleOnline}
              className={`inline-flex items-center gap-1.5 px-5 py-2.5 rounded-full text-xs font-extrabold shadow-card transition ${
                profile?.availability?.is_online
                  ? 'bg-emerald-500 text-white'
                  : 'bg-charcoal-900 text-white'
              }`}
            >
              <Power className="w-4 h-4" />
              {profile?.availability?.is_online ? 'Online' : 'Go Online'}
            </button>
            <button
              onClick={async () => {
                await logout();
                showToast('Signed out successfully.', 'info');
                navigate('/');
              }}
              className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-full bg-white hover:bg-sos-50 shadow-card text-xs font-extrabold text-sos-600 transition"
            >
              <LogOut className="w-4 h-4" />
              {t('logout')}
            </button>
          </div>
        </div>

        {profile?.verification_status !== 'approved' && (
          <div className="bg-amberbrand-50 border border-amberbrand-300 rounded-3xl p-4 flex items-start gap-3 text-sm text-charcoal-900">
            <ShieldAlert className="w-5 h-5 text-amberbrand-600 shrink-0 mt-0.5" />
            <div>
              <strong>Pending Administrator Approval:</strong> Only verified &amp; approved mechanics can go online and
              receive customer assistance requests.
            </div>
          </div>
        )}

        {/* Incoming Dispatch Offers */}
        <section className="bg-white rounded-3xl p-5 shadow-card border border-gray-100 space-y-3">
          <h2 className="text-sm font-extrabold text-charcoal-900">Incoming Assistance Offers</h2>
          {offers.filter((o) => o.offer_status === 'pending').length === 0 ? (
            <div className="text-xs text-charcoal-600 py-3">No pending offers right now. Stay online to receive dispatches.</div>
          ) : (
            offers
              .filter((o) => o.offer_status === 'pending')
              .map((o) => (
                <div key={o.id} className="p-4 rounded-2xl bg-amberbrand-50 border border-amberbrand-300 space-y-2.5">
                  <div className="flex items-center justify-between">
                    <span className="font-extrabold text-sm text-charcoal-900">
                      {o.request_code} • {t(`svc_${o.service_type}`)}
                    </span>
                    <span className="text-xs font-bold text-charcoal-900">{o.distance_km} km • ₹{o.estimated_amount}</span>
                  </div>
                  <div className="text-xs text-charcoal-600">{o.description || o.location_address || 'Roadside assistance needed'}</div>
                  <div className="flex gap-2">
                    <button
                      onClick={() => respondOffer(o.id, true)}
                      className="inline-flex items-center gap-1 px-4 py-2 rounded-full bg-charcoal-900 text-white text-xs font-extrabold"
                    >
                      <CheckCircle2 className="w-4 h-4" /> Accept
                    </button>
                    <button
                      onClick={() => respondOffer(o.id, false)}
                      className="inline-flex items-center gap-1 px-4 py-2 rounded-full bg-white text-sos-600 text-xs font-extrabold"
                    >
                      <XCircle className="w-4 h-4" /> Reject
                    </button>
                  </div>
                </div>
              ))
          )}
        </section>

        {/* Active & Completed Jobs */}
        <section className="bg-white rounded-3xl p-5 shadow-card border border-gray-100 space-y-3">
          <h2 className="text-sm font-extrabold text-charcoal-900">Assigned &amp; Completed Jobs</h2>
          {jobs.length === 0 ? (
            <div className="text-xs text-charcoal-600 py-3">No assigned jobs yet.</div>
          ) : (
            jobs.map((job) => {
              const next = NEXT_STATUS_MAP[job.status];
              return (
                <div key={job.id} className="p-4 rounded-2xl bg-canvas space-y-2.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-extrabold text-sm text-charcoal-900">
                      {job.request_code} • {t(`svc_${job.service_type}`)}
                    </span>
                    <span className="px-2.5 py-0.5 rounded-full bg-white text-[11px] font-bold">
                      {t(`status_${job.status}`)}
                    </span>
                  </div>
                  <div className="text-xs text-charcoal-600">
                    Customer: <strong>{job.customer_name}</strong> ({job.customer_phone}) • {job.location_address || `${job.latitude}, ${job.longitude}`}
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {next && (
                      <button
                        onClick={() => advanceJob(job, next.status)}
                        className="px-4 py-2 rounded-full bg-amberbrand-400 text-charcoal-900 text-xs font-extrabold"
                      >
                        {next.label}
                      </button>
                    )}
                    {!['completed', 'cancelled'].includes(job.status) && (
                      <button
                        onClick={() => shareGps(job.id)}
                        className="inline-flex items-center gap-1 px-4 py-2 rounded-full bg-white text-charcoal-900 text-xs font-bold"
                      >
                        <Crosshair className="w-3.5 h-3.5" /> Ping GPS
                      </button>
                    )}
                    {job.customer_phone && (
                      <a
                        href={`tel:${job.customer_phone}`}
                        className="inline-flex items-center gap-1 px-4 py-2 rounded-full bg-charcoal-900 text-white text-xs font-bold"
                      >
                        <Phone className="w-3.5 h-3.5" /> Call
                      </a>
                    )}
                    {job.navigation?.google_maps && (
                      <a
                        href={job.navigation.google_maps}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 px-4 py-2 rounded-full bg-white text-charcoal-900 text-xs font-bold"
                      >
                        <Navigation className="w-3.5 h-3.5" /> Navigate
                      </a>
                    )}
                  </div>
                </div>
              );
            })
          )}
        </section>

        {/* Pending Cash Payments Confirmation */}
        {payments.some((p) => p.status === 'cash_pending') && (
          <section className="bg-white rounded-3xl p-5 shadow-card border border-gray-100 space-y-2.5">
            <h2 className="text-sm font-extrabold text-charcoal-900">Confirm Cash Received</h2>
            {payments
              .filter((p) => p.status === 'cash_pending')
              .map((p) => (
                <div key={p.id} className="flex items-center justify-between p-3 rounded-2xl bg-canvas text-xs">
                  <span className="font-bold">
                    {p.receipt_number} • ₹{p.amount.toFixed(2)}
                  </span>
                  <button
                    onClick={() => confirmCash(p.id)}
                    className="px-4 py-1.5 rounded-full bg-emerald-600 text-white font-extrabold"
                  >
                    Mark Received
                  </button>
                </div>
              ))}
          </section>
        )}

        {/* Services Management */}
        <section className="bg-white rounded-3xl p-5 shadow-card border border-gray-100 space-y-3">
          <h2 className="text-sm font-extrabold text-charcoal-900">Offered Services &amp; Rates</h2>
          <form onSubmit={addService} className="flex flex-wrap gap-2">
            <select
              value={newService}
              onChange={(e) => setNewService(e.target.value)}
              className="bg-canvas rounded-2xl px-3.5 py-2 text-xs font-semibold"
            >
              {SERVICE_CATALOG.map((s) => (
                <option key={s.key} value={s.key}>{t(`svc_${s.key}`)}</option>
              ))}
            </select>
            <input
              type="number"
              value={newPrice}
              onChange={(e) => setNewPrice(e.target.value)}
              placeholder="Base ₹"
              className="w-28 bg-canvas rounded-2xl px-3.5 py-2 text-xs font-semibold"
            />
            <button type="submit" className="px-5 py-2 rounded-full bg-charcoal-900 text-white text-xs font-extrabold">
              Save Service
            </button>
          </form>
          <div className="flex flex-wrap gap-2">
            {(profile?.services || []).map((s) => (
              <span key={s.id} className="px-3 py-1.5 rounded-full bg-canvas text-xs font-bold text-charcoal-900">
                {t(`svc_${s.service_type}`)} • ₹{s.base_price}
              </span>
            ))}
          </div>
        </section>
      </div>
    </AppShell>
  );
}
