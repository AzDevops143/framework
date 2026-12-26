# Team Cohort (Gmail Sign-In) & Live Google Calendar Sync Architecture

`aiml-planner` currently runs **locally and offline-first** with zero external dependencies (`python planner.py web` + JSON storage + one-click `.ics` export for Google Calendar).

This blueprint shows how to evolve it into a **hosted multi-user study cohort app** where friends/team members join with **Gmail (Google OAuth)** and optionally auto-sync sessions via the **Google Calendar API** — a great **Month 5–6 capstone project**.

---

## 1. High-Level Architecture

```mermaid
flowchart LR
    WEB["Web Frontend (Vercel / Next.js or existing UI)"] --> API["FastAPI Backend (Render / Fly.io)"]
    WEB --> AUTH["Google OAuth 2.0 (Supabase Auth)"]
    API --> DB["Postgres + RLS (Supabase)"]
    API --> GCAL["Google Calendar API (Optional live sync)"]
```

- **Auth (Gmail Sign-In):** Use **Supabase Auth** (Google provider) or **Firebase Auth** — free tiers, zero custom password handling.
- **Database (Shared Teams):** Use **Supabase Postgres** with Row-Level Security (RLS) so each user can only edit their own progress while viewing teammate completion % on a shared leaderboard.
- **Calendar Sync:**
  - **Today (zero setup):** Click **`Export .ics`** in the `Schedule` tab → Google Calendar → *Settings → Import & Export → Import*.
  - **Live two-way sync (optional upgrade):** Request `https://www.googleapis.com/auth/calendar.events` scope during OAuth, store encrypted refresh tokens server-side, and map `(user_id, profile_id, task_id)` → `google_event_id`.

---

## 2. Suggested Postgres Schema

```sql
create table teams (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  invite_code text unique not null,
  active_profile text not null default 'aiml_6month_roadmap.json',
  created_by uuid references auth.users(id),
  created_at timestamptz not null default now()
);

create table team_members (
  team_id uuid references teams(id) on delete cascade,
  user_id uuid references auth.users(id) on delete cascade,
  role text not null check (role in ('owner', 'member')) default 'member',
  joined_at timestamptz not null default now(),
  primary key (team_id, user_id)
);

create table task_progress (
  user_id uuid references auth.users(id) on delete cascade,
  profile_id text not null,
  task_id text not null,
  status text not null check (status in ('todo', 'done', 'skipped')),
  notes text not null default '',
  google_event_id text,
  updated_at timestamptz not null default now(),
  primary key (user_id, profile_id, task_id)
);
```

---

## 3. Reusing the Existing Framework (`StorageBackend` Plugin!)

Because `aiml-planner` uses **Inversion of Control**, you do **not** need to rewrite `PlannerEngine`:

1. Create `src/aiml_planner/storage/supabase_storage.py` implementing `StorageBackend` (`load_progress`, `save_progress`, `clear`).
2. Register it in `PluginRegistry`:
   ```python
   registry.register_storage("supabase", lambda cfg: SupabaseStorageBackend(user_id=...))
   ```
3. Expose `PlannerEngine` behind **FastAPI** endpoints verified with Supabase JWT tokens.

---

## 4. Security Checklist Before Hosting Publicly

- Never commit Google OAuth Client Secrets, `SUPABASE_SERVICE_ROLE_KEY`, or user refresh tokens to git.
- Enable **Row-Level Security (RLS)** on every table (`auth.uid() = user_id` for writes).
- Restrict CORS to your exact deployed frontend origin and enforce HTTPS only.
- Add rate limiting on `/api/team/join` and `/api/calendar/sync`.

---

## 5. Zero-Cost Study Group Option (Available Today)

Until you deploy a hosted backend, a small group of 2–5 friends can track together for free:
1. Each member clones `https://github.com/AzDevops143/framework`.
2. Everyone runs `python planner.py web` locally and exports **`MY_PROGRESS.md`**, **`CSV`**, or **`Backup JSON`** weekly.
3. Each member imports the `.ics` schedule into their own **Google Calendar** for shared evening study accountability!
