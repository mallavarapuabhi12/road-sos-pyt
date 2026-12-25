import { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AlertTriangle, CheckCircle2, Clock, RefreshCw, Wifi, WifiOff } from 'lucide-react';
import { AppShell } from '../components/AppShell';
import { useAuth } from '../context/AuthContext';
import { useI18n } from '../context/I18nContext';
import { useToast } from '../context/ToastContext';
import { apiRequest } from '../lib/api';
import {
  generateClientEventId,
  getLastKnownLocation,
  listOfflineSosQueue,
  queueOfflineSos,
  saveLastKnownLocation,
} from '../lib/offlineSos';

export default function SosPage() {
  const { user, isOnline, syncOfflineQueue } = useAuth();
  const { t } = useI18n();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [message, setMessage] = useState('Emergency roadside breakdown — please send help immediately.');
  const [sending, setSending] = useState(false);
  const [history, setHistory] = useState([]);
  const [offlineQueue, setOfflineQueue] = useState([]);

  const loadAll = useCallback(async () => {
    const q = await listOfflineSosQueue();
    setOfflineQueue(q);
    if (user && navigator.onLine) {
      apiRequest('/api/v1/sos')
        .then((rows) => setHistory(rows || []))
        .catch(() => {});
    }
  }, [user]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const captureBestLocation = () =>
    new Promise((resolve) => {
      if (navigator.geolocation) {
        navigator.geolocation.getCurrentPosition(
          (pos) => {
            const loc = {
              latitude: Number(pos.coords.latitude.toFixed(6)),
              longitude: Number(pos.coords.longitude.toFixed(6)),
              location_source: 'gps',
            };
            saveLastKnownLocation({ ...loc, label: `${loc.latitude.toFixed(3)}, ${loc.longitude.toFixed(3)}` });
            resolve(loc);
          },
          () => {
            const saved = getLastKnownLocation();
            resolve(
              saved?.latitude != null
                ? { latitude: saved.latitude, longitude: saved.longitude, location_source: 'last_known' }
                : { latitude: null, longitude: null, location_source: 'unavailable' },
            );
          },
          { enableHighAccuracy: true, timeout: 6000 },
        );
      } else {
        const saved = getLastKnownLocation();
        resolve(
          saved?.latitude != null
            ? { latitude: saved.latitude, longitude: saved.longitude, location_source: 'last_known' }
            : { latitude: null, longitude: null, location_source: 'unavailable' },
        );
      }
    });

  const handleTriggerSos = async () => {
    if (!user) {
      navigate('/auth?next=/sos');
      return;
    }
    setSending(true);
    try {
      const loc = await captureBestLocation();
      const eventId = generateClientEventId();

      if (!navigator.onLine) {
        await queueOfflineSos({
          client_event_id: eventId,
          latitude: loc.latitude,
          longitude: loc.longitude,
          location_source: loc.location_source,
          message,
        });
        showToast('Offline detected: SOS saved securely in IndexedDB and will sync automatically when online.', 'info');
        await loadAll();
        return;
      }

      const res = await apiRequest('/api/v1/sos', {
        method: 'POST',
        body: JSON.stringify({
          client_event_id: eventId,
          latitude: loc.latitude,
          longitude: loc.longitude,
          location_source: loc.location_source,
          message,
        }),
      });
      showToast(`SOS ${res.sos_code} saved & dispatched!`, 'success');
      await loadAll();
    } catch (err) {
      // If network dropped mid-flight, fall back to offline queue
      const loc = getLastKnownLocation();
      await queueOfflineSos({
        client_event_id: generateClientEventId(),
        latitude: loc?.latitude ?? null,
        longitude: loc?.longitude ?? null,
        location_source: loc?.latitude != null ? 'last_known' : 'unavailable',
        message,
      });
      showToast(`Saved locally to offline queue (${err.message}).`, 'error');
      await loadAll();
    } finally {
      setSending(false);
    }
  };

  return (
    <AppShell>
      <div className="max-w-2xl mx-auto space-y-5">
        {/* Status Indicator */}
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl sm:text-3xl font-extrabold text-charcoal-900">{t('emergencySos')}</h1>
            <p className="text-sm text-charcoal-600 mt-1">{t('sosSubtitle')}</p>
          </div>
          <span
            className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-extrabold ${
              isOnline ? 'bg-emerald-50 text-emerald-700' : 'bg-sos-50 text-sos-600'
            }`}
          >
            {isOnline ? <Wifi className="w-3.5 h-3.5" /> : <WifiOff className="w-3.5 h-3.5" />}
            {isOnline ? 'Online' : 'Offline Mode'}
          </span>
        </div>

        {/* Big Prominent Red SOS Trigger Card */}
        <div className="bg-white rounded-4xl p-6 sm:p-8 shadow-soft border border-red-100 flex flex-col items-center text-center space-y-5">
          <button
            onClick={handleTriggerSos}
            disabled={sending}
            className="sos-pulse w-44 h-44 sm:w-48 sm:h-48 rounded-full bg-sos-600 hover:bg-sos-700 text-white shadow-sos flex flex-col items-center justify-center gap-2 transition active:scale-95 disabled:opacity-70"
          >
            <AlertTriangle className="w-12 h-12" />
            <span className="text-2xl font-extrabold tracking-wider">{sending ? 'SENDING…' : 'SOS'}</span>
            <span className="text-[11px] font-semibold uppercase opacity-90">Tap for Emergency</span>
          </button>

          <textarea
            rows={2}
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            className="w-full bg-canvas rounded-2xl px-4 py-3 text-sm font-medium text-charcoal-900 focus:outline-none focus:ring-2 focus:ring-sos-500"
            placeholder="Emergency message…"
          />

          <div className="text-xs text-charcoal-600 leading-relaxed max-w-md">
            When offline (no internet/cellular data), remote alerts cannot be sent immediately — your SOS is saved in your
            device&apos;s IndexedDB queue with last-known coordinates and synchronised automatically when connectivity returns.
          </div>
        </div>

        {/* Offline IndexedDB Queue */}
        {offlineQueue.length > 0 && (
          <div className="bg-white rounded-3xl p-5 shadow-card border border-amberbrand-200 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-extrabold text-charcoal-900">{t('offlineQueue')}</h2>
              <button
                onClick={async () => {
                  await syncOfflineQueue();
                  await loadAll();
                }}
                className="inline-flex items-center gap-1 px-3 py-1.5 rounded-full bg-amberbrand-400 text-charcoal-900 text-xs font-extrabold"
              >
                <RefreshCw className="w-3.5 h-3.5" />
                Sync Now
              </button>
            </div>
            {offlineQueue.map((item) => (
              <div key={item.client_event_id} className="p-3 rounded-2xl bg-canvas flex items-center justify-between gap-3 text-xs">
                <div className="min-w-0">
                  <div className="font-bold text-charcoal-900 truncate">{item.message}</div>
                  <div className="text-charcoal-600 mt-0.5">
                    {new Date(item.client_created_at).toLocaleString()} • {item.location_source}
                  </div>
                </div>
                <span
                  className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-full font-bold shrink-0 ${
                    item.sync_status === 'synced' ? 'bg-emerald-50 text-emerald-700' : 'bg-amberbrand-100 text-amberbrand-600'
                  }`}
                >
                  {item.sync_status === 'synced' ? <CheckCircle2 className="w-3.5 h-3.5" /> : <Clock className="w-3.5 h-3.5" />}
                  {item.sync_status === 'synced' ? t('synced') : t('pending')}
                </span>
              </div>
            ))}
          </div>
        )}

        {/* Saved Server SOS Alert Logs (Honest Provider Statuses) */}
        <div className="bg-white rounded-3xl p-5 shadow-card border border-gray-100 space-y-3">
          <h2 className="text-sm font-extrabold text-charcoal-900">Recent SOS Alerts &amp; Delivery Status</h2>
          {history.length === 0 ? (
            <div className="text-xs text-charcoal-600 py-4 text-center">No SOS alerts recorded yet.</div>
          ) : (
            history.map((s) => (
              <div key={s.id} className="p-4 rounded-2xl bg-canvas space-y-2.5 border border-gray-200/70">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-extrabold text-sm text-sos-600">{s.sos_code}</span>
                  <span className="px-2.5 py-0.5 rounded-full bg-white text-[11px] font-bold text-charcoal-900 uppercase">
                    {s.status}
                  </span>
                </div>
                <p className="text-xs font-medium text-charcoal-900">{s.message}</p>
                <div className="text-[11px] text-charcoal-600">
                  Location ({s.location_source}): {s.latitude != null ? `${s.latitude}, ${s.longitude}` : 'unavailable'} •{' '}
                  {new Date(s.created_at).toLocaleString()}
                </div>
                <div className="flex flex-wrap gap-1.5 pt-1">
                  {(s.recipients || []).map((r) => (
                    <span
                      key={r.id}
                      className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                        r.delivery_status === 'delivered' || r.delivery_status === 'in_app_saved'
                          ? 'bg-emerald-50 text-emerald-700'
                          : r.delivery_status === 'not_configured'
                            ? 'bg-amberbrand-100 text-charcoal-900'
                            : 'bg-sos-50 text-sos-600'
                      }`}
                      title={r.error_detail || ''}
                    >
                      {r.recipient_name} ({r.channel}): {r.delivery_status}
                    </span>
                  ))}
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </AppShell>
  );
}
