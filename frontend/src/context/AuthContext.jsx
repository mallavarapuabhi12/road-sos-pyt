import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { apiRequest, clearStoredTokens, getStoredTokens, setStoredTokens } from '../lib/api';
import { listOfflineSosQueue, markOfflineSosSynced } from '../lib/offlineSos';
import { useI18n } from './I18nContext';
import { useToast } from './ToastContext';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [isOnline, setIsOnline] = useState(typeof navigator !== 'undefined' ? navigator.onLine : true);
  const [syncingOffline, setSyncingOffline] = useState(false);
  const { setLang } = useI18n();
  const { showToast } = useToast();

  const loadMe = useCallback(async () => {
    const { access } = getStoredTokens();
    if (!access) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const me = await apiRequest('/api/v1/auth/me');
      setUser(me);
      if (me?.language) setLang(me.language);
    } catch {
      clearStoredTokens();
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, [setLang]);

  useEffect(() => {
    loadMe();
  }, [loadMe]);

  const syncOfflineQueue = useCallback(async () => {
    const { access } = getStoredTokens();
    if (!access || !navigator.onLine) return;
    const queue = await listOfflineSosQueue();
    const pending = queue.filter((item) => item.sync_status === 'pending');
    if (!pending.length) return;
    setSyncingOffline(true);
    try {
      const res = await apiRequest('/api/v1/sos/sync', {
        method: 'POST',
        body: JSON.stringify({
          events: pending.map((e) => ({
            client_event_id: e.client_event_id,
            latitude: e.latitude,
            longitude: e.longitude,
            location_source: e.location_source,
            location_address: e.location_address,
            message: e.message,
            synced_from_offline: true,
            client_created_at: e.client_created_at,
          })),
        }),
      });
      for (const r of res.results || []) {
        await markOfflineSosSynced(r.client_event_id, r.sos_code);
      }
      showToast(`Synchronised ${res.synced_count} offline SOS alert(s).`, 'success');
    } catch (err) {
      console.warn('Offline SOS sync deferred:', err.message);
    } finally {
      setSyncingOffline(false);
    }
  }, [showToast]);

  useEffect(() => {
    const onOnline = () => {
      setIsOnline(true);
      syncOfflineQueue();
    };
    const onOffline = () => setIsOnline(false);
    window.addEventListener('online', onOnline);
    window.addEventListener('offline', onOffline);
    if (navigator.onLine && user) {
      syncOfflineQueue();
    }
    return () => {
      window.removeEventListener('online', onOnline);
      window.removeEventListener('offline', onOffline);
    };
  }, [syncOfflineQueue, user]);

  const handleAuthSuccess = (data) => {
    setStoredTokens(data.access_token, data.refresh_token);
    setUser(data.user);
    if (data.user?.language) setLang(data.user.language);
  };

  const login = async (identifier, password, expectedRole = null) => {
    const body = { identifier, password };
    if (expectedRole) body.expected_role = expectedRole;
    const data = await apiRequest('/api/v1/auth/login', {
      method: 'POST',
      body: JSON.stringify(body),
    });
    handleAuthSuccess(data);
    return data.user;
  };

  const registerUser = async (payload) => {
    const data = await apiRequest('/api/v1/auth/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
    handleAuthSuccess(data);
    return data.user;
  };

  const registerMechanic = async (payload) => {
    const data = await apiRequest('/api/v1/auth/register-mechanic', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
    handleAuthSuccess(data);
    return data.user;
  };

  const logout = async () => {
    try {
      await apiRequest('/api/v1/auth/logout', { method: 'POST' });
    } catch {
      // ignore network errors during logout
    }
    clearStoredTokens();
    setUser(null);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        isOnline,
        syncingOffline,
        login,
        registerUser,
        registerMechanic,
        logout,
        refreshMe: loadMe,
        syncOfflineQueue,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
