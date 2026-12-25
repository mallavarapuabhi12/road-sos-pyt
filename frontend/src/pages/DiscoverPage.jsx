import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Crosshair, MapPin, Navigation, Phone, Star, Wrench } from 'lucide-react';
import { AppShell } from '../components/AppShell';
import { LeafletMap } from '../components/LeafletMap';
import { useI18n } from '../context/I18nContext';
import { useToast } from '../context/ToastContext';
import { apiRequest } from '../lib/api';
import { SERVICE_CATALOG } from '../lib/i18n';
import { getLastKnownLocation, saveLastKnownLocation } from '../lib/offlineSos';

export default function DiscoverPage() {
  const { t } = useI18n();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const saved = getLastKnownLocation();
  const [lat, setLat] = useState(saved?.latitude ?? '17.385');
  const [lng, setLng] = useState(saved?.longitude ?? '78.4867');
  const [radius, setRadius] = useState('25');
  const [serviceType, setServiceType] = useState('');
  const [onlyOnline, setOnlyOnline] = useState(false);
  const [results, setResults] = useState([]);
  const [searched, setSearched] = useState(false);
  const [loading, setLoading] = useState(false);

  const search = async (customLat = lat, customLng = lng) => {
    setLoading(true);
    try {
      const qs = new URLSearchParams({
        lat: String(customLat),
        lng: String(customLng),
        radius_km: String(radius),
      });
      if (serviceType) qs.set('service_type', serviceType);
      if (onlyOnline) qs.set('only_online', 'true');
      const data = await apiRequest(`/api/v1/mechanics/nearby?${qs.toString()}`);
      setResults(data.mechanics || []);
      setSearched(true);
      saveLastKnownLocation({
        latitude: Number(customLat),
        longitude: Number(customLng),
        label: `${Number(customLat).toFixed(3)}, ${Number(customLng).toFixed(3)}`,
      });
    } catch (err) {
      showToast(err.message, 'error');
    } finally {
      setLoading(false);
    }
  };

  const useGps = () => {
    if (!navigator.geolocation) {
      showToast('Browser GPS unavailable.', 'error');
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const la = Number(pos.coords.latitude.toFixed(6));
        const ln = Number(pos.coords.longitude.toFixed(6));
        setLat(String(la));
        setLng(String(ln));
        search(la, ln);
      },
      () => showToast('Location permission denied. Enter coordinates or click the map.', 'error'),
      { enableHighAccuracy: true, timeout: 10000 },
    );
  };

  const markers = [
    { lat: Number(lat), lng: Number(lng), label: 'Your Search Location', color: '#DC2626' },
    ...results.map((m) => ({
      lat: m.latitude,
      lng: m.longitude,
      label: `${m.workshop_name} (${m.distance_km} km)`,
      color: m.availability?.is_online ? '#10B981' : '#F2BF42',
    })),
  ];

  return (
    <AppShell>
      <div className="max-w-5xl mx-auto space-y-5">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-charcoal-900">Find Nearby Mechanics</h1>
          <p className="text-sm text-charcoal-600 mt-1">Real approved workshops with verified coordinates — no simulated live positions.</p>
        </div>

        {/* Search Controls */}
        <div className="bg-white rounded-3xl p-5 shadow-card border border-gray-100 space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-4 gap-3">
            <input
              type="number"
              step="any"
              value={lat}
              onChange={(e) => setLat(e.target.value)}
              placeholder="Latitude"
              className="bg-canvas rounded-2xl px-3.5 py-2.5 text-sm font-semibold focus:outline-none focus:ring-2 focus:ring-amberbrand-400"
            />
            <input
              type="number"
              step="any"
              value={lng}
              onChange={(e) => setLng(e.target.value)}
              placeholder="Longitude"
              className="bg-canvas rounded-2xl px-3.5 py-2.5 text-sm font-semibold focus:outline-none focus:ring-2 focus:ring-amberbrand-400"
            />
            <select
              value={serviceType}
              onChange={(e) => setServiceType(e.target.value)}
              className="bg-canvas rounded-2xl px-3.5 py-2.5 text-sm font-semibold focus:outline-none focus:ring-2 focus:ring-amberbrand-400"
            >
              <option value="">All Services</option>
              {SERVICE_CATALOG.map((s) => (
                <option key={s.key} value={s.key}>{t(`svc_${s.key}`)}</option>
              ))}
            </select>
            <select
              value={radius}
              onChange={(e) => setRadius(e.target.value)}
              className="bg-canvas rounded-2xl px-3.5 py-2.5 text-sm font-semibold focus:outline-none focus:ring-2 focus:ring-amberbrand-400"
            >
              <option value="10">Within 10 km</option>
              <option value="25">Within 25 km</option>
              <option value="50">Within 50 km</option>
              <option value="100">Within 100 km</option>
            </select>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3">
            <label className="inline-flex items-center gap-2 text-xs font-bold text-charcoal-600 cursor-pointer">
              <input type="checkbox" checked={onlyOnline} onChange={(e) => setOnlyOnline(e.target.checked)} className="rounded" />
              Show online &amp; available only
            </label>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={useGps}
                className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-full bg-amberbrand-50 text-amberbrand-600 text-xs font-extrabold"
              >
                <Crosshair className="w-4 h-4" />
                {t('detectGps')}
              </button>
              <button
                type="button"
                onClick={() => search()}
                disabled={loading}
                className="px-5 py-2.5 rounded-full bg-charcoal-900 text-white text-xs font-extrabold"
              >
                {loading ? 'Searching…' : 'Search Mechanics'}
              </button>
            </div>
          </div>
        </div>

        {/* Interactive Leaflet OpenStreetMap */}
        <LeafletMap
          center={[Number(lat) || 17.385, Number(lng) || 78.4867]}
          markers={markers}
          heightClass="h-72 sm:h-80"
          onPickLocation={({ lat: la, lng: ln }) => {
            setLat(String(la));
            setLng(String(ln));
          }}
        />

        {/* Results */}
        <div className="space-y-3">
          {searched && results.length === 0 && (
            <div className="bg-white rounded-3xl p-8 text-center shadow-card text-sm text-charcoal-600">
              <MapPin className="w-8 h-8 text-gray-400 mx-auto mb-2" />
              No approved mechanics found within {radius} km of this location yet.
            </div>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            {results.map((m) => (
              <div key={m.id} className="bg-white rounded-3xl p-5 shadow-card border border-gray-100 space-y-3">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <h3 className="font-extrabold text-base text-charcoal-900">{m.workshop_name}</h3>
                    <p className="text-xs text-charcoal-600 mt-0.5">{m.address}</p>
                  </div>
                  <span
                    className={`px-2.5 py-1 rounded-full text-[11px] font-bold ${
                      m.availability?.is_online && m.availability?.is_available
                        ? 'bg-emerald-50 text-emerald-700'
                        : 'bg-gray-100 text-gray-600'
                    }`}
                  >
                    {m.availability?.is_online ? 'Online' : 'Offline'}
                  </span>
                </div>

                <div className="flex items-center gap-4 text-xs font-bold text-charcoal-600">
                  <span>{m.distance_km} km away</span>
                  <span>~{m.eta_minutes} min ETA</span>
                  <span className="inline-flex items-center gap-1">
                    <Star className="w-3.5 h-3.5 fill-amberbrand-400 text-amberbrand-400" />
                    {m.avg_rating || 'New'}
                  </span>
                </div>

                <div className="flex flex-wrap gap-1.5">
                  {(m.services || []).map((s) => (
                    <span key={s.id} className="px-2.5 py-1 rounded-full bg-canvas text-[11px] font-semibold text-charcoal-900">
                      {t(`svc_${s.service_type}`)} • ₹{s.base_price}
                    </span>
                  ))}
                </div>

                <div className="flex flex-wrap gap-2 pt-2 border-t border-gray-100">
                  <button
                    onClick={() => navigate(`/request${serviceType ? `?service=${serviceType}` : ''}`)}
                    className="inline-flex items-center gap-1.5 px-4 py-2 rounded-full bg-amberbrand-400 text-charcoal-900 text-xs font-extrabold"
                  >
                    <Wrench className="w-3.5 h-3.5" />
                    Request Help
                  </button>
                  {m.phone && (
                    <a
                      href={`tel:${m.phone}`}
                      className="inline-flex items-center gap-1.5 px-4 py-2 rounded-full bg-charcoal-900 text-white text-xs font-bold"
                    >
                      <Phone className="w-3.5 h-3.5" />
                      Call
                    </a>
                  )}
                  {m.navigation?.google_maps && (
                    <a
                      href={m.navigation.google_maps}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1.5 px-4 py-2 rounded-full bg-canvas text-charcoal-900 text-xs font-bold"
                    >
                      <Navigation className="w-3.5 h-3.5" />
                      Directions
                    </a>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </AppShell>
  );
}
