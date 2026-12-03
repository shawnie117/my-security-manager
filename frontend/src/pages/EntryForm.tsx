import { useEffect, useState, type FormEvent } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { Dices, Eye, EyeOff, Save } from 'lucide-react';
import { api, ApiError } from '../api/client';
import { Layout } from '../components/Layout';
import { StrengthMeter } from '../components/StrengthMeter';
import { useToast } from '../components/Toast';
import { generatePassword } from '../utils/passwordGen';
import type { EntryPayload } from '../types';

const MAX = { site: 200, url: 500, username: 200, password: 512, notes: 2000 };

export function EntryForm() {
  const { id } = useParams();
  const isEdit = Boolean(id);
  const navigate = useNavigate();
  const toast = useToast();

  const [loading, setLoading] = useState(isEdit);
  const [siteName, setSiteName] = useState('');
  const [siteUrl, setSiteUrl] = useState('');
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [notes, setNotes] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const [genLength, setGenLength] = useState(20);
  const [genUpper, setGenUpper] = useState(true);
  const [genLower, setGenLower] = useState(true);
  const [genDigits, setGenDigits] = useState(true);
  const [genSymbols, setGenSymbols] = useState(true);

  // Edit mode: load metadata only. The stored password is never fetched here.
  // Leaving the password blank keeps it unchanged.
  useEffect(() => {
    if (!isEdit) return;
    api
      .getEntry(Number(id))
      .then((entry) => {
        setSiteName(entry.site_name);
        setSiteUrl(entry.site_url ?? '');
        setUsername(entry.username);
        setNotes(entry.notes ?? '');
      })
      .catch(() => toast.show('Could not load this entry.', 'error'))
      .finally(() => setLoading(false));
  }, [id, isEdit, toast]);

  function onGenerate() {
    try {
      setPassword(
        generatePassword({
          length: genLength,
          upper: genUpper,
          lower: genLower,
          digits: genDigits,
          symbols: genSymbols,
        }),
      );
      setShowPassword(true);
    } catch (err) {
      toast.show(err instanceof Error ? err.message : 'Could not generate a password.', 'error');
    }
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    if (!siteName.trim()) return setError('Site name is required.');
    if (!isEdit && !password) return setError('Password is required.');
    if (siteUrl.trim() && !/^https?:\/\//i.test(siteUrl.trim())) {
      return setError('Website must start with http:// or https://');
    }

    const payload: EntryPayload = {
      site_name: siteName.trim(),
      site_url: siteUrl.trim() || null,
      username: username.trim(),
      notes: notes.trim() || null,
    };
    if (password) payload.password = password;

    setSubmitting(true);
    try {
      const saved = isEdit
        ? await api.updateEntry(Number(id), payload)
        : await api.createEntry(payload);
      toast.show(isEdit ? 'Entry updated.' : 'Entry saved.', 'success');
      navigate(`/entries/${saved.id}`, { replace: true });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not save this entry.');
    } finally {
      setSubmitting(false);
    }
  }

  if (loading) {
    return (
      <Layout>
        <div className="card h-96 animate-pulse" aria-hidden="true" />
      </Layout>
    );
  }

  return (
    <Layout>
      <Link to={isEdit ? `/entries/${id}` : '/'} className="mb-6 inline-block text-sm text-slate-400 hover:text-slate-200">
        ← Cancel
      </Link>
      <h1 className="mb-6 text-2xl font-semibold tracking-tight text-white">
        {isEdit ? 'Edit entry' : 'New entry'}
      </h1>

      <form onSubmit={onSubmit} className="card grid gap-5 p-6 sm:grid-cols-2" noValidate>
        <div>
          <label htmlFor="site_name" className="label">Site name *</label>
          <input id="site_name" className="input" maxLength={MAX.site} value={siteName} onChange={(e) => setSiteName(e.target.value)} />
        </div>
        <div>
          <label htmlFor="site_url" className="label">Website</label>
          <input id="site_url" className="input" placeholder="https://" maxLength={MAX.url} value={siteUrl} onChange={(e) => setSiteUrl(e.target.value)} />
        </div>
        <div>
          <label htmlFor="username" className="label">Username or email</label>
          <input id="username" className="input" autoComplete="off" maxLength={MAX.username} value={username} onChange={(e) => setUsername(e.target.value)} />
        </div>

        <div className="sm:col-span-2">
          <div className="mb-1 flex items-center justify-between">
            <label htmlFor="password" className="label mb-0">
              {isEdit ? 'New password (leave blank to keep current)' : 'Password *'}
            </label>
          </div>
          <div className="relative">
            <input
              id="password"
              type={showPassword ? 'text' : 'password'}
              className="input pr-10 font-mono"
              autoComplete="new-password"
              maxLength={MAX.password}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
            <button
              type="button"
              onClick={() => setShowPassword((v) => !v)}
              className="absolute inset-y-0 right-0 flex items-center px-3 text-slate-400 hover:text-slate-200"
              aria-label={showPassword ? 'Hide password' : 'Show password'}
            >
              {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
            </button>
          </div>
          <StrengthMeter password={password} />

          <div className="mt-4 rounded-xl border border-slate-800 bg-slate-950/50 p-4">
            <div className="flex flex-wrap items-center gap-x-6 gap-y-3">
              <label className="flex items-center gap-3 text-sm text-slate-300">
                <span className="w-20 text-xs uppercase tracking-wide text-slate-400">Length {genLength}</span>
                <input
                  type="range"
                  min={8}
                  max={64}
                  value={genLength}
                  onChange={(e) => setGenLength(Number(e.target.value))}
                  className="accent-emerald-500"
                  aria-label="Generated password length"
                />
              </label>
              {[
                ['Uppercase', genUpper, setGenUpper],
                ['Lowercase', genLower, setGenLower],
                ['Digits', genDigits, setGenDigits],
                ['Symbols', genSymbols, setGenSymbols],
              ].map(([label, checked, setter]) => (
                <label key={label as string} className="flex items-center gap-2 text-sm text-slate-300">
                  <input
                    type="checkbox"
                    className="accent-emerald-500"
                    checked={checked as boolean}
                    onChange={(e) => (setter as (v: boolean) => void)(e.target.checked)}
                  />
                  {label as string}
                </label>
              ))}
              <button type="button" className="btn-secondary ml-auto px-3 py-1.5" onClick={onGenerate}>
                <Dices className="h-4 w-4" aria-hidden="true" />
                Generate
              </button>
            </div>
          </div>
        </div>

        <div className="sm:col-span-2">
          <label htmlFor="notes" className="label">Notes</label>
          <textarea id="notes" rows={3} className="input" maxLength={MAX.notes} value={notes} onChange={(e) => setNotes(e.target.value)} />
        </div>

        {error && (
          <p role="alert" className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-sm text-rose-300 sm:col-span-2">
            {error}
          </p>
        )}

        <div className="flex justify-end gap-3 sm:col-span-2">
          <Link to={isEdit ? `/entries/${id}` : '/'} className="btn-secondary">Cancel</Link>
          <button type="submit" className="btn-primary" disabled={submitting}>
            <Save className="h-4 w-4" aria-hidden="true" />
            {submitting ? 'Saving...' : 'Save entry'}
          </button>
        </div>
      </form>
    </Layout>
  );
}
