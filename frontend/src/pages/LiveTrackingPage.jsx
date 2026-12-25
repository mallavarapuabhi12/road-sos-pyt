import { useCallback, useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  ChevronLeft,
  Clock,
  CreditCard,
  Map as MapIcon,
  Navigation,
  Phone,
  Radar,
  RefreshCw,
  Star,
  XCircle,
} from 'lucide-react';
import { AppShell } from '../components/AppShell';
import { LeafletMap } from '../components/LeafletMap';
import { TopDownCarIllustration } from '../components/TopDownCarIllustration';
import { useAuth } from '../context/AuthContext';
import { useI18n } from '../context/I18nContext';
import { useToast } from '../context/ToastContext';
import { apiRequest, getWsUrl } from '../lib/api';

const STATUS_FLOW = [
  'request_created',
  'searching_for_mechanic',
  'mechanic_assigned',
  'accepted',
  'on_the_way',
  'arrived',
  'service_in_progress',
  'completed',
];

export default function LiveTrackingPage() {
  const { requestId } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const { t } = useI18n();
  const { showToast } = useToast();

  const [requests, setRequests] = useState([]);
  const [active, setActive] = useState(null);
  const [viewMode, setViewMode] = useState('radar'); // radar | map
  const [loading, setLoading] = useState(true);
  const [ratingScore, setRatingScore] = useState(5);
  const [ratingComment, setRatingComment] = useState('');
  const [rated, setRated] = useState(false);

  const loadData = useCallback(async () => {
    if (!user) {
      setLoading(false);
      return;
    }
    try {
      if (requestId) {
        const detail = await apiRequest(`/api/v1/requests/${requestId}`);
        setActive(detail);
      } else {
        const list = await apiRequest('/api/v1/requests');
        setRequests(list || []);
        const current = (list || []).find((r) => !['completed', 'cancelled'].includes(r.status)) || list?.[0] || null;
        setActive(current);
      }
    } catch (err) {
      showToast(err.message, 'error');
    } finally {
      setLoading(false);
    }
  }, [requestId, showToast, user]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  // Real-time WebSocket updates for active request
  useEffect(() => {
    if (!active?.id) return;
    const ws = new WebSocket(getWsUrl(`/ws/requests/${active.id}`));
    ws.onmessage = () => {
      loadData();
    };
    ws.onerror = () => {};
    return () => {
      try {
        ws.close();
      } catch {
        // ignore
      }
    };
  }, [active?.id, loadData]);

  const handleAdvanceDispatch = async () => {
    if (!active) return;
    try {
      const res = await apiRequest(`/api/v1/requests/${active.id}/advance-dispatch`, { method: 'POST' });
      setActive(res.request);
      showToast(res.new_offer_id ? 'Dispatched to next closest mechanic.' : 'Checked eligible mechanics within max radius.', 'info');
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  const handleCancel = async () => {
    if (!active || !window.confirm('Cancel this assistance request?')) return;
    try {
      const updated = await apiRequest(`/api/v1/requests/${active.id}/status`, {
        method: 'PUT',
        body: JSON.stringify({ status: 'cancelled', note: 'Cancelled by customer' }),
      });
      setActive(updated);
      showToast('Request cancelled.', 'info');
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  const handleCashPayment = async () => {
    if (!active) return;
    try {
      const res = await apiRequest('/api/v1/payments/orders', {
        method: 'POST',
        body: JSON.stringify({ request_id: active.id, payment_method: 'cash' }),
      });
      showToast(`Cash receipt ${res.payment.receipt_number} created.`, 'success');
      navigate('/payments');
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  const handleOnlinePayment = async () => {
    if (!active) return;
    try {
      await apiRequest('/api/v1/payments/orders', {
        method: 'POST',
        body: JSON.stringify({ request_id: active.id, payment_method: 'online' }),
      });
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  const handleRate = async (e) => {
    e.preventDefault();
    if (!active) return;
    try {
      await apiRequest('/api/v1/ratings', {
        method: 'POST',
        body: JSON.stringify({ request_id: active.id, score: ratingScore, comment: ratingComment }),
      });
      setRated(true);
      showToast('Thank you for rating your mechanic!', 'success');
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  if (!user) {
    return (
      <AppShell>
        <div className="max-w-md mx-auto bg-white rounded-4xl p-8 shadow-soft text-center mt-8">
          <Radar className="w-12 h-12 text-amberbrand-500 mx-auto mb-3" />
          <h2 className="text-xl font-extrabold">Track Live Assistance</h2>
          <p className="text-sm text-charcoal-600 mt-2">Sign in to view real-time mechanic dispatch and GPS updates.</p>
          <button
            onClick={() => navigate('/auth?next=/track')}
            className="mt-5 px-7 py-3 rounded-full bg-amberbrand-400 text-charcoal-900 font-bold"
          >
            {t('login')}
          </button>
        </div>
      </AppShell>
    );
  }

  if (loading) {
    return (
      <AppShell>
        <div className="py-20 text-center text-sm font-semibold text-charcoal-600">{t('loading')}</div>
      </AppShell>
    );
  }

  if (!active) {
    return (
      <AppShell>
        <div className="max-w-md mx-auto bg-white rounded-4xl p-8 shadow-soft text-center mt-8">
          <Radar className="w-12 h-12 text-amberbrand-500 mx-auto mb-3" />
          <h2 className="text-xl font-extrabold">No Active Requests</h2>
          <p className="text-sm text-charcoal-600 mt-2">Request roadside assistance anytime and track every step live right here.</p>
          <button
            onClick={() => navigate('/request')}
            className="mt-5 px-7 py-3 rounded-full bg-charcoal-900 text-white font-bold"
          >
            {t('requestNow')}
          </button>
        </div>
      </AppShell>
    );
  }

  const mech = active.assigned_mechanic;
  const stepIdx = STATUS_FLOW.indexOf(active.status);
  const progressPct = active.status === 'cancelled' ? 0 : Math.max(12, Math.round(((stepIdx + 1) / STATUS_FLOW.length) * 100));

  const mapMarkers = [
    { lat: active.latitude, lng: active.longitude, label: `Customer (${active.request_code})`, color: '#DC2626' },
  ];
  if (mech?.latitude != null && mech?.longitude != null) {
    mapMarkers.push({
      lat: mech.latitude,
      lng: mech.longitude,
      label: `${mech.workshop_name} (Last GPS: ${mech.last_location_at ? new Date(mech.last_location_at).toLocaleTimeString() : 'workshop'})`,
      color: '#F2BF42',
    });
  }

  return (
    <AppShell>
      <div className="max-w-3xl mx-auto space-y-5">
        {/* Screen 3 Inspired Centered Header */}
        <div className="flex items-center justify-between">
          <button
            onClick={() => navigate('/')}
            className="w-11 h-11 rounded-full bg-white shadow-card flex items-center justify-center"
            aria-label={t('back')}
          >
            <ChevronLeft className="w-5 h-5 text-charcoal-900" />
          </button>
          <h1 className="text-lg font-extrabold text-charcoal-900">
            {active.status === 'searching_for_mechanic' ? 'Searching...' : t(`status_${active.status}`)}
          </h1>
          <button
            onClick={loadData}
            className="w-11 h-11 rounded-full bg-white shadow-card flex items-center justify-center"
            aria-label="Refresh status"
          >
            <RefreshCw className="w-4 h-4 text-charcoal-900" />
          </button>
        </div>

        {/* Main Screen 3 Inspired Radar / Map Card */}
        <div className="bg-white rounded-4xl p-6 shadow-soft border border-gray-100">
          {/* Top Summary Row (Matches "Rydo / 9% battery level") */}
          <div className="flex items-start justify-between gap-4">
            <div>
              <div className="text-xl font-extrabold text-charcoal-900">
                {mech ? mech.workshop_name : t(`svc_${active.service_type}`)}
              </div>
              <div className="text-xs font-medium text-charcoal-600 mt-0.5">
                {active.request_code} • {active.location_address || `${active.latitude.toFixed(4)}, ${active.longitude.toFixed(4)}`}
              </div>
            </div>
            <div className="text-right">
              <div className="inline-flex items-center gap-1.5 text-2xl font-extrabold text-charcoal-900">
                <span className="w-2.5 h-2.5 rounded-full bg-amberbrand-400" />
                {progressPct}%
              </div>
              <div className="text-[11px] font-semibold text-charcoal-600">request progress</div>
            </div>
          </div>

          {/* Toggle Pills: Radar View vs Live Map */}
          <div className="flex items-center justify-center gap-2 mt-4">
            <button
              onClick={() => setViewMode('radar')}
              className={`px-4 py-1.5 rounded-full text-xs font-bold transition ${
                viewMode === 'radar' ? 'bg-amberbrand-400 text-charcoal-900' : 'bg-canvas text-charcoal-600'
              }`}
            >
              Radar View
            </button>
            <button
              onClick={() => setViewMode('map')}
              className={`inline-flex items-center gap-1 px-4 py-1.5 rounded-full text-xs font-bold transition ${
                viewMode === 'map' ? 'bg-amberbrand-400 text-charcoal-900' : 'bg-canvas text-charcoal-600'
              }`}
            >
              <MapIcon className="w-3.5 h-3.5" />
              Live Map
            </button>
          </div>

          {viewMode === 'radar' ? (
            <div className="flex flex-col items-center py-6">
              <div className="relative flex items-center justify-center w-64 h-64 sm:w-72 sm:h-72">
                <div className="absolute inset-0 rounded-full bg-amberbrand-100/70 radar-ring" />
                <div className="absolute inset-4 rounded-full bg-amberbrand-100/80 radar-ring-delay" />
                <div className="absolute inset-10 rounded-full bg-amberbrand-50 border border-amberbrand-200/60" />

                {/* Left metric (5 min style) */}
                <div className="absolute -left-2 sm:-left-6 top-1/2 -translate-y-1/2 flex items-center gap-1 text-xs font-bold text-charcoal-900 bg-white/90 px-2.5 py-1 rounded-full shadow-sm">
                  <Clock className="w-3.5 h-3.5 text-amberbrand-500" />
                  <span>{mech?.eta_minutes ? `${mech.eta_minutes} min` : `${active.search_radius_km} km`}</span>
                </div>

                {/* Right metric */}
                <div className="absolute -right-2 sm:-right-6 top-1/2 -translate-y-1/2 text-xs font-bold text-charcoal-900 bg-white/90 px-2.5 py-1 rounded-full shadow-sm">
                  {mech?.distance_km != null ? `${mech.distance_km} km` : `Offers: ${active.offers?.length || 0}`}
                </div>

                <TopDownCarIllustration className="relative z-10 w-24 h-48 sm:w-28 sm:h-52" />
              </div>

              {/* Dotted vertical line + Circular Action Button (Exact Screen 3 signature detail) */}
              <div className="h-10 border-l-2 border-dotted border-amberbrand-300 my-1" />
              {mech?.phone ? (
                <a
                  href={`tel:${mech.phone}`}
                  className="w-16 h-16 rounded-full bg-amberbrand-50 border-[5px] border-amberbrand-300 flex items-center justify-center shadow-soft hover:scale-105 transition"
                  aria-label="Call assigned mechanic"
                >
                  <Phone className="w-6 h-6 text-charcoal-900" />
                </a>
              ) : (
                <button
                  onClick={handleAdvanceDispatch}
                  className="w-16 h-16 rounded-full bg-amberbrand-50 border-[5px] border-amberbrand-300 flex items-center justify-center shadow-soft hover:scale-105 transition"
                  title="Check timeout & dispatch next mechanic"
                  aria-label="Advance mechanic dispatch"
                >
                  <RefreshCw className="w-6 h-6 text-charcoal-900" />
                </button>
              )}
              <div className="text-[11px] font-semibold text-charcoal-600 mt-2 text-center">
                {mech?.last_location_at
                  ? `Mechanic last GPS update: ${new Date(mech.last_location_at).toLocaleString()} (while app is active)`
                  : 'Waiting for live GPS update (browser tracking works while mechanic app is active).'}
              </div>
            </div>
          ) : (
            <div className="mt-4 space-y-2">
              <LeafletMap center={[active.latitude, active.longitude]} markers={mapMarkers} heightClass="h-72" />
              {mech?.navigation?.google_maps && (
                <a
                  href={mech.navigation.google_maps}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1.5 text-xs font-bold text-amberbrand-600"
                >
                  <Navigation className="w-3.5 h-3.5" />
                  Open Mechanic Workshop in Maps
                </a>
              )}
            </div>
          )}

          {/* Action Bar */}
          <div className="flex flex-wrap gap-2.5 justify-center pt-4 border-t border-gray-100">
            {active.status === 'searching_for_mechanic' && (
              <button
                onClick={handleAdvanceDispatch}
                className="px-5 py-2.5 rounded-full bg-amberbrand-400 text-charcoal-900 text-xs font-extrabold"
              >
                Check Timeout / Next Mechanic
              </button>
            )}
            {!['completed', 'cancelled'].includes(active.status) && (
              <button
                onClick={handleCancel}
                className="inline-flex items-center gap-1.5 px-5 py-2.5 rounded-full bg-sos-50 text-sos-600 text-xs font-extrabold"
              >
                <XCircle className="w-4 h-4" />
                {t('cancel')}
              </button>
            )}
            <button
              onClick={handleCashPayment}
              className="inline-flex items-center gap-1.5 px-5 py-2.5 rounded-full bg-charcoal-900 text-white text-xs font-bold"
            >
              <CreditCard className="w-4 h-4" />
              {t('cashPayment')} (₹{active.final_amount ?? active.estimated_amount})
            </button>
            <button
              onClick={handleOnlinePayment}
              className="px-5 py-2.5 rounded-full bg-canvas text-charcoal-900 text-xs font-bold"
            >
              {t('onlinePayment')}
            </button>
          </div>
        </div>

        {/* Status Timeline */}
        <div className="bg-white rounded-3xl p-5 shadow-card border border-gray-100">
          <h2 className="text-sm font-extrabold text-charcoal-900 mb-3">Status Timeline</h2>
          <div className="space-y-3">
            {(active.status_history || []).map((h) => (
              <div key={h.id} className="flex items-start gap-3">
                <div className="w-2.5 h-2.5 rounded-full bg-amberbrand-400 mt-1.5 shrink-0" />
                <div className="flex-1 text-xs">
                  <div className="font-bold text-charcoal-900">{t(`status_${h.new_status}`)}</div>
                  {h.note && <div className="text-charcoal-600 mt-0.5">{h.note}</div>}
                  <div className="text-[11px] text-gray-400 mt-0.5">
                    {h.created_at ? new Date(h.created_at).toLocaleString() : ''}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Rate Completed Request */}
        {active.status === 'completed' && active.assigned_mechanic && !rated && (
          <form onSubmit={handleRate} className="bg-white rounded-3xl p-5 shadow-card border border-gray-100 space-y-3">
            <h2 className="text-sm font-extrabold text-charcoal-900">Rate Your Experience</h2>
            <div className="flex gap-2">
              {[1, 2, 3, 4, 5].map((n) => (
                <button key={n} type="button" onClick={() => setRatingScore(n)}>
                  <Star className={`w-7 h-7 ${n <= ratingScore ? 'fill-amberbrand-400 text-amberbrand-400' : 'text-gray-300'}`} />
                </button>
              ))}
            </div>
            <textarea
              rows={2}
              value={ratingComment}
              onChange={(e) => setRatingComment(e.target.value)}
              placeholder="Share feedback about speed and repair quality…"
              className="w-full bg-canvas rounded-2xl px-3.5 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-amberbrand-400"
            />
            <button type="submit" className="px-6 py-2.5 rounded-full bg-amberbrand-400 text-charcoal-900 font-bold text-sm">
              Submit Rating
            </button>
          </form>
        )}

        {/* Recent Requests Switcher */}
        {!requestId && requests.length > 1 && (
          <div className="bg-white rounded-3xl p-5 shadow-card border border-gray-100">
            <h2 className="text-sm font-extrabold text-charcoal-900 mb-3">Your Requests</h2>
            <div className="space-y-2">
              {requests.map((r) => (
                <button
                  key={r.id}
                  onClick={() => setActive(r)}
                  className={`w-full text-left p-3 rounded-2xl flex items-center justify-between text-xs font-semibold transition ${
                    active.id === r.id ? 'bg-amberbrand-50 border border-amberbrand-300' : 'bg-canvas hover:bg-gray-100'
                  }`}
                >
                  <span>
                    {r.request_code} • {t(`svc_${r.service_type}`)}
                  </span>
                  <span className="font-bold text-charcoal-900">{t(`status_${r.status}`)}</span>
                </button>
              ))}
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}
