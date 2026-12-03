import { useCallback, type ReactNode } from 'react';
import { BrowserRouter, Navigate, Route, Routes, useLocation } from 'react-router-dom';
import { AuthProvider, useAuth } from './auth/AuthContext';
import { ToastProvider, useToast } from './components/Toast';
import { useIdleLock } from './hooks/useIdleLock';
import { Login } from './pages/Login';
import { Register } from './pages/Register';
import { Vault } from './pages/Vault';
import { EntryDetail } from './pages/EntryDetail';
import { EntryForm } from './pages/EntryForm';

const IDLE_LOCK_MS = 15 * 60 * 1000;

function Splash() {
  return (
    <div className="flex h-full items-center justify-center text-sm text-slate-500" role="status">
      Loading vault...
    </div>
  );
}

function RequireAuth({ children }: { children: ReactNode }) {
  const { user, loading } = useAuth();
  const location = useLocation();
  if (loading) return <Splash />;
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  return <>{children}</>;
}

function PublicOnly({ children }: { children: ReactNode }) {
  const { user, loading } = useAuth();
  if (loading) return <Splash />;
  if (user) return <Navigate to="/" replace />;
  return <>{children}</>;
}

// Auto-locks the vault after 15 minutes without user activity.
function IdleLockGate() {
  const { user, logout } = useAuth();
  const toast = useToast();

  const onIdle = useCallback(async () => {
    await logout();
    toast.show('Vault locked after 15 minutes of inactivity.', 'info');
  }, [logout, toast]);

  useIdleLock(Boolean(user), IDLE_LOCK_MS, onIdle);
  return null;
}

export default function App() {
  return (
    <ToastProvider>
      <AuthProvider>
        <IdleLockGate />
        <BrowserRouter>
          <Routes>
            <Route path="/login" element={<PublicOnly><Login /></PublicOnly>} />
            <Route path="/register" element={<PublicOnly><Register /></PublicOnly>} />
            <Route path="/" element={<RequireAuth><Vault /></RequireAuth>} />
            <Route path="/entries/new" element={<RequireAuth><EntryForm /></RequireAuth>} />
            <Route path="/entries/:id" element={<RequireAuth><EntryDetail /></RequireAuth>} />
            <Route path="/entries/:id/edit" element={<RequireAuth><EntryForm /></RequireAuth>} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </ToastProvider>
  );
}
