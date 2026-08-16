# Game Systems Sandbox — Frontend

A polished Next.js dashboard for the Game Systems Sandbox API: interactive
controls for every simulator (combat, Monte Carlo, loot, XP, economy), an A/B
balance-comparison view, and a JSON preset library with import/export — all
backed by `recharts` visualizations.

Built with **Next.js 14 (App Router) · React 18 · TypeScript · Tailwind ·
lucide-react · recharts**. Tested with **Vitest + @testing-library/react** and
**Playwright**.

Final corrective verification captured **39 passing Vitest tests**, lint, TypeScript, and a
production build with 11 static routes. The post-isolated-port Chromium run reached
the smoke specs but did not return a final status within the bounded wait, so local
browser smoke is not claimed green. Docker was unavailable locally.

---

## Quick start

```bash
cd frontend
npm ci
npm run dev          # http://localhost:3000
```

The dashboard is **live-first**: it calls the FastAPI backend at
`NEXT_PUBLIC_API_URL` (default `http://localhost:8000`). To run the backend (from
the repo root):

```bash
uvicorn src.main:app --reload      # serves on :8000
```

> The simulator endpoints need a Node/`tsx` runtime on the backend to execute the
> TypeScript runners — see the project root `README.md`.

---

## Demo mode (no backend required)

Every view is fully explorable with **no backend running**. The app re-implements
the core simulator math in the browser (a faithful port of `src/simulators/*.ts`)
and uses it as a fallback:

- **Live-first** — each request hits the real API first.
- **Connection error → demo fallback.** If the backend is unreachable (network
  error / server down), the view transparently renders bundled demo results and
  shows a visible **"Demo mode"** badge.
- **Real HTTP errors are surfaced, not masked.** A genuine `4xx`/`5xx` response
  (e.g. a `422` validation error) renders a proper error state with the status.
- **Malformed responses, aborts, and client errors are surfaced.** Demo fallback
  is reserved for a `fetch()` connection failure, not successful responses that
  contain invalid JSON or unexpected application exceptions.
- **Writes in demo mode show a "demo — not persisted" notice** (e.g. saving a
  preset while offline).

To keep browser-local work responsive, demo mode executes at most **5,000 Monte
Carlo fights** and **200,000 loot rolls** per request. The result shows the number
actually executed. The live API keeps its documented 100,000-fight and
1,000,000-roll validation limits.

Because demo data is computed from your actual inputs, sliders and forms move the
charts even with no server. To see it: just `npm run dev` without starting the
API, or stop the API mid-session.

---

## Environment

| Variable              | Default                 | Description                                   |
| --------------------- | ----------------------- | --------------------------------------------- |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | Base URL of the FastAPI backend (browser-side) |

Copy `.env.example` to `.env.local` to override:

```bash
cp .env.example .env.local
```

---

## Pages & endpoints consumed

| Route          | Backend endpoint              | What it shows                                            |
| -------------- | ----------------------------- | ------------------------------------------------------- |
| `/combat`      | `POST /simulate/combat`       | Single-round resolution (dodge / crit / damage) + HP bar |
| `/monte-carlo` | `POST /simulate/monte-carlo`  | Win-rate split, outcome bar + pie, avg fight length      |
| `/loot`        | `POST /simulate/loot`         | Observed vs. intended drop-rate histogram + raw counts   |
| `/xp`          | `POST /simulate/xp`           | Cumulative XP curve (area) + per-level cost (bars)       |
| `/economy`     | `POST /simulate/economy`      | Price index, avg wealth, minted-vs-burned over rounds    |
| `/balance`     | `POST /balance/compare`       | Config A vs B side-by-side, win-rate delta + verdict     |
| `/presets`     | `GET/POST /presets`, `config/*` | Load / save / import / export JSON configs             |

---

## Scripts

```bash
npm run dev        # dev server
npm run build      # production build
npm start          # serve the production build
npm run lint       # ESLint (non-interactive)
npm test           # vitest (component + lib tests; pass with NO backend)
npm run test:e2e   # playwright smoke tests over the demo-mode UI
npx tsc --noEmit   # type-check
```

### Testing notes

- **Component / unit tests** (`tests/`) render pages and components against the
  demo fallback (fetch stubbed to fail), so the whole suite passes offline.
- **Playwright** (`e2e/smoke.spec.ts`) drives the demo-mode UI end to end. The
  config auto-starts `npm run dev`; install Chromium first with
  `npx playwright install chromium`.

---

## Docker (optional, not locally executed in finalization)

A `web` service is wired into the repo-root `docker-compose.yml`:

```bash
docker compose up web      # http://localhost:3000 (dev target, hot reload)
```

The multi-stage `Dockerfile` installs the production image with
`npm ci --omit=dev`; its runtime does not copy test or build tooling.

The Docker/Compose path is optional infrastructure. The delivered developer UI does
not require it: `npm run dev` works with browser-local demo data and needs no auth,
hosted experiment service, or external telemetry endpoint.
