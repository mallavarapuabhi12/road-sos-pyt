import { useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { Crosshair, ShieldAlert, Wrench } from 'lucide-react';
import { AppShell } from '../components/AppShell';
import { useAuth } from '../context/AuthContext';
import { useI18n } from '../context/I18nContext';
import { useToast } from '../context/ToastContext';
import { apiRequest } from '../lib/api';
import { SERVICE_CATALOG } from '../lib/i18n';

export default function AuthPage() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const { login, registerUser, registerMechanic } = useAuth();
  const { t, lang } = useI18n();
  const { showToast } = useToast();

  const initialMode = ['login', 'register_user', 'register_mechanic', 'forgot'].includes(params.get('mode'))
    ? params.get('mode')
    : 'login';
  const initialRole = ['user', 'mechanic', 'admin'].includes(params.get('role'))
    ? params.get('role')
    : 'user';
  const [mode, setMode] = useState(initialMode); // login | register_user | register_mechanic | forgot
  const [loginRole, setLoginRole] = useState(initialRole);
  const [busy, setBusy] = useState(false);

  const [form, setForm] = useState({
    identifier: '',
    full_name: '',
    email: '',
    phone: '',
    password: '',
    workshop_name: '',
    address: '',
    city: '',
    experience_years: '3',
    latitude: '',
    longitude: '',
    services: ['battery_problem', 'tyre_puncture', 'engine_problem'],
  });
  const [devResetInfo, setDevResetInfo] = useState(null);

  const setField = (k, v) => setForm((prev) => ({ ...prev, [k]: v }));

  const toggleService = (key) => {
    setForm((prev) => ({
      ...prev,
      services: prev.services.includes(key)
        ? prev.services.filter((s) => s !== key)
        : [...prev.services, key],
    }));
  };

  const captureWorkshopGps = () => {
    if (!navigator.geolocation) {
      showToast('Browser GPS unavailable.', 'error');
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setField('latitude', String(Number(pos.coords.latitude.toFixed(6))));
        setField('longitude', String(Number(pos.coords.longitude.toFixed(6))));
        showToast('Workshop GPS captured.', 'success');
      },
      () => showToast('Permission denied. You can enter coordinates manually.', 'error'),
    );
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      const nextPath = params.get('next');
      if (mode === 'login') {
        const loggedUser = await login(form.identifier, form.password, loginRole);
        showToast(`Welcome back, ${loggedUser.full_name}!`, 'success');
        if (nextPath) navigate(nextPath);
        else if (loggedUser.role === 'mechanic') navigate('/mechanic');
        else if (loggedUser.role === 'admin') navigate('/admin');
        else navigate('/dashboard');
      } else if (mode === 'register_user') {
        await registerUser({
          full_name: form.full_name,
          email: form.email,
          phone: form.phone,
          password: form.password,
          language: lang,
        });
        showToast('Account created successfully!', 'success');
        navigate(nextPath || '/dashboard');
      } else if (mode === 'register_mechanic') {
        await registerMechanic({
          full_name: form.full_name,
          email: form.email,
          phone: form.phone,
          password: form.password,
          workshop_name: form.workshop_name,
          address: form.address,
          city: form.city || null,
          experience_years: Number(form.experience_years || 0),
          latitude: form.latitude !== '' ? Number(form.latitude) : null,
          longitude: form.longitude !== '' ? Number(form.longitude) : null,
          services: form.services.map((s) => ({
            service_type: s,
            base_price: SERVICE_CATALOG.find((x) => x.key === s)?.price || 399,
          })),
          language: lang,
        });
        showToast('Workshop registered! Pending administrator verification.', 'success');
        navigate('/mechanic');
      } else if (mode === 'forgot') {
        const res = await apiRequest('/api/v1/auth/forgot-password', {
          method: 'POST',
          body: JSON.stringify({ email: form.email }),
        });
        setDevResetInfo(res);
        showToast(res.message, 'info');
      }
    } catch (err) {
      showToast(err.message, 'error');
    } finally {
      setBusy(false);
    }
  };

  return (
    <AppShell hideBottomNav>
      <div className="max-w-lg mx-auto py-4 sm:py-8">
        <div className="flex flex-col items-center text-center mb-6">
          <div className="w-14 h-14 rounded-full bg-amberbrand-400 flex items-center justify-center shadow-soft mb-3">
            <ShieldAlert className="w-7 h-7 text-charcoal-900" />
          </div>
          <h1 className="text-2xl font-extrabold text-charcoal-900">{t('appName')}</h1>
          <p className="text-sm text-charcoal-600 mt-1">{t('tagline')}</p>
        </div>

        <div className="bg-white rounded-4xl p-6 shadow-soft border border-gray-100 space-y-5">
          {/* Mode Tabs */}
          <div className="grid grid-cols-3 gap-1.5 bg-canvas p-1.5 rounded-full text-xs font-extrabold">
            {[
              { id: 'login', label: t('login') },
              { id: 'register_user', label: 'Driver Sign Up' },
              { id: 'register_mechanic', label: 'Mechanic' },
            ].map((tab) => (
              <button
                key={tab.id}
                type="button"
                onClick={() => setMode(tab.id)}
                className={`py-2.5 rounded-full transition ${
                  mode === tab.id ? 'bg-charcoal-900 text-white shadow-sm' : 'text-charcoal-600'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>

          <form onSubmit={handleSubmit} className="space-y-3.5">
            {mode === 'login' && (
              <>
                <div className="grid grid-cols-3 gap-2">
                  {['user', 'mechanic', 'admin'].map((r) => (
                    <button
                      key={r}
                      type="button"
                      onClick={() => setLoginRole(r)}
                      className={`py-2 rounded-2xl text-xs font-bold capitalize border transition ${
                        loginRole === r
                          ? 'bg-amberbrand-50 border-amberbrand-400 text-charcoal-900'
                          : 'bg-canvas border-transparent text-charcoal-600'
                      }`}
                    >
                      {r === 'user' ? t('userRole') : r === 'mechanic' ? t('mechanicRole') : t('adminRole')}
                    </button>
                  ))}
                </div>
                <input
                  required
                  value={form.identifier}
                  onChange={(e) => setField('identifier', e.target.value)}
                  placeholder="Email or phone number"
                  className="w-full bg-canvas rounded-2xl px-4 py-3 text-sm font-medium focus:outline-none focus:ring-2 focus:ring-amberbrand-400"
                />
                <input
                  required
                  type="password"
                  value={form.password}
                  onChange={(e) => setField('password', e.target.value)}
                  placeholder={t('password')}
                  className="w-full bg-canvas rounded-2xl px-4 py-3 text-sm font-medium focus:outline-none focus:ring-2 focus:ring-amberbrand-400"
                />
                <div className="text-right">
                  <button
                    type="button"
                    onClick={() => setMode('forgot')}
                    className="text-xs font-bold text-amberbrand-600"
                  >
                    Forgot password?
                  </button>
                </div>
              </>
            )}

            {(mode === 'register_user' || mode === 'register_mechanic') && (
              <>
                <input
                  required
                  value={form.full_name}
                  onChange={(e) => setField('full_name', e.target.value)}
                  placeholder={t('fullName')}
                  className="w-full bg-canvas rounded-2xl px-4 py-3 text-sm font-medium focus:outline-none focus:ring-2 focus:ring-amberbrand-400"
                />
                <input
                  required
                  type="email"
                  value={form.email}
                  onChange={(e) => setField('email', e.target.value)}
                  placeholder={t('email')}
                  className="w-full bg-canvas rounded-2xl px-4 py-3 text-sm font-medium focus:outline-none focus:ring-2 focus:ring-amberbrand-400"
                />
                <input
                  required
                  value={form.phone}
                  onChange={(e) => setField('phone', e.target.value)}
                  placeholder="+91 Phone number"
                  className="w-full bg-canvas rounded-2xl px-4 py-3 text-sm font-medium focus:outline-none focus:ring-2 focus:ring-amberbrand-400"
                />
                <input
                  required
                  type="password"
                  minLength={8}
                  value={form.password}
                  onChange={(e) => setField('password', e.target.value)}
                  placeholder="Password (min 8 chars)"
                  className="w-full bg-canvas rounded-2xl px-4 py-3 text-sm font-medium focus:outline-none focus:ring-2 focus:ring-amberbrand-400"
                />
              </>
            )}

            {mode === 'register_mechanic' && (
              <div className="space-y-3 pt-2 border-t border-gray-100">
                <div className="flex items-center gap-2 text-xs font-extrabold text-charcoal-900">
                  <Wrench className="w-4 h-4 text-amberbrand-500" />
                  Workshop Details
                </div>
                <input
                  required
                  value={form.workshop_name}
                  onChange={(e) => setField('workshop_name', e.target.value)}
                  placeholder="Workshop Name"
                  className="w-full bg-canvas rounded-2xl px-4 py-3 text-sm font-medium focus:outline-none focus:ring-2 focus:ring-amberbrand-400"
                />
                <input
                  required
                  value={form.address}
                  onChange={(e) => setField('address', e.target.value)}
                  placeholder="Full Workshop Address"
                  className="w-full bg-canvas rounded-2xl px-4 py-3 text-sm font-medium focus:outline-none focus:ring-2 focus:ring-amberbrand-400"
                />
                <div className="grid grid-cols-2 gap-2.5">
                  <input
                    value={form.city}
                    onChange={(e) => setField('city', e.target.value)}
                    placeholder="City"
                    className="bg-canvas rounded-2xl px-4 py-2.5 text-sm font-medium"
                  />
                  <input
                    type="number"
                    min="0"
                    value={form.experience_years}
                    onChange={(e) => setField('experience_years', e.target.value)}
                    placeholder="Experience (yrs)"
                    className="bg-canvas rounded-2xl px-4 py-2.5 text-sm font-medium"
                  />
                </div>
                <div className="grid grid-cols-2 gap-2.5">
                  <input
                    type="number"
                    step="any"
                    value={form.latitude}
                    onChange={(e) => setField('latitude', e.target.value)}
                    placeholder="Latitude"
                    className="bg-canvas rounded-2xl px-3.5 py-2.5 text-xs font-medium"
                  />
                  <input
                    type="number"
                    step="any"
                    value={form.longitude}
                    onChange={(e) => setField('longitude', e.target.value)}
                    placeholder="Longitude"
                    className="bg-canvas rounded-2xl px-3.5 py-2.5 text-xs font-medium"
                  />
                </div>
                <button
                  type="button"
                  onClick={captureWorkshopGps}
                  className="inline-flex items-center gap-1.5 text-xs font-bold text-amberbrand-600"
                >
                  <Crosshair className="w-3.5 h-3.5" />
                  Capture Workshop GPS
                </button>
                <div className="flex flex-wrap gap-1.5">
                  {SERVICE_CATALOG.map((s) => (
                    <button
                      key={s.key}
                      type="button"
                      onClick={() => toggleService(s.key)}
                      className={`px-3 py-1 rounded-full text-[11px] font-bold transition ${
                        form.services.includes(s.key)
                          ? 'bg-amberbrand-400 text-charcoal-900'
                          : 'bg-canvas text-charcoal-600'
                      }`}
                    >
                      {t(`svc_${s.key}`)}
                    </button>
                  ))}
                </div>
                <p className="text-[11px] text-charcoal-600">
                  Public administrator registration is disabled for security. New workshops require admin approval before going online.
                </p>
              </div>
            )}

            {mode === 'forgot' && (
              <>
                <p className="text-xs text-charcoal-600">Enter your email address to generate a password reset token.</p>
                <input
                  required
                  type="email"
                  value={form.email}
                  onChange={(e) => setField('email', e.target.value)}
                  placeholder={t('email')}
                  className="w-full bg-canvas rounded-2xl px-4 py-3 text-sm font-medium focus:outline-none focus:ring-2 focus:ring-amberbrand-400"
                />
                {devResetInfo?.dev_reset_token && (
                  <div className="p-3 rounded-2xl bg-amberbrand-50 text-xs break-all">
                    Dev reset token (SMTP not configured): <strong>{devResetInfo.dev_reset_token}</strong>
                  </div>
                )}
              </>
            )}

            <button
              type="submit"
              disabled={busy}
              className="w-full py-3.5 rounded-full bg-amberbrand-400 hover:bg-amberbrand-500 text-charcoal-900 font-extrabold text-sm shadow-soft transition disabled:opacity-60"
            >
              {busy
                ? 'Please wait…'
                : mode === 'login'
                  ? t('login')
                  : mode === 'forgot'
                    ? 'Request Reset Link'
                    : t('register')}
            </button>
          </form>
        </div>
      </div>
    </AppShell>
  );
}
