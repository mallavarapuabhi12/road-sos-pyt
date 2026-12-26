import { useEffect, useState } from 'react';
import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom';
import {
  AlertTriangle,
  Bell,
  Compass,
  Home,
  LayoutDashboard,
  LogOut,
  MapPin,
  Radar,
  ShieldAlert,
  User as UserIcon,
  WifiOff,
  Wrench,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useI18n } from '../context/I18nContext';
import { useToast } from '../context/ToastContext';
import { apiRequest } from '../lib/api';

export function AppShell({ children, hideBottomNav = false }) {
  const { user, isOnline, syncingOffline, logout } = useAuth();
  const { t, lang, setLang } = useI18n();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const location = useLocation();
  const [unreadCount, setUnreadCount] = useState(0);

  useEffect(() => {
    if (!user) return;
    apiRequest('/api/v1/notifications')
      .then((rows) => {
        if (Array.isArray(rows)) setUnreadCount(rows.filter((n) => !n.is_read).length);
      })
      .catch(() => {});
  }, [user, location.pathname]);

  const homeRoute = user?.role === 'mechanic' ? '/mechanic' : user?.role === 'admin' ? '/admin' : user ? '/dashboard' : '/';

  const navItems = [
    { to: homeRoute, label: user ? 'Dashboard' : t('navHome'), icon: Home },
    { to: '/discover', label: t('navDiscover'), icon: Compass },
    { to: '/track', label: t('navTrack'), icon: Radar },
    {
      to: user?.role === 'mechanic' ? '/mechanic' : user?.role === 'admin' ? '/admin' : '/profile',
      label: user?.role === 'mechanic' ? t('mechanicPortal') : user?.role === 'admin' ? t('adminPortal') : t('navProfile'),
      icon: user?.role === 'mechanic' ? Wrench : user?.role === 'admin' ? LayoutDashboard : UserIcon,
    },
  ];

  const uniqueNav = navItems.filter((item, idx, arr) => arr.findIndex((x) => x.to === item.to) === idx);

  const handleLangChange = async (next) => {
    setLang(next);
    if (user) {
      apiRequest('/api/v1/users/preferences', {
        method: 'PUT',
        body: JSON.stringify({ language: next }),
      }).catch(() => {});
    }
  };

  const handleLogout = async () => {
    await logout();
    showToast('Signed out successfully.', 'info');
    navigate('/');
  };

  return (
    <div className="min-h-screen bg-canvas text-charcoal-900 flex flex-col">
      {(!isOnline || syncingOffline) && (
        <div
          className={`w-full px-4 py-2 text-xs font-semibold flex items-center justify-center gap-2 ${
            !isOnline ? 'bg-sos-600 text-white' : 'bg-amberbrand-400 text-charcoal-900'
          }`}
        >
          <WifiOff className="w-4 h-4 shrink-0" />
          <span>{!isOnline ? t('offlineBanner') : t('onlineSyncing')}</span>
        </div>
      )}

      {/* Desktop / Tablet Top Bar */}
      <header className="sticky top-0 z-40 bg-white/85 backdrop-blur-md border-b border-gray-200/60 hidden md:block">
        <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between gap-4">
          <Link to={homeRoute} className="flex items-center gap-2.5 shrink-0">
            <div className="w-9 h-9 rounded-full bg-amberbrand-400 flex items-center justify-center shadow-sm">
              <ShieldAlert className="w-5 h-5 text-charcoal-900" />
            </div>
            <div className="leading-tight">
              <div className="font-extrabold text-base tracking-tight text-charcoal-900">{t('appName')}</div>
              <div className="text-[11px] font-medium text-charcoal-600">{t('tagline')}</div>
            </div>
          </Link>

          <nav className="flex items-center gap-1.5 bg-canvas p-1.5 rounded-full">
            {uniqueNav.map(({ to, label, icon: Icon }) => (
              <NavLink
                key={to}
                to={to}
                end={to === '/' || to === '/dashboard'}
                className={({ isActive }) =>
                  `flex items-center gap-2 px-4 py-2 rounded-full text-sm font-semibold transition ${
                    isActive
                      ? 'bg-charcoal-900 text-white shadow-sm'
                      : 'text-charcoal-600 hover:text-charcoal-900 hover:bg-white'
                  }`
                }
              >
                <Icon className="w-4 h-4" />
                <span>{label}</span>
              </NavLink>
            ))}
          </nav>

          <div className="flex items-center gap-2">
            <div className="flex items-center bg-canvas rounded-full p-1 text-xs font-bold">
              {['en', 'te', 'ta'].map((code) => (
                <button
                  key={code}
                  onClick={() => handleLangChange(code)}
                  className={`px-2.5 py-1 rounded-full transition uppercase ${
                    lang === code ? 'bg-amberbrand-400 text-charcoal-900' : 'text-charcoal-600 hover:text-charcoal-900'
                  }`}
                >
                  {code}
                </button>
              ))}
            </div>

            <button
              onClick={() => navigate('/sos')}
              className="sos-pulse flex items-center gap-1.5 px-4 py-2 rounded-full bg-sos-600 hover:bg-sos-700 text-white text-sm font-bold shadow-sos transition"
            >
              <AlertTriangle className="w-4 h-4" />
              <span>SOS</span>
            </button>

            {user ? (
              <>
                <button
                  onClick={() => navigate('/notifications')}
                  className="relative w-10 h-10 rounded-full bg-canvas hover:bg-gray-200 flex items-center justify-center transition"
                  aria-label={t('notifications')}
                >
                  <Bell className="w-5 h-5 text-charcoal-900" />
                  {unreadCount > 0 && (
                    <span className="absolute top-1.5 right-1.5 w-2.5 h-2.5 rounded-full bg-sos-600 ring-2 ring-white" />
                  )}
                </button>
                <button
                  onClick={handleLogout}
                  className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-full bg-canvas hover:bg-sos-50 text-charcoal-900 hover:text-sos-600 text-xs font-extrabold transition"
                  title={t('logout')}
                >
                  <LogOut className="w-4 h-4" />
                  <span>{t('logout')}</span>
                </button>
              </>
            ) : (
              <Link
                to="/auth?mode=login"
                className="px-4 py-2 rounded-full bg-charcoal-900 text-white text-sm font-semibold hover:bg-charcoal-800 transition"
              >
                {t('login')}
              </Link>
            )}
          </div>
        </div>
      </header>

      <main className={`flex-1 w-full max-w-7xl mx-auto px-4 sm:px-6 pt-3 sm:pt-6 ${hideBottomNav ? 'pb-8' : 'pb-28 md:pb-10'}`}>
        {children}
      </main>

      {!hideBottomNav && (
        <div className="fixed bottom-4 inset-x-0 z-50 flex justify-center px-4 md:hidden pointer-events-none">
          <nav
            aria-label="Bottom navigation"
            className="pointer-events-auto bg-charcoal-900 rounded-full px-2.5 py-2 shadow-pill flex items-center gap-2.5"
          >
            {uniqueNav.map(({ to, label, icon: Icon }) => (
              <NavLink
                key={to}
                to={to}
                end={to === '/' || to === '/dashboard'}
                aria-label={label}
                className={({ isActive }) =>
                  `w-12 h-12 rounded-full flex items-center justify-center transition-transform active:scale-95 ${
                    isActive
                      ? 'bg-amberbrand-400 text-charcoal-900 shadow-sm'
                      : 'bg-white text-charcoal-900 hover:bg-gray-100'
                  }`
                }
              >
                <Icon className="w-5 h-5" />
              </NavLink>
            ))}
          </nav>
        </div>
      )}
    </div>
  );
}

export function MobileTopHeader({ city, onLocationClick, unreadCount = 0 }) {
  const { user, logout } = useAuth();
  const { lang, setLang, t } = useI18n();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const initials = (user?.full_name || 'R')
    .split(' ')
    .map((p) => p[0])
    .join('')
    .slice(0, 2)
    .toUpperCase();

  const handleLogout = async () => {
    await logout();
    showToast('Signed out successfully.', 'info');
    navigate('/');
  };

  return (
    <div className="flex items-center justify-between gap-2 py-2 md:hidden">
      <button
        onClick={() => navigate(user ? '/profile' : '/auth?mode=login')}
        className="w-10 h-10 rounded-full bg-charcoal-900 text-amberbrand-400 font-extrabold text-xs flex items-center justify-center shadow-card shrink-0"
        aria-label={t('navProfile')}
      >
        {initials}
      </button>

      <button
        onClick={onLocationClick}
        className="flex items-center gap-1 px-2.5 py-1.5 rounded-full bg-white shadow-card text-xs font-semibold text-charcoal-900 max-w-[138px] truncate"
      >
        <MapPin className="w-3.5 h-3.5 text-amberbrand-500 shrink-0" />
        <span className="truncate">{city || 'Set GPS'}</span>
      </button>

      <div className="flex items-center gap-1.5 shrink-0">
        <button
          onClick={() => setLang(lang === 'en' ? 'te' : lang === 'te' ? 'ta' : 'en')}
          className="h-10 px-2.5 rounded-full bg-white shadow-card text-[11px] font-extrabold uppercase text-charcoal-900"
          aria-label="Switch language"
        >
          {lang}
        </button>
        <button
          onClick={() => navigate('/notifications')}
          className="relative w-10 h-10 rounded-full bg-white shadow-card flex items-center justify-center"
          aria-label={t('notifications')}
        >
          <Bell className="w-4 h-4 text-charcoal-900" />
          {unreadCount > 0 && (
            <span className="absolute top-2 right-2 w-2 h-2 rounded-full bg-sos-600 ring-2 ring-white" />
          )}
        </button>
        {user && (
          <button
            onClick={handleLogout}
            className="w-10 h-10 rounded-full bg-white hover:bg-sos-50 shadow-card flex items-center justify-center text-sos-600"
            aria-label={t('logout')}
            title={t('logout')}
          >
            <LogOut className="w-4 h-4" />
          </button>
        )}
      </div>
    </div>
  );
}
