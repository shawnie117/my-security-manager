export interface User {
  id: number;
  username: string;
}

export interface EntryListItem {
  id: number;
  site_name: string;
  site_url: string | null;
  username: string;
  strength: number;
  updated_at: string;
}

export interface EntryDetail extends EntryListItem {
  notes: string | null;
  created_at: string;
}

export interface EntryPayload {
  site_name?: string;
  site_url?: string | null;
  username?: string;
  password?: string;
  notes?: string | null;
}
