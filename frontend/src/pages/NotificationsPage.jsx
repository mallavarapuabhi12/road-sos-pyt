import { useEffect, useState } from 'react';
import { Bell, Check } from 'lucide-react';
import { AppShell } from '../components/AppShell';
import { useI18n } from '../context/I18nContext';
import { apiRequest } from '../lib/api';

export default function NotificationsPage() {
  const { t } = useI18n();
  const [items, setItems] = useState([]);

  const load = () => {
    apiRequest('/api/v1/notifications').then((r) => setItems(r || [])).catch(() => {});
  };

  useEffect(load, []);

  const markRead = async (id) => {
    await apiRequest(`/api/v1/notifications/${id}/read`, { method: 'PUT' });
    setItems((prev) => prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)));
  };

  return (
    <AppShell>
      <div className="max-w-3xl mx-auto space-y-4">
        <h1 className="text-2xl font-extrabold text-charcoal-900">{t('notifications')}</h1>
        {items.length === 0 ? (
          <div className="bg-white rounded-3xl p-8 text-center text-sm text-charcoal-600 shadow-card">
            <Bell className="w-8 h-8 text-gray-400 mx-auto mb-2" />
            No notifications yet.
          </div>
        ) : (
          items.map((n) => (
            <div
              key={n.id}
              className={`bg-white rounded-3xl p-4 shadow-card border flex items-start justify-between gap-3 ${
                n.is_read ? 'border-gray-100 opacity-85' : 'border-amberbrand-300'
              }`}
            >
              <div className="space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-extrabold text-sm text-charcoal-900">{n.subject || n.channel}</span>
                  <span className="px-2 py-0.5 rounded-full bg-canvas text-[10px] font-bold uppercase text-charcoal-600">
                    {n.channel}: {n.delivery_status}
                  </span>
                </div>
                <p className="text-xs text-charcoal-600">{n.body}</p>
                {n.error_detail && <p className="text-[11px] text-sos-600">{n.error_detail}</p>}
                <div className="text-[11px] text-gray-400">{new Date(n.created_at).toLocaleString()}</div>
              </div>
              {!n.is_read && (
                <button
                  onClick={() => markRead(n.id)}
                  className="p-2 rounded-full bg-amberbrand-50 text-amberbrand-600 shrink-0"
                  title="Mark read"
                >
                  <Check className="w-4 h-4" />
                </button>
              )}
            </div>
          ))
        )}
      </div>
    </AppShell>
  );
}
