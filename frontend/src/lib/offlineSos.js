// Real IndexedDB-backed offline SOS queue with idempotent client_event_id deduplication.
const DB_NAME = 'roadsos_offline_db';
const DB_VERSION = 1;
const STORE_NAME = 'sos_queue';

function openDb() {
  return new Promise((resolve, reject) => {
    if (!('indexedDB' in window)) {
      reject(new Error('IndexedDB is not supported in this browser.'));
      return;
    }
    const req = indexedDB.open(DB_NAME, DB_VERSION);
    req.onupgradeneeded = () => {
      const db = req.result;
      if (!db.objectStoreNames.contains(STORE_NAME)) {
        const store = db.createObjectStore(STORE_NAME, { keyPath: 'client_event_id' });
        store.createIndex('sync_status', 'sync_status', { unique: false });
      }
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

export function generateClientEventId() {
  if (typeof crypto !== 'undefined' && crypto.randomUUID) {
    return `sos-evt-${crypto.randomUUID()}`;
  }
  return `sos-evt-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
}

export async function queueOfflineSos(event) {
  const db = await openDb();
  const record = {
    client_event_id: event.client_event_id || generateClientEventId(),
    latitude: event.latitude ?? null,
    longitude: event.longitude ?? null,
    location_source: event.location_source || 'last_known',
    location_address: event.location_address || null,
    message: event.message || 'Emergency roadside SOS saved while offline.',
    client_created_at: new Date().toISOString(),
    sync_status: 'pending',
    sos_code: null,
    synced_at: null,
  };
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, 'readwrite');
    tx.objectStore(STORE_NAME).put(record);
    tx.oncomplete = () => resolve(record);
    tx.onerror = () => reject(tx.error);
  });
}

export async function listOfflineSosQueue() {
  try {
    const db = await openDb();
    return new Promise((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, 'readonly');
      const req = tx.objectStore(STORE_NAME).getAll();
      req.onsuccess = () => {
        const rows = (req.result || []).sort((a, b) =>
          (b.client_created_at || '').localeCompare(a.client_created_at || ''),
        );
        resolve(rows);
      };
      req.onerror = () => reject(req.error);
    });
  } catch {
    return [];
  }
}

export async function markOfflineSosSynced(clientEventId, sosCode) {
  const db = await openDb();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, 'readwrite');
    const store = tx.objectStore(STORE_NAME);
    const getReq = store.get(clientEventId);
    getReq.onsuccess = () => {
      const rec = getReq.result;
      if (rec) {
        rec.sync_status = 'synced';
        rec.sos_code = sosCode;
        rec.synced_at = new Date().toISOString();
        store.put(rec);
      }
    };
    tx.oncomplete = () => resolve(true);
    tx.onerror = () => reject(tx.error);
  });
}

export function getLastKnownLocation() {
  try {
    const raw = localStorage.getItem('roadsos_last_location');
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function saveLastKnownLocation(loc) {
  try {
    localStorage.setItem(
      'roadsos_last_location',
      JSON.stringify({ ...loc, saved_at: new Date().toISOString() }),
    );
  } catch {
    // ignore storage errors
  }
}
