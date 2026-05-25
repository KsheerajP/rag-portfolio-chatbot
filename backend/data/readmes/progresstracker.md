---
project_name: progresstracker
description: ''
language: TypeScript
last_updated: 2026-05-23T17:36:34Z
repo_url: https://github.com/KsheerajP/progresstracker
---

# Planory — Full-Stack Personal Productivity Web App

Planory is a mobile-first personal productivity PWA that consolidates scheduling, habit tracking and multi-view planning into a single platform. Built with Next.js, React, TypeScript and Supabase, it supports real-time task, habit and event management across 6 purpose-built views each designed for a different way of looking at your week.

The app integrates directly with Google Calendar, handles DST-aware repeat event logic, and runs as an installable PWA with full offline-capable navigation. Everything from authentication to calendar sync to habit analytics is managed through a single centralized React Context, keeping state consistent across all views in real time.

**Website** [progresstracker-zeta.vercel.app](https://progresstracker-zeta.vercel.app/)

---

## Table of Contents

1. [Tech Stack](#tech-stack)
2. [Database Schema](#database-schema)
3. [Views](#views)
4. [Day-Themed Color System](#day-themed-color-system)
5. [Google Calendar Integration](#google-calendar-integration)
6. [API Routes](#api-routes)
7. [State Management](#state-management)
8. [Custom Components](#custom-components)
9. [Mobile-First UI](#mobile-first-ui)
10. [User Preferences](#user-preferences)
11. [Project Structure](#project-structure)
12. [Installation](#installation)

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Framework** | Next.js 16.1.6, React 19.2.3, TypeScript 5 |
| **Styling** | Tailwind CSS 4 |
| **Database** | Supabase (PostgreSQL) |
| **Auth** | Supabase Auth — email/password + Google OAuth |
| **Calendar** | Google Calendar API (OAuth 2.0, readonly scope) |
| **PWA** | Standalone display, theme color `#1e1b4b`, maskable icons |
| **Fonts** | Poppins (400–900) + custom Progress font family variants |
| **Deployment** | Vercel |


## Database Schema

9 tables managed through Supabase:

| Table | Purpose |
|---|---|
| `categories` | Color-coded labels attachable to habits, tasks, events, and todos |
| `habits` | Recurring activities with days-of-week, time, duration, and notes |
| `habit_completions` | Per-habit per-date completion records |
| `events` | Calendar events with optional repeat flag and Google Calendar sync ID |
| `tasks` | Dated tasks with optional time and completion state |
| `todos` | Weekly checklist items scoped to a `week_start` date |
| `pending_tasks` | Backlog of tasks explicitly moved for future scheduling |
| `user_preferences` | Timezone (IANA), time format (12h/24h), display name |
| `google_tokens` | OAuth access token, refresh token, and expiry per user |


## Views

The six views are arranged in a fixed navigation order: **Planner → Timeline → Calendar → Activity → Insights → Pending**. This order determines the slide animation direction, navigating forward slides right, navigating backward slides left.

### 1. Planner
7-column week grid on desktop, single day with swipe navigation on mobile. Each day shows Events, Habits, and Tasks in separate sections with day-themed color coding (Monday is purple, Tuesday red, Wednesday blue, Thursday green, Friday yellow, Saturday brown, Sunday orange). Supports toggleable checkboxes, click-to-edit, and a TODAY badge for the current day.

### 2. Timeline
Gantt-style horizontal timeline with zoom levels at 24h, 12h, 6h, and 3h. Items are color-coded by type — Google Calendar events in amber, tasks in violet, habits in emerald, and local events in blue. Includes a live "Now" line, a row overlap algorithm to prevent visual collisions, and hover tooltips. A separate `MobileTimeline` component handles the mobile layout. The timeline fetches its own daily GCal event list (`tlGcalEvents`) separately from the weekly planner list, when the viewed day moves outside the current week, extra event/task/completion data is fetched and merged into state without a full reload.

### 3. Calendar
Full month grid with a selected day detail panel. Each day cell shows up to 2 events with an overflow badge, plus Tasks X/Y and Habits X/Y completion counts. The grid includes leading and trailing overflow days from the previous and next month to fill the 7-column layout. Supports month navigation and swipe between days on mobile.

### 4. Activity
Tabbed view across Habits, Tasks, and Events, each showing Active/Incomplete and Completed/Finished sections. Fetches **all** records across all dates (not just the current week) via `fetchAllTasks()` and `fetchAllEvents()`. Supports horizontal swipe between tabs on mobile and side-by-side cards on desktop, showing name, date, time and day of week per item.

### 5. Insights
4 summary metric cards: Habits Status, Tasks Status, Events Status, and an Overall score. Includes a per-habit performance list with progress bars and streak indicators and a day-of-week patterns bar chart toggleable across Week, Month and All Time ranges. All computations are scoped to data up to today. Chart colors use a fixed 4-color donut palette (`#1e1b4b`, `#6366f1`, `#93c5fd`, `#cbd5e1`).

### 6. Pending
Two-tab backlog manager — Incomplete This Week and Carried Over. Supports category filtering and per-task actions: move to Tomorrow, move to Next Monday, mark Complete, or Clear All. Distinguishes between current-week incomplete tasks (gathered from `tasksFor()` across the week) and tasks explicitly moved to the `pending_tasks` table.

## Day-Themed Color System

The entire app background and accent color shifts based on the current day of the week. These colors are defined in `constants.ts` and applied via `todayTone`:

| Day | Background | Accent |
|---|---|---|
| Monday | `#f3e8ff` (lavender) | `#7c3aed` (violet) |
| Tuesday | `#fee2e2` (rose) | `#ef4444` (red) |
| Wednesday | `#dbeafe` (sky blue) | `#3b82f6` (blue) |
| Thursday | `#dcfce7` (mint) | `#22c55e` (green) |
| Friday | `#fef9c3` (lemon) | `#eab308` (yellow) |
| Saturday | `#f3e8d0` (sand) | `#92400e` (brown) |
| Sunday | `#ffedd5` (peach) | `#f97316` (orange) |

The background is rendered at 60% opacity (`${todayTone.bg}60`) so it feels subtle. Accent colors are used for headers, active states, buttons and the confirm dialog.


## Google Calendar Integration

**OAuth Flow:**
1. `GET /api/auth/google` — Redirects to Google consent screen requesting `calendar.readonly`, `userinfo.email`, and offline access scopes
2. `GET /api/auth/google/callback` — Exchanges the authorization code for tokens, stores `access_token`, `refresh_token`, and `expires_at` in the `google_tokens` table
3. `POST /api/auth/google/disconnect` — Revokes access and deletes the token row

**Data Sync (`GET /api/calendar`):**
- Accepts `user_id`, `time_min`, `time_max`, and IANA `tz` parameters
- Auto-refreshes expired access tokens using the stored `refresh_token` before fetching
- Returns events formatted as `{ id, name, date, time_range, color, all_day }`
- All-day events return `"All day"` as `time_range`
- Two separate fetches are made: one for the current week (used by Planner, stored in `gcalEvents`) and one for the currently viewed Timeline day (stored in `tlGcalEvents`)

**Repeat Events:**
Repeat logic is handled in `fetchEvents()` in `db.ts` — generates virtual copies of recurring events within the requested date range.

**Timezone & DST:**
48+ timezones in a `TZ_MAP` (friendly name → IANA identifier). `nowInTz()` and `todayInTz()` return DST-aware current time and date in the user's preferred timezone. All calendar API calls pass the IANA timezone parameter.


## API Routes

| Route | Method | Purpose |
|---|---|---|
| `/api/auth/google` | GET | Initiate Google OAuth, redirect to consent screen |
| `/api/auth/google/callback` | GET | Exchange code for tokens, store in DB |
| `/api/auth/google/disconnect` | POST | Revoke access, delete tokens from DB |
| `/api/calendar` | GET | Fetch and format Google Calendar events with auto token refresh |


## State Management

A single React Context (`context.tsx`) holds all application state and is provided from `page.tsx`. On mount, an auth check runs via `supabase.auth.getUser()` — unauthenticated users are redirected to `/`. Once authenticated, `reload()` fires seven parallel Supabase queries (categories, habits, completions, events, tasks, todos, pending) and preferences are loaded.

**Key data:**

| State | Description |
|---|---|
| `cats`, `habits`, `completions` | Categories, habits, and per-date completion records for the current week |
| `events`, `tasks`, `todos`, `pending` | Current-week events/tasks, weekly todos, and pending backlog |
| `gcalEvents` / `tlGcalEvents` | Google Calendar events for the week (Planner) and for a single day (Timeline) |
| `monthEvents`, `monthTasks`, `monthCompletions` | Calendar view data including overflow days from prev/next month |
| `allTasks`, `allEvents` | Full historical data for the Activity view |

**Key computed values:**

| Value | Description |
|---|---|
| `todayTone` | `{ bg, h }` color pair for today's day of week — drives the entire app theme |
| `ws` / `wd` / `weekDates` | Monday of current week, array of Date objects, array of `YYYY-MM-DD` strings |
| `cm` | Category name → color map, built from `cats` array |
| `hPct` | Habit completion percentage — `(completions done / habits × 7) × 100` |

**Key methods:**

| Method | Description |
|---|---|
| `reload()` | Re-fetches all 7 data tables in parallel for the current week |
| `reloadMonth(yr, mo)` | Fetches events/tasks/completions for a full calendar grid including overflow days |
| `reloadAllActivities()` | Fetches all-time tasks and events for the Activity view |
| `isHabitDone(id, date)` | Checks completions array for a given habit + date combination |
| `evFor(d)` / `tasksFor(d)` | Filters events/tasks for a specific date |
| `doConfirm(msg, fn, danger?)` | Opens the confirmation dialog with a callback |
| `openFabPopup(type)` | Resets form defaults and opens the add popup for habit/task/event |
| `saveSettingsPreferences()` | Persists display name, timezone, and time format to `user_preferences` |
| `handleSignOut()` | Signs out via Supabase and redirects to `/` |

---

## Custom Components

### Layout

| Component | Purpose |
|---|---|
| `Header.tsx` | Desktop top nav — logo, view nav buttons, account menu with sign out |
| `BottomNav.tsx` | Mobile-only fixed bottom nav — 5 view buttons + center FAB |
| `FABMenu.tsx` | Floating action button — opens add forms for habit, event, or task |

### Inputs

| Component | Purpose |
|---|---|
| `Checkbox.tsx` | Reusable styled checkbox with color prop |
| `DatePicker.tsx` | Day/Month/Year 3-dropdown date selector |
| `TimePicker.tsx` | Time selection UI |
| `DurationPicker.tsx` | Duration/minutes selector |
| `DayPicker.tsx` | Day-of-week multi-selector for habits |
| `CatPicker.tsx` | Category multi-select with inline "add new category" |

### Overlays

| Component | Purpose |
|---|---|
| `PopupShell.tsx` | Reusable modal wrapper — backdrop, header, scrollable content |
| `Popups.tsx` | All add/edit forms — Habit, Task, Event, Todo (add + edit variants) |
| `ConfirmDialog.tsx` | Confirmation modal with optional danger mode and custom button labels |
| `SettingsPopup.tsx` | Profile settings — display name, email change, password change (with show/hide toggles), timezone, time format, language, Google Calendar connection. Includes a save-confirm step and a 2.5-second success toast on apply. |

### Timeline

| Component | Purpose |
|---|---|
| `Timeline.tsx` | Desktop Gantt timeline with zoom, pan, row overlap algorithm, now-line |
| `MobileTimeline.tsx` | Mobile-optimized timeline layout |


## Mobile-First UI

- **Swipe navigation** — Touch start X stored in a ref; horizontal swipe triggers view change or day change depending on context
- **Bottom nav** — Fixed with safe-area inset padding, 5 nav items + center FAB
- **Breakpoints** — Tailwind `md:` prefix throughout — mobile is the default layout, desktop overrides
- **View transitions** — Direction-aware CSS slide animations based on `VIEW_ORDER` index comparison. Forward navigation slides right, backward slides left
- **Animations** — CSS keyframes for all transitions: `slideInRight`, `slideOutRight`, `slideInUp`, `fadeInUp`, `fabSpin`, `fabItemUp` (staggered), `bounceCheck`, `shimmer`
- **No scrollbar** — `.no-scrollbar` utility class applied across all scrollable panels


## User Preferences

| Preference | Options |
|---|---|
| Display name | Shown in the account menu header |
| Timezone | 48+ options mapped to IANA identifiers, DST-aware |
| Time format | 12h or 24h — applied everywhere times are displayed |
| Language | English, Spanish, French, German |

Preferences are persisted to the `user_preferences` Supabase table via `savePreferences()` in `db.ts`. Settings changes go through a two-step confirm flow — clicking Save shows a confirmation dialog, and applying shows a success toast that auto-dismisses after 2.5 seconds.


## Project Structure

```
planory/
├── app/
│   ├── page.tsx                            Landing / sign-in page
│   ├── layout.tsx                          Root layout — fonts, PWA meta, viewport
│   ├── globals.css                         Global styles, keyframe animations, utilities
│   │
│   ├── planner/
│   │   ├── page.tsx                        Main app shell — all state, context provider
│   │   ├── context.tsx                     PlannerContext type definition
│   │   ├── types.ts                        GCalEvent, TimelineItem, PlannerView, ConfirmState
│   │   ├── constants.ts                    Day colors, day/month name arrays, shared CSS classes
│   │   ├── utils.ts                        Date formatting, string helpers
│   │   │
│   │   ├── views/
│   │   │   ├── PlannerView.tsx
│   │   │   ├── TimelineView.tsx
│   │   │   ├── CalendarView.tsx
│   │   │   ├── ActivityView.tsx
│   │   │   ├── InsightsView.tsx
│   │   │   └── PendingView.tsx
│   │   │
│   │   └── components/
│   │       ├── layout/
│   │       │   ├── Header.tsx
│   │       │   ├── BottomNav.tsx
│   │       │   └── FABMenu.tsx
│   │       ├── inputs/
│   │       │   ├── Checkbox.tsx
│   │       │   ├── DatePicker.tsx
│   │       │   ├── TimePicker.tsx
│   │       │   ├── DurationPicker.tsx
│   │       │   ├── DayPicker.tsx
│   │       │   └── CatPicker.tsx
│   │       ├── overlays/
│   │       │   ├── PopupShell.tsx
│   │       │   ├── Popups.tsx
│   │       │   ├── ConfirmDialog.tsx
│   │       │   └── SettingsPopup.tsx
│   │       └── timeline/
│   │           ├── Timeline.tsx
│   │           └── MobileTimeline.tsx
│   │
│   └── api/
│       ├── auth/google/
│       │   ├── route.ts                    Initiate Google OAuth
│       │   ├── callback/route.ts           Handle OAuth callback, store tokens
│       │   └── disconnect/route.ts         Revoke access, delete tokens
│       └── calendar/route.ts               Fetch GCal events with auto token refresh
│
├── lib/
│   ├── db.ts                               All Supabase queries + repeat event logic + helpers
│   └── supabase.ts                         Supabase client initialization
│
├── public/
│   ├── logo.png
│   ├── apple-touch-icon.png
│   └── fonts/                              Custom Progress font family variants
│
├── next.config.ts
├── package.json
└── .env.local                              (not committed) Supabase + Google credentials
```


## Installation

```bash
git clone https://github.com/KsheerajP/progresstracker.git
cd progresstracker
npm install
```

Create a `.env.local` file:

```
NEXT_PUBLIC_SUPABASE_URL=your_supabase_url
NEXT_PUBLIC_SUPABASE_ANON_KEY=your_supabase_anon_key
GOOGLE_CLIENT_ID=your_google_client_id
GOOGLE_CLIENT_SECRET=your_google_client_secret
NEXT_PUBLIC_APP_URL=http://localhost:3000
```

```bash
npm run dev     # → http://localhost:3000
```
