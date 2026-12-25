import { useEffect, useState } from 'react';
import { Phone, Plus, Star, Trash2 } from 'lucide-react';
import { AppShell } from '../components/AppShell';
import { useI18n } from '../context/I18nContext';
import { useToast } from '../context/ToastContext';
import { apiRequest } from '../lib/api';

export default function ContactsPage() {
  const { t } = useI18n();
  const { showToast } = useToast();
  const [contacts, setContacts] = useState([]);
  const [form, setForm] = useState({
    name: '',
    relationship_label: '',
    phone: '',
    email: '',
    is_primary: false,
    notify_sms: true,
    notify_whatsapp: true,
    notify_email: false,
    consent_confirmed: false,
  });

  const load = () => {
    apiRequest('/api/v1/contacts').then((rows) => setContacts(rows || [])).catch(() => {});
  };

  useEffect(load, []);

  const addContact = async (e) => {
    e.preventDefault();
    try {
      await apiRequest('/api/v1/contacts', {
        method: 'POST',
        body: JSON.stringify({ ...form, email: form.email || null }),
      });
      setForm({
        name: '', relationship_label: '', phone: '', email: '',
        is_primary: false, notify_sms: true, notify_whatsapp: true, notify_email: false, consent_confirmed: false,
      });
      showToast('Emergency contact saved.', 'success');
      load();
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  const makePrimary = async (id) => {
    try {
      await apiRequest(`/api/v1/contacts/${id}/set-primary`, { method: 'POST' });
      load();
      showToast('Primary contact updated.', 'success');
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  const remove = async (id) => {
    if (!window.confirm('Remove this emergency contact?')) return;
    await apiRequest(`/api/v1/contacts/${id}`, { method: 'DELETE' });
    load();
  };

  return (
    <AppShell>
      <div className="max-w-3xl mx-auto space-y-5">
        <h1 className="text-2xl font-extrabold text-charcoal-900">{t('contacts')}</h1>

        <form onSubmit={addContact} className="bg-white rounded-3xl p-5 shadow-card border border-gray-100 space-y-3">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <input
              required
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              placeholder="Contact Name"
              className="bg-canvas rounded-2xl px-4 py-2.5 text-sm font-medium"
            />
            <input
              value={form.relationship_label}
              onChange={(e) => setForm({ ...form, relationship_label: e.target.value })}
              placeholder="Relationship (e.g., Family, Friend)"
              className="bg-canvas rounded-2xl px-4 py-2.5 text-sm font-medium"
            />
            <input
              required
              value={form.phone}
              onChange={(e) => setForm({ ...form, phone: e.target.value })}
              placeholder="+91 Phone number"
              className="bg-canvas rounded-2xl px-4 py-2.5 text-sm font-medium"
            />
            <input
              type="email"
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
              placeholder="Email (optional)"
              className="bg-canvas rounded-2xl px-4 py-2.5 text-sm font-medium"
            />
          </div>

          <div className="flex flex-wrap gap-4 text-xs font-semibold text-charcoal-600">
            <label className="inline-flex items-center gap-1.5">
              <input type="checkbox" checked={form.notify_sms} onChange={(e) => setForm({ ...form, notify_sms: e.target.checked })} />
              SMS Alert
            </label>
            <label className="inline-flex items-center gap-1.5">
              <input type="checkbox" checked={form.notify_whatsapp} onChange={(e) => setForm({ ...form, notify_whatsapp: e.target.checked })} />
              WhatsApp Alert
            </label>
            <label className="inline-flex items-center gap-1.5">
              <input type="checkbox" checked={form.notify_email} onChange={(e) => setForm({ ...form, notify_email: e.target.checked })} />
              Email Alert
            </label>
            <label className="inline-flex items-center gap-1.5">
              <input type="checkbox" checked={form.is_primary} onChange={(e) => setForm({ ...form, is_primary: e.target.checked })} />
              Set Primary
            </label>
          </div>

          <label className="flex items-start gap-2 text-xs font-medium text-charcoal-900 bg-amberbrand-50 p-3 rounded-2xl">
            <input
              type="checkbox"
              required
              checked={form.consent_confirmed}
              onChange={(e) => setForm({ ...form, consent_confirmed: e.target.checked })}
              className="mt-0.5"
            />
            <span>I confirm I have consent to store this contact&apos;s information and notify them during an emergency SOS.</span>
          </label>

          <button type="submit" className="inline-flex items-center gap-1.5 px-6 py-2.5 rounded-full bg-amberbrand-400 text-charcoal-900 text-xs font-extrabold">
            <Plus className="w-4 h-4" /> Add Emergency Contact
          </button>
        </form>

        <div className="space-y-3">
          {contacts.map((c) => (
            <div key={c.id} className="bg-white rounded-3xl p-4 shadow-card border border-gray-100 flex flex-wrap items-center justify-between gap-3">
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-extrabold text-sm text-charcoal-900">{c.name}</span>
                  {c.is_primary && (
                    <span className="px-2 py-0.5 rounded-full bg-amberbrand-400 text-charcoal-900 text-[10px] font-extrabold">
                      Primary
                    </span>
                  )}
                </div>
                <div className="text-xs text-charcoal-600 mt-0.5">
                  {c.relationship_label ? `${c.relationship_label} • ` : ''}{c.phone}
                </div>
              </div>
              <div className="flex items-center gap-2">
                <a
                  href={`tel:${c.phone}`}
                  className="inline-flex items-center gap-1 px-3.5 py-2 rounded-full bg-charcoal-900 text-white text-xs font-bold"
                >
                  <Phone className="w-3.5 h-3.5" /> Call
                </a>
                {!c.is_primary && (
                  <button
                    onClick={() => makePrimary(c.id)}
                    className="p-2 rounded-full bg-canvas text-amberbrand-600"
                    title="Set Primary"
                  >
                    <Star className="w-4 h-4" />
                  </button>
                )}
                <button onClick={() => remove(c.id)} className="p-2 rounded-full bg-sos-50 text-sos-600">
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>
    </AppShell>
  );
}
