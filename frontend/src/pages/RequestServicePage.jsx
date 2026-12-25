import { useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { Car, ChevronLeft, ChevronRight, Crosshair, MapPin, Wrench } from 'lucide-react';
import { AppShell } from '../components/AppShell';
import { LeafletMap } from '../components/LeafletMap';
import { useAuth } from '../context/AuthContext';
import { useI18n } from '../context/I18nContext';
import { useToast } from '../context/ToastContext';
import { apiRequest } from '../lib/api';
import { SERVICE_CATALOG } from '../lib/i18n';
import { getLastKnownLocation, saveLastKnownLocation } from '../lib/offlineSos';

export default function RequestServicePage() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const { t } = useI18n();
  const { showToast } = useToast();

  const initialIdx = Math.max(
    0,
    SERVICE_CATALOG.findIndex((s) => s.key === params.get('service')),
  );
  const [svcIndex, setSvcIndex] = useState(initialIdx);
  const selectedSvc = SERVICE_CATALOG[svcIndex];

  const [vehicles, setVehicles] = useState([]);
  const [vehicleId, setVehicleId] = useState('');
  const [description, setDescription] = useState('');
  const [locationAddress, setLocationAddress] = useState('');
  const [lat, setLat] = useState(() => getLastKnownLocation()?.latitude ?? '');
  const [lng, setLng] = useState(() => getLastKnownLocation()?.longitude ?? '');
  const [showMap, setShowMap] = useState(false);
  const [dropAddress, setDropAddress] = useState('');
  const [towDistKm, setTowDistKm] = useState('5');
  const [fuelType, setFuelType] = useState('petrol');
  const [fuelLitres, setFuelLitres] = useState('5');
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (!user) return;
    apiRequest('/api/v1/vehicles')
      .then((rows) => {
        setVehicles(rows || []);
        if (rows?.length) setVehicleId(rows[0].id);
      })
      .catch(() => {});
  }, [user]);

  const captureGps = () => {
    if (!navigator.geolocation) {
      showToast('Browser geolocation unavailable. Enter coordinates or pick on map.', 'error');
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const la = Number(pos.coords.latitude.toFixed(6));
        const ln = Number(pos.coords.longitude.toFixed(6));
        setLat(la);
        setLng(ln);
        saveLastKnownLocation({ latitude: la, longitude: ln, label: `${la.toFixed(3)}, ${ln.toFixed(3)}` });
        showToast('GPS location updated.', 'success');
      },
      () => showToast('Location permission denied. Pick a point on the map or enter manually.', 'error'),
      { enableHighAccuracy: true, timeout: 10000 },
    );
  };

  const extraCharge =
    selectedSvc.key === 'emergency_fuel_delivery'
      ? Number(fuelLitres || 0) * 105
      : selectedSvc.key === 'towing'
        ? Number(towDistKm || 0) * 35
        : 0;
  const totalEstimate = selectedSvc.price + extraCharge;

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!user) {
      navigate('/auth?next=/request');
      return;
    }
    if (lat === '' || lng === '') {
      showToast('Please capture your GPS location or tap on the map first.', 'error');
      return;
    }
    setSubmitting(true);
    try {
      const payload = {
        vehicle_id: vehicleId || null,
        service_type: selectedSvc.key,
        description: description.trim() || null,
        latitude: Number(lat),
        longitude: Number(lng),
        location_address: locationAddress.trim() || null,
      };
      if (selectedSvc.key === 'towing') {
        payload.towing_detail = {
          drop_address: dropAddress.trim() || 'Nearest authorized workshop',
          tow_type: 'flatbed',
          estimated_distance_km: Number(towDistKm || 5),
        };
      }
      if (selectedSvc.key === 'emergency_fuel_delivery') {
        payload.fuel_detail = {
          fuel_type: fuelType,
          litres: Number(fuelLitres || 5),
        };
      }
      const res = await apiRequest('/api/v1/requests', {
        method: 'POST',
        body: JSON.stringify(payload),
      });
      showToast(`Request ${res.request_code} created! Dispatching nearest mechanic.`, 'success');
      navigate(`/track/${res.id}`);
    } catch (err) {
      showToast(err.message, 'error');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AppShell hideBottomNav>
      <div className="max-w-xl mx-auto">
        {/* Screen 2 Inspired Centered Header with Circular Back Button */}
        <div className="flex items-center justify-between py-2 mb-4">
          <button
            onClick={() => navigate(-1)}
            className="w-11 h-11 rounded-full bg-white shadow-card flex items-center justify-center hover:bg-gray-50 transition"
            aria-label={t('back')}
          >
            <ChevronLeft className="w-5 h-5 text-charcoal-900" />
          </button>
          <h1 className="text-lg font-extrabold text-charcoal-900">Request Assistance</h1>
          <div className="w-11" />
        </div>

        {/* Hero Service Showcase on Soft Golden Halo with Slider Pill */}
        <div className="flex flex-col items-center mb-5">
          <div className="relative w-full max-w-sm flex flex-col items-center">
            <div className="w-64 h-36 rounded-full bg-gradient-to-b from-amberbrand-100 to-amberbrand-200/70 flex items-center justify-center overflow-hidden shadow-inner">
              <img
                src="/assets/hero-sedan.jpg"
                alt={t(`svc_${selectedSvc.key}`)}
                className="w-60 h-36 object-cover mix-blend-multiply"
              />
            </div>
            <div className="-mt-4 inline-flex items-center gap-3 bg-amberbrand-400 px-3 py-1.5 rounded-full shadow-card">
              <button
                type="button"
                onClick={() => setSvcIndex((i) => (i - 1 + SERVICE_CATALOG.length) % SERVICE_CATALOG.length)}
                className="p-0.5 hover:bg-black/10 rounded-full"
                aria-label="Previous service"
              >
                <ChevronLeft className="w-4 h-4 text-charcoal-900" />
              </button>
              <span className="text-xs font-extrabold text-charcoal-900 px-1">
                {t(`svc_${selectedSvc.key}`)}
              </span>
              <button
                type="button"
                onClick={() => setSvcIndex((i) => (i + 1) % SERVICE_CATALOG.length)}
                className="p-0.5 hover:bg-black/10 rounded-full"
                aria-label="Next service"
              >
                <ChevronRight className="w-4 h-4 text-charcoal-900" />
              </button>
            </div>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          {/* Card 1: Service & Vehicle (Matches Screen 2 Card Layout) */}
          <div className="bg-white rounded-3xl p-5 shadow-card space-y-4 border border-gray-100">
            <div>
              <div className="text-sm font-extrabold text-charcoal-900 mb-2">{t('serviceAndVehicle')}</div>
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-2xl bg-canvas flex items-center justify-center shrink-0">
                  <Wrench className="w-5 h-5 text-charcoal-900" />
                </div>
                <select
                  value={selectedSvc.key}
                  onChange={(e) => setSvcIndex(SERVICE_CATALOG.findIndex((s) => s.key === e.target.value))}
                  className="flex-1 bg-canvas rounded-2xl px-3.5 py-2.5 text-sm font-semibold text-charcoal-900 focus:outline-none focus:ring-2 focus:ring-amberbrand-400"
                >
                  {SERVICE_CATALOG.map((s) => (
                    <option key={s.key} value={s.key}>
                      {t(`svc_${s.key}`)} (₹{s.price})
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-2xl bg-canvas flex items-center justify-center shrink-0">
                <Car className="w-5 h-5 text-charcoal-900" />
              </div>
              {vehicles.length > 0 ? (
                <select
                  value={vehicleId}
                  onChange={(e) => setVehicleId(e.target.value)}
                  className="flex-1 bg-canvas rounded-2xl px-3.5 py-2.5 text-sm font-semibold text-charcoal-900 focus:outline-none focus:ring-2 focus:ring-amberbrand-400"
                >
                  {vehicles.map((v) => (
                    <option key={v.id} value={v.id}>
                      {v.manufacturer} {v.model} ({v.registration_number})
                    </option>
                  ))}
                </select>
              ) : (
                <button
                  type="button"
                  onClick={() => navigate('/profile?tab=vehicles')}
                  className="flex-1 text-left bg-canvas rounded-2xl px-3.5 py-2.5 text-sm font-semibold text-amberbrand-600"
                >
                  + Add a vehicle (optional)
                </button>
              )}
            </div>

            {selectedSvc.key === 'towing' && (
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5 pt-2 border-t border-gray-100">
                <input
                  value={dropAddress}
                  onChange={(e) => setDropAddress(e.target.value)}
                  placeholder="Tow drop address"
                  required
                  className="sm:col-span-2 bg-canvas rounded-2xl px-3.5 py-2.5 text-sm font-medium focus:outline-none focus:ring-2 focus:ring-amberbrand-400"
                />
                <input
                  type="number"
                  min="1"
                  max="200"
                  value={towDistKm}
                  onChange={(e) => setTowDistKm(e.target.value)}
                  placeholder="Distance km"
                  className="bg-canvas rounded-2xl px-3.5 py-2.5 text-sm font-medium focus:outline-none focus:ring-2 focus:ring-amberbrand-400"
                />
              </div>
            )}

            {selectedSvc.key === 'emergency_fuel_delivery' && (
              <div className="grid grid-cols-2 gap-2.5 pt-2 border-t border-gray-100">
                <select
                  value={fuelType}
                  onChange={(e) => setFuelType(e.target.value)}
                  className="bg-canvas rounded-2xl px-3.5 py-2.5 text-sm font-semibold focus:outline-none focus:ring-2 focus:ring-amberbrand-400"
                >
                  <option value="petrol">Petrol (₹105/L)</option>
                  <option value="diesel">Diesel (₹105/L)</option>
                </select>
                <input
                  type="number"
                  min="1"
                  max="50"
                  value={fuelLitres}
                  onChange={(e) => setFuelLitres(e.target.value)}
                  placeholder="Litres"
                  className="bg-canvas rounded-2xl px-3.5 py-2.5 text-sm font-semibold focus:outline-none focus:ring-2 focus:ring-amberbrand-400"
                />
              </div>
            )}

            <textarea
              rows={2}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Briefly describe the issue (e.g., flat rear tyre, battery clicks)…"
              className="w-full bg-canvas rounded-2xl px-3.5 py-2.5 text-sm font-medium focus:outline-none focus:ring-2 focus:ring-amberbrand-400"
            />
          </div>

          {/* Card 2: Service Location */}
          <div className="bg-white rounded-3xl p-5 shadow-card space-y-3 border border-gray-100">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <MapPin className="w-4 h-4 text-amberbrand-500" />
                <span className="text-sm font-extrabold text-charcoal-900">{t('serviceLocation')}</span>
              </div>
              <button
                type="button"
                onClick={() => setShowMap((v) => !v)}
                className="text-xs font-extrabold text-amberbrand-600"
              >
                {showMap ? 'Hide Map' : `${t('change')} >`}
              </button>
            </div>

            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={captureGps}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-full bg-amberbrand-50 text-amberbrand-600 text-xs font-bold hover:bg-amberbrand-100 transition"
              >
                <Crosshair className="w-3.5 h-3.5" />
                {t('detectGps')}
              </button>
              <span className="px-3 py-2 rounded-full bg-canvas text-xs font-semibold text-charcoal-600">
                {lat !== '' && lng !== '' ? `${lat}, ${lng}` : 'No GPS selected'}
              </span>
            </div>

            <input
              value={locationAddress}
              onChange={(e) => setLocationAddress(e.target.value)}
              placeholder="Landmark / street address"
              className="w-full bg-canvas rounded-2xl px-3.5 py-2.5 text-sm font-medium focus:outline-none focus:ring-2 focus:ring-amberbrand-400"
            />

            {showMap && (
              <div className="space-y-1.5">
                <div className="text-[11px] font-semibold text-charcoal-600">Tap anywhere on the map to set your pickup point.</div>
                <LeafletMap
                  center={lat !== '' && lng !== '' ? [Number(lat), Number(lng)] : [17.385, 78.4867]}
                  markers={lat !== '' && lng !== '' ? [{ lat: Number(lat), lng: Number(lng), label: 'Pickup Location', color: '#DC2626' }] : []}
                  heightClass="h-52"
                  onPickLocation={({ lat: la, lng: ln }) => {
                    setLat(la);
                    setLng(ln);
                  }}
                />
              </div>
            )}
          </div>

          {/* Card 3: Payment Details Breakdown (Direct match to Screen 2) */}
          <div className="bg-white rounded-3xl p-5 shadow-card border border-gray-100">
            <h2 className="text-sm font-extrabold text-charcoal-900 mb-3">{t('paymentDetails')}</h2>
            <div className="space-y-2 text-sm">
              <div className="flex justify-between text-charcoal-600 font-medium">
                <span>{t(`svc_${selectedSvc.key}`)} base fee</span>
                <span className="font-semibold text-charcoal-900">₹{selectedSvc.price.toFixed(2)}</span>
              </div>
              {extraCharge > 0 && (
                <div className="flex justify-between text-charcoal-600 font-medium">
                  <span>{selectedSvc.key === 'towing' ? 'Estimated towing distance' : 'Fuel estimate'}</span>
                  <span className="font-semibold text-charcoal-900">₹{extraCharge.toFixed(2)}</span>
                </div>
              )}
              <div className="flex justify-between text-charcoal-600 font-medium">
                <span>Dispatch fee</span>
                <span className="font-semibold text-emerald-600">Free</span>
              </div>
              <div className="border-t border-gray-100 pt-2.5 mt-2.5 flex justify-between text-base font-extrabold text-charcoal-900">
                <span>{t('totalAmount')}</span>
                <span>₹{totalEstimate.toFixed(2)}</span>
              </div>
            </div>
          </div>

          {/* Primary Golden Pill CTA Button (Matches Screen 2 bottom CTA) */}
          <button
            type="submit"
            disabled={submitting}
            className="w-full py-4 rounded-full bg-amberbrand-400 hover:bg-amberbrand-500 text-charcoal-900 font-extrabold text-base shadow-soft transition active:scale-[0.99] disabled:opacity-60"
          >
            {submitting ? 'Dispatching Nearest Mechanic…' : t('confirmRequest')}
          </button>
        </form>
      </div>
    </AppShell>
  );
}
