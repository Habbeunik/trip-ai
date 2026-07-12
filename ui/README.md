# TripMind UI

Next.js chat frontend for the TripMind planner API — animated splash, travel-themed chat shell, composable components.

## Prerequisites

- Node.js 20+ and npm
- TripMind API (optional for now — chat uses local placeholder replies)

## Setup

```bash
cd ui
npm install
cp .env.example .env.local   # optional — for API proxy when wired up
```

## Run

```bash
npm run dev
```

Open http://localhost:3000

You'll see an animated splash (skipped on repeat visits in the same session), then the chat welcome screen with starter trip cards.

## Component architecture

```
src/
├── app/                    # Next.js App Router
├── components/
│   ├── app/                # Top-level orchestration
│   │   └── app-gate.tsx    # Splash → chat handoff
│   ├── splash/             # Splash screen + route animation
│   ├── travel/             # Shared travel chrome (background, avatar, journey strip)
│   ├── chat/               # Chat UI (shell, messages, input, welcome)
│   └── ui/                 # Primitives (button, avatar, textarea, scroll-area, card)
├── hooks/
│   ├── use-splash-gate.ts  # Splash timing + sessionStorage
│   └── use-chat.ts         # Message state (API-ready)
├── lib/
│   ├── constants.ts        # Agent copy, starter trips, journey phases
│   └── utils.ts            # cn() helper
└── types/
    └── chat.ts             # Shared TypeScript types
```

**Data flow:** `AppGate` → `useSplashGate` + `useChat` → `ChatShell` → header / welcome or messages / input.

## API proxy (when integrating)

Browser requests to `/api/tripmind/*` rewrite to the FastAPI server (default `http://127.0.0.1:8000/*`):

```env
TRIPMIND_API_URL=http://127.0.0.1:8000
```

## Scripts

| Command | Description |
|---------|-------------|
| `npm run dev` | Dev server on port 3000 |
| `npm run build` | Production build |
| `npm run start` | Run production build |
| `npm run lint` | ESLint |

## Stack

- Next.js 15 (App Router) + React 19 + TypeScript
- Tailwind CSS 4
- Framer Motion (splash, messages, micro-interactions)
- Radix UI primitives + Lucide icons
- Plus Jakarta Sans (Google Font)
