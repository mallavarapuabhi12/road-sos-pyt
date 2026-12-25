import { useEffect, useState } from 'react';
import { CreditCard, Receipt } from 'lucide-react';
import { AppShell } from '../components/AppShell';
import { useI18n } from '../context/I18nContext';
import { apiRequest } from '../lib/api';

export default function PaymentsPage() {
  const { t } = useI18n();
  const [config, setConfig] = useState(null);
  const [payments, setPayments] = useState([]);

  useEffect(() => {
    apiRequest('/api/v1/payments/config').then(setConfig).catch(() => {});
    apiRequest('/api/v1/payments').then((r) => setPayments(r || [])).catch(() => {});
  }, []);

  return (
    <AppShell>
      <div className="max-w-3xl mx-auto space-y-5">
        <h1 className="text-2xl font-extrabold text-charcoal-900">{t('payments')}</h1>

        {config && (
          <div className="bg-white rounded-3xl p-4 shadow-card border border-gray-100 flex items-center justify-between gap-3 text-xs font-semibold">
            <span className="inline-flex items-center gap-2 text-charcoal-900">
              <CreditCard className="w-4 h-4 text-amberbrand-500" />
              Online Payments (Razorpay): {config.razorpay_enabled ? 'Enabled' : 'Not configured on server yet (Cash active)'}
            </span>
          </div>
        )}

        <div className="space-y-3">
          {payments.length === 0 ? (
            <div className="bg-white rounded-3xl p-8 text-center text-sm text-charcoal-600 shadow-card">
              No payment receipts recorded yet.
            </div>
          ) : (
            payments.map((p) => (
              <div key={p.id} className="bg-white rounded-3xl p-5 shadow-card border border-gray-100 space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <span className="inline-flex items-center gap-2 font-extrabold text-sm text-charcoal-900">
                    <Receipt className="w-4 h-4 text-amberbrand-500" />
                    {p.receipt_number}
                  </span>
                  <span
                    className={`px-2.5 py-0.5 rounded-full text-[11px] font-extrabold uppercase ${
                      p.status === 'paid' || p.status === 'cash_confirmed'
                        ? 'bg-emerald-50 text-emerald-700'
                        : 'bg-amberbrand-100 text-charcoal-900'
                    }`}
                  >
                    {p.status}
                  </span>
                </div>
                <div className="flex items-center justify-between text-sm">
                  <span className="text-charcoal-600">
                    {p.request_code} • {p.payment_method.toUpperCase()}
                  </span>
                  <span className="font-extrabold text-charcoal-900">₹{p.amount.toFixed(2)}</span>
                </div>
                <div className="text-[11px] text-gray-400">
                  Created: {p.created_at ? new Date(p.created_at).toLocaleString() : ''}
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </AppShell>
  );
}
