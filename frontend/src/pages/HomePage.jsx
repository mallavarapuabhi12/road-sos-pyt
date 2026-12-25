import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  AlertTriangle,
  BatteryCharging,
  ChevronRight,
  Clock,
  Disc,
  Fuel,
  MapPin,
  Search,
  SlidersHorizontal,
  Star,
  Truck,
  Wrench,
  Zap,
} from 'lucide-react';
import { AppShell, MobileTopHeader } from '../components/AppShell';
import { useAuth } from '../context/AuthContext';
import { useI18n } from '../context/I18nContext';
import { useToast } from '../context/ToastContext';
import { apiRequest } from '../lib/api';
import { SERVICE_CATALOG } from '../lib/i18n';
import { getLastKnownLocation, saveLastKnownLocation } from '../lib/offlineSos';

const SERVICE_ICONS = {
  battery_problem: BatteryCharging,
  tyre_puncture: Disc,
  towing: Truck,
  emergency_fuel_delivery: Fuel,
  engine_problem: Wrench,
  starting_problem: Zap,
  electrical_problem: Zap,
  fuel_problem: Fuel,
  general_repair: Wrench,
};

export default function HomePage() {
  const { user } = useAuth();
  const { t } = useI18n();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [activeCategory, setActiveCategory] = useState('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [locationLabel, setLocationLabel] = useState(() => {
    const saved = getLastKnownLocation();
    return saved?.label || user?.city || 'Set GPS Location';
  });
  const [coords, setCoords] = useState(() => getLastKnownLocation());
  const [nearbyMechanics, setNearbyMechanics] = useState([]);
  const [activeRequest, setActiveRequest] = useState(null);
  const [detecting, setDetecting] = useState(false);

  const detectGps = () => {
    if (!navigator.geolocation) {
      showToast('Geolocation is not supported on this device.', 'error');
      return;
    }
    setDetecting(true);
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const next = {
          latitude: Number(pos.coords.latitude.toFixed(6)),
          longitude: Number(pos.coords.longitude.toFixed(6)),
          label: `${pos.coords.latitude.toFixed(3)}, ${pos.coords.longitude.toFixed(3)}`,
        };
        setCoords(next);
        setLocationLabel(next.label);
        saveLastKnownLocation(next);
        setDetecting(false);
        showToast('Current GPS location captured.', 'success');
        if (user) {
          apiRequest('/api/v1/users/location', {
            method: 'PUT',
            body: JSON.stringify({
              latitude: next.latitude,
              longitude: next.longitude,
              accuracy_meters: pos.coords.accuracy,
              source: 'browser_gps',
            }),
          }).catch(() => {});
        }
      },
      () => {
        setDetecting(false);
        showToast('Unable to read GPS. Allow location permission or enter manually in Nearby.', 'error');
      },
      { enableHighAccuracy: true, timeout: 10000 },
    );
  };

  useEffect(() => {
    if (!coords?.latitude || !coords?.longitude) return;
    apiRequest(`/api/v1/mechanics/nearby?lat=${coords.latitude}&lng=${coords.longitude}&radius_km=25`)
      .then((res) => setNearbyMechanics(res.mechanics || []))
      .catch(() => {});
  }, [coords?.latitude, coords?.longitude]);

  useEffect(() => {
    if (!user || user.role !== 'user') return;
    apiRequest('/api/v1/requests')
      .then((rows) => {
        const active = (rows || []).find((r) => !['completed', 'cancelled'].includes(r.status));
        setActiveRequest(active || null);
      })
      .catch(() => {});
  }, [user]);

  const categories = [
    { key: 'all', label: t('allServices') },
    { key: 'battery_problem', label: 'Battery' },
    { key: 'tyre_puncture', label: 'Tyre' },
    { key: 'towing', label: 'Towing' },
    { key: 'emergency_fuel_delivery', label: 'Fuel' },
    { key: 'engine_problem', label: 'Engine' },
  ];

  const filteredServices = SERVICE_CATALOG.filter((item) => {
    const matchesCat = activeCategory === 'all' || item.key === activeCategory;
    const label = t(`svc_${item.key}`).toLowerCase();
    const matchesQuery =
      !searchQuery.trim() || label.includes(searchQuery.toLowerCase()) || item.desc.toLowerCase().includes(searchQuery.toLowerCase());
    return matchesCat && matchesQuery;
  });

  const heroService = filteredServices[0] || SERVICE_CATALOG[0];
  const restServices = filteredServices.slice(1);
  const firstName = (user?.full_name || 'Driver').split(' ')[0];

  return (
    <AppShell>
      <MobileTopHeader city={detecting ? 'Locating…' : locationLabel} onLocationClick={detectGps} />

      <div className="max-w-5xl mx-auto space-y-5 pt-1 md:pt-2">
        {/* Greeting + Location Desktop Row */}
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
          <div>
            <h1 className="text-3xl sm:text-4xl font-extrabold tracking-tight text-charcoal-900">
              {t('hello')} {firstName}!
            </h1>
            <p className="text-sm sm:text-base text-charcoal-600 mt-1">{t('homeSubtitle')}</p>
          </div>
          <button
            onClick={detectGps}
            className="hidden sm:inline-flex items-center gap-2 px-4 py-2.5 rounded-full bg-white shadow-card text-sm font-semibold text-charcoal-900 hover:bg-gray-50 transition self-start"
          >
            <MapPin className="w-4 h-4 text-amberbrand-500" />
            <span>{detecting ? 'Locating…' : locationLabel}</span>
          </button>
        </div>

        {/* Pill Search Bar (Matches Screen 1) */}
        <div className="bg-white rounded-full shadow-card p-2 pl-4 flex items-center gap-3 border border-gray-100">
          <Search className="w-5 h-5 text-charcoal-600 shrink-0" />
          <div className="flex-1 min-w-0">
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder={t('searchPrompt')}
              className="w-full bg-transparent text-sm font-semibold text-charcoal-900 placeholder:text-charcoal-900 focus:outline-none"
            />
            <div className="text-[11px] font-medium text-charcoal-600 truncate">{t('searchHint')}</div>
          </div>
          <button
            onClick={() => navigate('/discover')}
            className="w-11 h-11 rounded-full bg-canvas hover:bg-amberbrand-100 flex items-center justify-center transition shrink-0"
            aria-label="Filter nearby mechanics"
          >
            <SlidersHorizontal className="w-4 h-4 text-charcoal-900" />
          </button>
        </div>

        {/* Horizontal Filter Pills (Active = Solid Black Charcoal) */}
        <div className="flex items-center gap-2.5 overflow-x-auto no-scrollbar pb-1">
          {categories.map((cat) => {
            const active = activeCategory === cat.key;
            return (
              <button
                key={cat.key}
                onClick={() => setActiveCategory(cat.key)}
                className={`px-5 py-2.5 rounded-full text-sm font-bold whitespace-nowrap transition shadow-sm ${
                  active
                    ? 'bg-charcoal-900 text-white'
                    : 'bg-white text-charcoal-600 hover:bg-gray-50'
                }`}
              >
                {cat.label}
              </button>
            );
          })}
        </div>

        {/* Active Request Live Banner */}
        {activeRequest && (
          <button
            onClick={() => navigate(`/track/${activeRequest.id}`)}
            className="w-full bg-charcoal-900 text-white rounded-3xl p-4 flex items-center justify-between gap-3 shadow-soft hover:bg-charcoal-800 transition text-left"
          >
            <div className="flex items-center gap-3 min-w-0">
              <div className="w-11 h-11 rounded-full bg-amberbrand-400 text-charcoal-900 flex items-center justify-center shrink-0">
                <Clock className="w-5 h-5" />
              </div>
              <div className="min-w-0">
                <div className="text-xs font-semibold text-amberbrand-300 uppercase tracking-wide">
                  Active • {activeRequest.request_code}
                </div>
                <div className="font-bold text-sm sm:text-base truncate">
                  {t(`svc_${activeRequest.service_type}`)} — {t(`status_${activeRequest.status}`)}
                </div>
              </div>
            </div>
            <ChevronRight className="w-5 h-5 text-amberbrand-400 shrink-0" />
          </button>
        )}

        {/* Main Grid: Signature Golden Hero Card + Prominent Red Emergency SOS Card */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
          {/* Featured Golden Amber Card (Direct match to Screenshot Screen 1) */}
          <div className="lg:col-span-2 bg-amberbrand-400 rounded-4xl p-5 sm:p-7 shadow-soft relative overflow-hidden flex flex-col justify-between min-h-[260px] sm:min-h-[300px]">
            <div className="flex items-start justify-between gap-4 relative z-10">
              <div>
                <h2 className="text-2xl sm:text-3xl font-extrabold text-charcoal-900 tracking-tight">
                  {t(`svc_${heroService.key}`)}
                </h2>
                <div className="flex items-center gap-3 mt-1.5 text-sm font-bold text-charcoal-900/85">
                  <span className="bg-white/60 backdrop-blur-sm px-2.5 py-0.5 rounded-full">
                    ₹{heroService.price} base
                  </span>
                  <span className="inline-flex items-center gap-1">
                    <Star className="w-4 h-4 fill-charcoal-900 text-charcoal-900" />
                    {heroService.rating}
                  </span>
                  <span>• ~{heroService.eta}</span>
                </div>
                <p className="text-xs sm:text-sm font-medium text-charcoal-900/80 mt-2 max-w-sm">
                  {heroService.desc}
                </p>
              </div>
              <button
                onClick={() => navigate('/sos')}
                className="w-11 h-11 rounded-full bg-white shadow-card flex items-center justify-center hover:scale-105 transition shrink-0"
                title={t('emergencySos')}
                aria-label={t('emergencySos')}
              >
                <AlertTriangle className="w-5 h-5 text-sos-600" />
              </button>
            </div>

            <div className="relative flex flex-col sm:flex-row sm:items-end justify-between gap-4 mt-4">
              <img
                src="/assets/hero-sedan.jpg"
                alt="Roadside Assistance Sedan"
                className="w-full sm:w-[68%] h-40 sm:h-48 object-cover object-center rounded-3xl mix-blend-multiply opacity-95 -mx-1"
              />
              <button
                onClick={() => navigate(`/request?service=${heroService.key}`)}
                className="sm:absolute sm:right-0 sm:bottom-0 px-7 py-3.5 rounded-full bg-charcoal-900 hover:bg-charcoal-800 text-white text-sm font-bold shadow-pill transition active:scale-95 whitespace-nowrap"
              >
                {t('requestNow')}
              </button>
            </div>
          </div>

          {/* Emergency SOS Red Card */}
          <div className="bg-white rounded-4xl p-6 shadow-soft flex flex-col justify-between border border-red-100">
            <div>
              <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-sos-50 text-sos-600 text-xs font-extrabold uppercase tracking-wider">
                <span className="w-2 h-2 rounded-full bg-sos-600 animate-ping" />
                24/7 Emergency
              </div>
              <h3 className="text-xl font-extrabold text-charcoal-900 mt-3">{t('emergencySos')}</h3>
              <p className="text-sm text-charcoal-600 mt-1.5 leading-relaxed">{t('sosSubtitle')}</p>
            </div>

            <div className="mt-6 flex flex-col gap-2.5">
              <button
                onClick={() => navigate('/sos')}
                className="sos-pulse w-full py-4 rounded-full bg-sos-600 hover:bg-sos-700 text-white font-extrabold text-base shadow-sos flex items-center justify-center gap-2 transition active:scale-95"
              >
                <AlertTriangle className="w-5 h-5" />
                <span>TRIGGER SOS</span>
              </button>
              <button
                onClick={() => navigate('/contacts')}
                className="w-full py-2.5 rounded-full bg-canvas hover:bg-gray-200 text-charcoal-900 font-semibold text-xs transition"
              >
                Manage {t('contacts')}
              </button>
            </div>
          </div>
        </div>

        {/* Service Cards Grid (Soft White Cards matching Screen 1 below hero) */}
        <section>
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-lg font-extrabold text-charcoal-900">Roadside Services</h2>
            <button
              onClick={() => navigate('/request')}
              className="text-xs font-bold text-amberbrand-600 hover:text-amberbrand-500"
            >
              Custom Request &rarr;
            </button>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {restServices.map((svc) => {
              const Icon = SERVICE_ICONS[svc.key] || Wrench;
              return (
                <div
                  key={svc.key}
                  onClick={() => navigate(`/request?service=${svc.key}`)}
                  role="button"
                  tabIndex={0}
                  onKeyDown={(e) => e.key === 'Enter' && navigate(`/request?service=${svc.key}`)}
                  className="bg-white rounded-3xl p-5 shadow-card hover:shadow-soft transition cursor-pointer flex flex-col justify-between border border-gray-100/80 group"
                >
                  <div className="flex items-start justify-between gap-3">
                    <div className="w-12 h-12 rounded-2xl bg-amberbrand-50 text-amberbrand-600 flex items-center justify-center group-hover:bg-amberbrand-400 group-hover:text-charcoal-900 transition">
                      <Icon className="w-6 h-6" />
                    </div>
                    <span className="px-2.5 py-1 rounded-full bg-canvas text-xs font-bold text-charcoal-900">
                      ₹{svc.price}
                    </span>
                  </div>
                  <div className="mt-4">
                    <h3 className="font-extrabold text-base text-charcoal-900">{t(`svc_${svc.key}`)}</h3>
                    <p className="text-xs text-charcoal-600 mt-1 leading-relaxed">{svc.desc}</p>
                  </div>
                  <div className="flex items-center justify-between mt-4 pt-3 border-t border-gray-100 text-xs font-bold text-charcoal-600">
                    <span className="inline-flex items-center gap-1">
                      <Star className="w-3.5 h-3.5 fill-amberbrand-400 text-amberbrand-400" />
                      {svc.rating} • ~{svc.eta}
                    </span>
                    <span className="text-charcoal-900 group-hover:translate-x-0.5 transition">&rarr;</span>
                  </div>
                </div>
              );
            })}
          </div>
        </section>

        {/* Real Nearby Approved Mechanics Preview */}
        {nearbyMechanics.length > 0 && (
          <section className="pb-2">
            <div className="flex items-center justify-between mb-3">
              <h2 className="text-lg font-extrabold text-charcoal-900">Approved Mechanics Nearby</h2>
              <button onClick={() => navigate('/discover')} className="text-xs font-bold text-amberbrand-600">
                View Map &rarr;
              </button>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
              {nearbyMechanics.slice(0, 3).map((m) => (
                <div key={m.id} className="bg-white rounded-3xl p-4 shadow-card border border-gray-100">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <div className="font-extrabold text-charcoal-900">{m.workshop_name}</div>
                      <div className="text-xs text-charcoal-600 mt-0.5">{m.address}</div>
                    </div>
                    <span
                      className={`px-2.5 py-0.5 rounded-full text-[11px] font-bold ${
                        m.availability?.is_online && m.availability?.is_available
                          ? 'bg-emerald-50 text-emerald-700'
                          : 'bg-gray-100 text-gray-600'
                      }`}
                    >
                      {m.availability?.is_online ? 'Online' : 'Offline'}
                    </span>
                  </div>
                  <div className="flex items-center justify-between mt-3 text-xs font-semibold text-charcoal-600">
                    <span>{m.distance_km} km • ~{m.eta_minutes} min</span>
                    <span className="inline-flex items-center gap-1">
                      <Star className="w-3.5 h-3.5 fill-amberbrand-400 text-amberbrand-400" />
                      {m.avg_rating || 'New'}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </section>
        )}
      </div>
    </AppShell>
  );
}
