import { Link, useNavigate } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowRight,
  Clock,
  Globe2,
  MapPin,
  Radar,
  ShieldAlert,
  ShieldCheck,
  WifiOff,
  Wrench,
} from 'lucide-react';
import { useI18n } from '../context/I18nContext';

export default function LandingPage() {
  const { t, lang, setLang } = useI18n();
  const navigate = useNavigate();

  const features = [
    {
      icon: Radar,
      title: 'Smart Sequential Dispatch',
      desc: 'Finds the nearest approved mechanic, manages timeouts, and expands search radius automatically.',
    },
    {
      icon: MapPin,
      title: 'Live GPS & Map Tracking',
      desc: 'Real-time WebSocket status updates, interactive OpenStreetMap view, and radar ETA monitor.',
    },
    {
      icon: WifiOff,
      title: 'Offline-First Emergency SOS',
      desc: 'Saves SOS alerts locally via IndexedDB when offline and syncs automatically once back online.',
    },
    {
      icon: ShieldCheck,
      title: 'Verified Workshops Only',
      desc: 'Every mechanic passes phone, email, and administrator approval before receiving customer requests.',
    },
    {
      icon: Clock,
      title: '9-Step Request Lifecycle',
      desc: 'Track every stage from Created → Searching → Assigned → On the Way → Arrived → Completed.',
    },
    {
      icon: Globe2,
      title: 'Multilingual Experience',
      desc: 'Full roadside assistance interface in English, Telugu (తెలుగు), and Tamil (தமிழ்).',
    },
  ];

  return (
    <div className="min-h-screen bg-canvas text-charcoal-900 flex flex-col">
      {/* Public Landing Header (Distinct from Dashboard) */}
      <header className="sticky top-0 z-40 bg-white/85 backdrop-blur-md border-b border-gray-200/70">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-3">
          <Link to="/" className="flex items-center gap-2.5 shrink-0">
            <div className="w-9 h-9 rounded-full bg-amberbrand-400 flex items-center justify-center shadow-sm">
              <ShieldAlert className="w-5 h-5 text-charcoal-900" />
            </div>
            <div className="leading-tight">
              <div className="font-extrabold text-base tracking-tight text-charcoal-900">{t('appName')}</div>
              <div className="text-[11px] font-medium text-charcoal-600 hidden sm:block">{t('tagline')}</div>
            </div>
          </Link>

          <div className="flex items-center gap-2">
            <div className="hidden sm:flex items-center bg-canvas rounded-full p-1 text-xs font-bold">
              {['en', 'te', 'ta'].map((code) => (
                <button
                  key={code}
                  onClick={() => setLang(code)}
                  className={`px-2.5 py-1 rounded-full transition uppercase ${
                    lang === code ? 'bg-amberbrand-400 text-charcoal-900' : 'text-charcoal-600 hover:text-charcoal-900'
                  }`}
                >
                  {code}
                </button>
              ))}
            </div>

            <button
              onClick={() => navigate('/auth?mode=login')}
              className="px-4 py-2 rounded-full bg-canvas hover:bg-gray-200 text-charcoal-900 text-xs sm:text-sm font-bold transition"
            >
              {t('login')}
            </button>
            <button
              onClick={() => navigate('/auth?mode=register_user')}
              className="px-4 sm:px-5 py-2 rounded-full bg-charcoal-900 hover:bg-charcoal-800 text-white text-xs sm:text-sm font-bold shadow-sm transition"
            >
              Get Started
            </button>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <main className="flex-1 max-w-7xl mx-auto w-full px-4 sm:px-6 py-10 sm:py-16 space-y-16">
        <section className="grid grid-cols-1 lg:grid-cols-12 gap-8 lg:gap-10 items-center">
          <div className="lg:col-span-6 space-y-6">
            <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-amberbrand-100 text-charcoal-900 text-xs font-extrabold">
              <span className="w-2 h-2 rounded-full bg-amberbrand-500" />
              24/7 Smart Roadside Assistance Platform
            </div>

            <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight leading-[1.08] text-charcoal-900">
              Stranded on the road?{' '}
              <span className="text-amberbrand-500">Help arrives</span> fast.
            </h1>

            <p className="text-base sm:text-lg text-charcoal-600 max-w-xl leading-relaxed">
              Instant mechanic dispatch, live GPS &amp; radar tracking, towing, emergency fuel delivery, and
              offline-first SOS alerts powered by a secure Python FastAPI backend.
            </p>

            <div className="flex flex-wrap items-center gap-3 pt-1">
              <button
                onClick={() => navigate('/auth?mode=register_user')}
                className="inline-flex items-center gap-2 px-7 py-4 rounded-full bg-amberbrand-400 hover:bg-amberbrand-500 text-charcoal-900 font-extrabold text-sm sm:text-base shadow-soft transition active:scale-95"
              >
                <span>Get Started Free</span>
                <ArrowRight className="w-4 h-4" />
              </button>
              <button
                onClick={() => navigate('/auth?mode=login')}
                className="px-7 py-4 rounded-full bg-charcoal-900 hover:bg-charcoal-800 text-white font-bold text-sm sm:text-base shadow-card transition active:scale-95"
              >
                {t('login')} to Dashboard
              </button>
              <button
                onClick={() => navigate('/discover')}
                className="inline-flex items-center gap-1.5 px-5 py-4 rounded-full bg-white hover:bg-gray-50 text-charcoal-900 font-bold text-sm shadow-card transition"
              >
                <MapPin className="w-4 h-4 text-amberbrand-500" />
                <span>Nearby Mechanics</span>
              </button>
            </div>

            <div className="flex flex-wrap items-center gap-5 pt-2 text-xs font-bold text-charcoal-600">
              <span>✓ Drivers &amp; Bikes</span>
              <span>✓ Verified Mechanics</span>
              <span>✓ EN / తెలుగు / தமிழ்</span>
              <span className="text-sos-600 inline-flex items-center gap-1">
                <AlertTriangle className="w-3.5 h-3.5" /> Offline SOS Ready
              </span>
            </div>
          </div>

          {/* Signature Golden Showcase Card */}
          <div className="lg:col-span-6">
            <div className="bg-amberbrand-400 rounded-4xl p-6 sm:p-8 shadow-soft relative overflow-hidden">
              <div className="flex items-start justify-between gap-4 relative z-10">
                <div>
                  <span className="inline-block px-3 py-1 rounded-full bg-white/75 text-charcoal-900 text-xs font-extrabold">
                    Instant Dispatch
                  </span>
                  <h2 className="text-2xl sm:text-3xl font-extrabold text-charcoal-900 mt-3">
                    Battery, Tyre, Towing &amp; Fuel
                  </h2>
                  <p className="text-sm font-medium text-charcoal-900/80 mt-1 max-w-sm">
                    Real-time mechanic assignment sorted by distance with live status updates.
                  </p>
                </div>
                <button
                  onClick={() => navigate('/sos')}
                  className="sos-pulse w-12 h-12 rounded-full bg-sos-600 hover:bg-sos-700 text-white shadow-sos flex items-center justify-center shrink-0 transition"
                  title="Emergency SOS"
                  aria-label="Emergency SOS"
                >
                  <AlertTriangle className="w-5 h-5" />
                </button>
              </div>

              <div className="mt-6 relative">
                <img
                  src="/assets/hero-sedan.jpg"
                  alt="ROAD SOS Roadside Assistance Vehicle"
                  className="w-full h-56 sm:h-64 object-cover object-center rounded-3xl mix-blend-multiply opacity-95"
                />
              </div>

              <div className="grid grid-cols-3 gap-2.5 mt-5">
                <div className="bg-white/85 backdrop-blur-sm rounded-2xl p-3 text-center">
                  <div className="text-lg font-extrabold text-charcoal-900">9</div>
                  <div className="text-[11px] font-bold text-charcoal-600">Service Types</div>
                </div>
                <div className="bg-white/85 backdrop-blur-sm rounded-2xl p-3 text-center">
                  <div className="text-lg font-extrabold text-charcoal-900">24/7</div>
                  <div className="text-[11px] font-bold text-charcoal-600">Emergency SOS</div>
                </div>
                <div className="bg-white/85 backdrop-blur-sm rounded-2xl p-3 text-center">
                  <div className="text-lg font-extrabold text-charcoal-900">Live</div>
                  <div className="text-[11px] font-bold text-charcoal-600">GPS &amp; Map</div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* Features Grid */}
        <section className="space-y-6">
          <div className="text-center max-w-2xl mx-auto">
            <h2 className="text-2xl sm:text-3xl font-extrabold text-charcoal-900">
              Built for real emergencies, not just demos
            </h2>
            <p className="text-sm sm:text-base text-charcoal-600 mt-2">
              Every dashboard, request, tracking update, and SOS alert runs on live PostgreSQL data.
            </p>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
            {features.map(({ icon: Icon, title, desc }) => (
              <div key={title} className="bg-white rounded-3xl p-6 shadow-card border border-gray-100 space-y-3">
                <div className="w-12 h-12 rounded-2xl bg-amberbrand-50 text-amberbrand-600 flex items-center justify-center">
                  <Icon className="w-6 h-6" />
                </div>
                <h3 className="font-extrabold text-base text-charcoal-900">{title}</h3>
                <p className="text-sm text-charcoal-600 leading-relaxed">{desc}</p>
              </div>
            ))}
          </div>
        </section>

        {/* 3 Role Portals Section */}
        <section className="grid grid-cols-1 md:grid-cols-3 gap-5">
          <div className="bg-white rounded-4xl p-6 shadow-card border border-gray-100 flex flex-col justify-between">
            <div>
              <span className="px-3 py-1 rounded-full bg-amberbrand-50 text-amberbrand-600 text-xs font-extrabold">
                Drivers
              </span>
              <h3 className="text-xl font-extrabold text-charcoal-900 mt-3">Request &amp; Track Help</h3>
              <p className="text-sm text-charcoal-600 mt-1.5">
                Manage cars &amp; bikes, request towing or fuel, trigger SOS, add emergency contacts, and track mechanics live.
              </p>
            </div>
            <button
              onClick={() => navigate('/auth?mode=register_user')}
              className="mt-5 w-full py-3 rounded-full bg-amberbrand-400 hover:bg-amberbrand-500 text-charcoal-900 text-sm font-extrabold transition"
            >
              Driver Sign Up
            </button>
          </div>

          <div className="bg-charcoal-900 text-white rounded-4xl p-6 shadow-soft flex flex-col justify-between">
            <div>
              <span className="px-3 py-1 rounded-full bg-amberbrand-400 text-charcoal-900 text-xs font-extrabold">
                Workshops
              </span>
              <h3 className="text-xl font-extrabold mt-3 flex items-center gap-2">
                <Wrench className="w-5 h-5 text-amberbrand-400" />
                Join as a Mechanic
              </h3>
              <p className="text-sm text-gray-300 mt-1.5">
                Register your workshop, get verified by admins, go online, accept nearby requests, and share live GPS pings.
              </p>
            </div>
            <button
              onClick={() => navigate('/auth?mode=register_mechanic')}
              className="mt-5 w-full py-3 rounded-full bg-white hover:bg-gray-100 text-charcoal-900 text-sm font-extrabold transition"
            >
              Register Workshop
            </button>
          </div>

          <div className="bg-white rounded-4xl p-6 shadow-card border border-gray-100 flex flex-col justify-between">
            <div>
              <span className="px-3 py-1 rounded-full bg-canvas text-charcoal-900 text-xs font-extrabold">
                Operations
              </span>
              <h3 className="text-xl font-extrabold text-charcoal-900 mt-3">Administrator Console</h3>
              <p className="text-sm text-charcoal-600 mt-1.5">
                Verify mechanics, monitor requests &amp; active SOS events, inspect notification logs, payments, and audit trails.
              </p>
            </div>
            <button
              onClick={() => navigate('/auth?mode=login&role=admin')}
              className="mt-5 w-full py-3 rounded-full bg-canvas hover:bg-gray-200 text-charcoal-900 text-sm font-extrabold transition"
            >
              Admin Sign In
            </button>
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="border-t border-gray-200/70 bg-white">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-6 flex flex-col sm:flex-row items-center justify-between gap-3 text-xs font-semibold text-charcoal-600">
          <div className="flex items-center gap-2">
            <ShieldAlert className="w-4 h-4 text-amberbrand-500" />
            <span>ROAD SOS – Smart Roadside Assistance System</span>
          </div>
          <div className="flex items-center gap-4">
            <Link to="/discover" className="hover:text-charcoal-900">Nearby Mechanics</Link>
            <Link to="/sos" className="text-sos-600 hover:text-sos-700">Emergency SOS</Link>
            <Link to="/auth?mode=login" className="hover:text-charcoal-900">{t('login')}</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
