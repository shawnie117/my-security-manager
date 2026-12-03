import { useState, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { UserPlus } from 'lucide-react';
import { useAuth } from '../auth/AuthContext';
import { AuthShell } from '../components/Layout';
import { StrengthMeter } from '../components/StrengthMeter';
import { ApiError } from '../api/client';
import { scorePassword } from '../utils/strength';

const USERNAME_RE = /^[A-Za-z0-9_.-]{3,32}$/;
const MIN_PASSWORD_LENGTH = 12;

export function Register() {
  const { register } = useAuth();
  const navigate = useNavigate();

  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const usernameValid = USERNAME_RE.test(username);
  const passwordLongEnough = password.length >= MIN_PASSWORD_LENGTH;
  const matches = password === confirm && confirm.length > 0;
  const tooWeak = passwordLongEnough && scorePassword(password).score < 2;

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    if (!usernameValid) return setError('Username must be 3-32 letters, numbers, dots, dashes or underscores.');
    if (!passwordLongEnough) return setError(`Master password must be at least ${MIN_PASSWORD_LENGTH} characters.`);
    if (!matches) return setError('Passwords do not match.');

    setSubmitting(true);
    try {
      await register(username, password);
      navigate('/', { replace: true });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not create account. Try again.');
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AuthShell>
      <form onSubmit={onSubmit} className="card space-y-5 p-6" noValidate>
        <div>
          <label htmlFor="username" className="label">Username</label>
          <input
            id="username"
            className="input"
            autoComplete="username"
            autoFocus
            value={username}
            onChange={(e) => setUsername(e.target.value)}
          />
        </div>

        <div>
          <label htmlFor="password" className="label">Master password</label>
          <input
            id="password"
            type="password"
            className="input font-mono"
            autoComplete="new-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
          <StrengthMeter password={password} />
          <p className="mt-2 text-xs text-slate-500">
            At least {MIN_PASSWORD_LENGTH} characters. This password encrypts your vault. If you lose it, your data cannot be recovered.
          </p>
          {tooWeak && <p className="mt-1 text-xs text-amber-300">Consider a longer or less predictable passphrase.</p>}
        </div>

        <div>
          <label htmlFor="confirm" className="label">Confirm master password</label>
          <input
            id="confirm"
            type="password"
            className="input font-mono"
            autoComplete="new-password"
            value={confirm}
            onChange={(e) => setConfirm(e.target.value)}
          />
          {confirm && !matches && <p className="mt-1 text-xs text-rose-300">Passwords do not match.</p>}
        </div>

        {error && (
          <p role="alert" className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-sm text-rose-300">
            {error}
          </p>
        )}

        <button type="submit" className="btn-primary w-full" disabled={submitting}>
          <UserPlus className="h-4 w-4" aria-hidden="true" />
          {submitting ? 'Creating vault...' : 'Create vault'}
        </button>

        <p className="text-center text-sm text-slate-400">
          Already have an account?{' '}
          <Link to="/login" className="font-medium text-emerald-400 hover:text-emerald-300">
            Sign in
          </Link>
        </p>
      </form>
    </AuthShell>
  );
}
