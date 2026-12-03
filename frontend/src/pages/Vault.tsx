import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { KeyRound, Plus, Search } from 'lucide-react';
import { api } from '../api/client';
import { Layout } from '../components/Layout';
import { StrengthBadge } from '../components/StrengthMeter';
import { useToast } from '../components/Toast';
import type { EntryListItem } from '../types';

export function Vault() {
  const toast = useToast();
  const [entries, setEntries] = useState<EntryListItem[] | null>(null);
  const [query, setQuery] = useState('');

  useEffect(() => {
    const timer = window.setTimeout(() => {
      api
        .listEntries(query.trim() || undefined)
        .then(setEntries)
        .catch(() => toast.show('Could not load your entries.', 'error'));
    }, 200); // debounce search
    return () => window.clearTimeout(timer);
  }, [query, toast]);

  return (
    <Layout>
      <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-white">Your vault</h1>
          <p className="text-sm text-slate-400">
            {entries ? `${entries.length} ${entries.length === 1 ? 'entry' : 'entries'}` : 'Loading...'}
          </p>
        </div>
        <Link to="/entries/new" className="btn-primary self-start sm:self-auto">
          <Plus className="h-4 w-4" aria-hidden="true" />
          Add entry
        </Link>
      </div>

      <div className="relative mb-6">
        <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" aria-hidden="true" />
        <input
          type="search"
          aria-label="Search entries"
          placeholder="Search by site or username"
          className="input pl-9"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
      </div>

      {entries === null ? (
        <div className="space-y-3" aria-hidden="true">
          {[0, 1, 2].map((i) => (
            <div key={i} className="card h-20 animate-pulse" />
          ))}
        </div>
      ) : entries.length === 0 ? (
        <div className="card flex flex-col items-center px-6 py-16 text-center">
          <span className="flex h-14 w-14 items-center justify-center rounded-2xl bg-emerald-500/10 ring-1 ring-emerald-500/30">
            <KeyRound className="h-7 w-7 text-emerald-400" aria-hidden="true" />
          </span>
          <h2 className="mt-4 text-lg font-semibold text-white">
            {query ? 'No matches' : 'Your vault is empty'}
          </h2>
          <p className="mt-1 max-w-sm text-sm text-slate-400">
            {query ? 'Try a different search term.' : 'Add your first login. Passwords are encrypted before they are stored.'}
          </p>
          {!query && (
            <Link to="/entries/new" className="btn-primary mt-6">
              <Plus className="h-4 w-4" aria-hidden="true" />
              Add your first entry
            </Link>
          )}
        </div>
      ) : (
        <ul className="grid gap-3 sm:grid-cols-2">
          {entries.map((entry) => (
            <li key={entry.id}>
              <Link
                to={`/entries/${entry.id}`}
                className="card group flex items-center gap-4 p-4 transition hover:border-emerald-500/40 hover:bg-slate-900"
              >
                <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-slate-800 text-base font-semibold uppercase text-emerald-300 ring-1 ring-slate-700">
                  {entry.site_name.charAt(0)}
                </span>
                <span className="min-w-0 flex-1">
                  <span className="block truncate font-medium text-slate-100 group-hover:text-white">{entry.site_name}</span>
                  <span className="block truncate text-sm text-slate-400">{entry.username || 'No username'}</span>
                </span>
                <StrengthBadge score={entry.strength} />
              </Link>
            </li>
          ))}
        </ul>
      )}
    </Layout>
  );
}
