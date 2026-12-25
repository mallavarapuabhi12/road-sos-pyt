import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Bike,
  Car,
  CheckCircle2,
  CreditCard,
  LogOut,
  MessageSquare,
  Plus,
  Shield,
  Trash2,
  Users,
} from 'lucide-react';
import { AppShell } from '../components/AppShell';
import { useAuth } from '../context/AuthContext';
import { useI18n } from '../context/I18nContext';
import { useToast } from '../context/ToastContext';
import { apiRequest } from '../lib/api';

export default function ProfilePage() {
  const { user, logout, refreshMe } = useAuth();
  const { t, lang, setLang } = useI18n();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [profile, setProfile] = useState({ full_name: '', phone: '', city: '', state: '', address: '' });
  const [vehicles, setVehicles] = useState([]);
  const [newVehicle, setNewVehicle] = useState({
    manufacturer: '',
    model: '',
    registration_number: '',
    vehicle_type: 'car',
    fuel_type: 'petrol',
    description: '',
  });
  const [feedback, setFeedback] = useState({ category: 'general', subject: '', message: '' });

  useEffect(() => {
    if (!user) return;
    apiRequest('/api/v1/users/profile')
      .then((res) => {
        setProfile({
          full_name: res.profile?.full_name || '',
          phone: res.phone || '',
          city: res.profile?.city || '',
          state: res.profile?.state || '',
          address: res.profile?.address || '',
        });
      })
      .catch(() => {});
    apiRequest('/api/v1/vehicles').then((v) => setVehicles(v || [])).catch(() => {});
  }, [user]);

  if (!user) {
    return (
      <AppShell>
        <div className="max-w-md mx-auto bg-white rounded-4xl p-8 shadow-soft text-center mt-8">
          <h2 className="text-xl font-extrabold">Your ROAD SOS Profile</h2>
          <p className="text-sm text-charcoal-600 mt-2">Sign in to manage vehicles, emergency contacts, language &amp; payments.</p>
          <button
            onClick={() => navigate('/auth?next=/profile')}
            className="mt-5 px-7 py-3 rounded-full bg-amberbrand-400 text-charcoal-900 font-bold"
          >
            {t('login')}
          </button>
        </div>
      </AppShell>
    );
  }

  const saveProfile = async (e) => {
    e.preventDefault();
    try {
      await apiRequest('/api/v1/users/profile', {
        method: 'PUT',
        body: JSON.stringify(profile),
      });
      await refreshMe();
      showToast('Profile saved.', 'success');
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  const addVehicle = async (e) => {
    e.preventDefault();
    try {
      const v = await apiRequest('/api/v1/vehicles', {
        method: 'POST',
        body: JSON.stringify(newVehicle),
      });
      setVehicles((prev) => [v, ...prev]);
      setNewVehicle({ manufacturer: '', model: '', registration_number: '', vehicle_type: 'car', fuel_type: 'petrol', description: '' });
      showToast('Vehicle added.', 'success');
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  const deleteVehicle = async (id) => {
    if (!window.confirm('Delete this vehicle?')) return;
    try {
      await apiRequest(`/api/v1/vehicles/${id}`, { method: 'DELETE' });
      setVehicles((prev) => prev.filter((v) => v.id !== id));
      showToast('Vehicle removed.', 'info');
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  const sendFeedback = async (e) => {
    e.preventDefault();
    try {
      await apiRequest('/api/v1/feedback', {
        method: 'POST',
        body: JSON.stringify(feedback),
      });
      setFeedback({ category: 'general', subject: '', message: '' });
      showToast('Feedback submitted. Thank you!', 'success');
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  const changeLanguage = async (next) => {
    setLang(next);
    apiRequest('/api/v1/users/preferences', {
      method: 'PUT',
      body: JSON.stringify({ language: next }),
    }).catch(() => {});
  };

  return (
    <AppShell>
      <div className="max-w-4xl mx-auto space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl sm:text-3xl font-extrabold text-charcoal-900">{user.full_name}</h1>
            <p className="text-xs sm:text-sm text-charcoal-600 flex items-center gap-2 mt-0.5">
              <span>{user.email}</span>
              <span className="px-2 py-0.5 rounded-full bg-amberbrand-100 text-charcoal-900 font-bold uppercase text-[10px]">
                {user.admin_role || user.role}
              </span>
              {user.is_email_verified && <CheckCircle2 className="w-4 h-4 text-emerald-600" />}
            </p>
          </div>
          <button
            onClick={async () => {
              await logout();
              navigate('/');
            }}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-full bg-white shadow-card text-xs font-extrabold text-sos-600"
          >
            <LogOut className="w-4 h-4" />
            {t('logout')}
          </button>
        </div>

        {/* Quick Navigation Shortcuts */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          {[
            { label: t('contacts'), icon: Users, to: '/contacts' },
            { label: t('payments'), icon: CreditCard, to: '/payments' },
            { label: t('notifications'), icon: MessageSquare, to: '/notifications' },
            {
              label: user.role === 'admin' ? t('adminPortal') : user.role === 'mechanic' ? t('mechanicPortal') : 'Emergency SOS',
              icon: Shield,
              to: user.role === 'admin' ? '/admin' : user.role === 'mechanic' ? '/mechanic' : '/sos',
            },
          ].map(({ label, icon: Icon, to }) => (
            <button
              key={to}
              onClick={() => navigate(to)}
              className="bg-white rounded-3xl p-4 shadow-card hover:shadow-soft transition text-left flex flex-col gap-2 border border-gray-100"
            >
              <div className="w-10 h-10 rounded-2xl bg-amberbrand-50 text-amberbrand-600 flex items-center justify-center">
                <Icon className="w-5 h-5" />
              </div>
              <span className="text-xs font-extrabold text-charcoal-900">{label}</span>
            </button>
          ))}
        </div>

        {/* Language Selector */}
        <div className="bg-white rounded-3xl p-5 shadow-card border border-gray-100 flex flex-wrap items-center justify-between gap-3">
          <div className="text-sm font-extrabold text-charcoal-900">Preferred Language</div>
          <div className="flex gap-2">
            {[
              { code: 'en', label: 'English' },
              { code: 'te', label: 'తెలుగు' },
              { code: 'ta', label: 'தமிழ்' },
            ].map((l) => (
              <button
                key={l.code}
                onClick={() => changeLanguage(l.code)}
                className={`px-4 py-2 rounded-full text-xs font-extrabold transition ${
                  lang === l.code ? 'bg-amberbrand-400 text-charcoal-900' : 'bg-canvas text-charcoal-600'
                }`}
              >
                {l.label}
              </button>
            ))}
          </div>
        </div>

        {/* Profile Form */}
        <form onSubmit={saveProfile} className="bg-white rounded-3xl p-5 shadow-card border border-gray-100 space-y-3">
          <h2 className="text-sm font-extrabold text-charcoal-900">Account Details</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <input
              value={profile.full_name}
              onChange={(e) => setProfile({ ...profile, full_name: e.target.value })}
              placeholder={t('fullName')}
              className="bg-canvas rounded-2xl px-4 py-2.5 text-sm font-medium"
            />
            <input
              value={profile.phone}
              onChange={(e) => setProfile({ ...profile, phone: e.target.value })}
              placeholder={t('phone')}
              className="bg-canvas rounded-2xl px-4 py-2.5 text-sm font-medium"
            />
            <input
              value={profile.city}
              onChange={(e) => setProfile({ ...profile, city: e.target.value })}
              placeholder="City"
              className="bg-canvas rounded-2xl px-4 py-2.5 text-sm font-medium"
            />
            <input
              value={profile.state}
              onChange={(e) => setProfile({ ...profile, state: e.target.value })}
              placeholder="State"
              className="bg-canvas rounded-2xl px-4 py-2.5 text-sm font-medium"
            />
          </div>
          <button type="submit" className="px-6 py-2.5 rounded-full bg-charcoal-900 text-white text-xs font-extrabold">
            {t('save')} Profile
          </button>
        </form>

        {/* Vehicles CRUD */}
        <div className="bg-white rounded-3xl p-5 shadow-card border border-gray-100 space-y-4">
          <h2 className="text-sm font-extrabold text-charcoal-900">{t('vehicles')}</h2>
          <form onSubmit={addVehicle} className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
            <input
              required
              value={newVehicle.manufacturer}
              onChange={(e) => setNewVehicle({ ...newVehicle, manufacturer: e.target.value })}
              placeholder="Manufacturer (e.g., Hyundai)"
              className="bg-canvas rounded-2xl px-3.5 py-2.5 text-xs font-medium"
            />
            <input
              required
              value={newVehicle.model}
              onChange={(e) => setNewVehicle({ ...newVehicle, model: e.target.value })}
              placeholder="Model (e.g., i20)"
              className="bg-canvas rounded-2xl px-3.5 py-2.5 text-xs font-medium"
            />
            <input
              required
              value={newVehicle.registration_number}
              onChange={(e) => setNewVehicle({ ...newVehicle, registration_number: e.target.value })}
              placeholder="Reg. No (TS09AB1234)"
              className="bg-canvas rounded-2xl px-3.5 py-2.5 text-xs font-medium uppercase"
            />
            <select
              value={newVehicle.vehicle_type}
              onChange={(e) => setNewVehicle({ ...newVehicle, vehicle_type: e.target.value })}
              className="bg-canvas rounded-2xl px-3.5 py-2.5 text-xs font-semibold"
            >
              <option value="car">Car</option>
              <option value="bike">Bike</option>
            </select>
            <select
              value={newVehicle.fuel_type}
              onChange={(e) => setNewVehicle({ ...newVehicle, fuel_type: e.target.value })}
              className="bg-canvas rounded-2xl px-3.5 py-2.5 text-xs font-semibold"
            >
              <option value="petrol">Petrol</option>
              <option value="diesel">Diesel</option>
              <option value="electric">Electric</option>
              <option value="cng">CNG</option>
              <option value="hybrid">Hybrid</option>
            </select>
            <button
              type="submit"
              className="inline-flex items-center justify-center gap-1.5 rounded-full bg-amberbrand-400 text-charcoal-900 font-extrabold text-xs py-2.5"
            >
              <Plus className="w-4 h-4" /> Add Vehicle
            </button>
          </form>

          <div className="space-y-2">
            {vehicles.length === 0 ? (
              <div className="text-xs text-charcoal-600 text-center py-3">No vehicles added yet.</div>
            ) : (
              vehicles.map((v) => (
                <div key={v.id} className="flex items-center justify-between gap-3 p-3.5 rounded-2xl bg-canvas">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-xl bg-white flex items-center justify-center">
                      {v.vehicle_type === 'bike' ? <Bike className="w-5 h-5" /> : <Car className="w-5 h-5" />}
                    </div>
                    <div>
                      <div className="font-extrabold text-sm text-charcoal-900">
                        {v.manufacturer} {v.model}
                      </div>
                      <div className="text-xs text-charcoal-600">
                        {v.registration_number} • {v.fuel_type}
                      </div>
                    </div>
                  </div>
                  <button onClick={() => deleteVehicle(v.id)} className="p-2 text-sos-600 hover:bg-sos-50 rounded-full">
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Feedback Form */}
        <form onSubmit={sendFeedback} className="bg-white rounded-3xl p-5 shadow-card border border-gray-100 space-y-3">
          <h2 className="text-sm font-extrabold text-charcoal-900">{t('feedback')}</h2>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
            <select
              value={feedback.category}
              onChange={(e) => setFeedback({ ...feedback, category: e.target.value })}
              className="bg-canvas rounded-2xl px-3.5 py-2.5 text-xs font-semibold"
            >
              <option value="general">General</option>
              <option value="service">Service Quality</option>
              <option value="safety">Safety</option>
              <option value="payment">Payment</option>
              <option value="app_bug">App Issue</option>
            </select>
            <input
              required
              value={feedback.subject}
              onChange={(e) => setFeedback({ ...feedback, subject: e.target.value })}
              placeholder="Subject"
              className="sm:col-span-2 bg-canvas rounded-2xl px-3.5 py-2.5 text-xs font-medium"
            />
          </div>
          <textarea
            required
            rows={2}
            value={feedback.message}
            onChange={(e) => setFeedback({ ...feedback, message: e.target.value })}
            placeholder="Write your feedback…"
            className="w-full bg-canvas rounded-2xl px-3.5 py-2.5 text-xs font-medium"
          />
          <button type="submit" className="px-6 py-2.5 rounded-full bg-charcoal-900 text-white text-xs font-extrabold">
            Submit Feedback
          </button>
        </form>
      </div>
    </AppShell>
  );
}
