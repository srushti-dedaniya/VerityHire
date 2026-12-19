# VerityHire — Frontend

React + TypeScript + Vite + Tailwind CSS v4 frontend serving four route groups:

- **Public** (`/`, `/about`, `/features`, `/contact`)
- **Auth** (`/login`, `/register`, `/select-role`, `/forgot-password`, `/reset-password`)
- **Student Portal** (`/student/*`)
- **HR Portal** (`/hr/*`)

## Tailwind CSS Note

This project uses **Tailwind CSS v4** with the `@tailwindcss/vite` plugin, so no `tailwind.config.ts` file is required. Design tokens live in `src/styles/theme.css`.

## Local Development (Windows PowerShell)

```powershell
cd Frontend
npm install
npm run dev
```

Available scripts:

- `npm run dev` — Start Vite dev server at `http://localhost:5173`
- `npm run build` — Type-check and build production bundle to `dist/`
- `npm run typecheck` — Run TypeScript type checking
- `npm run preview` — Preview built production bundle locally

## Environment Variables

Copy `.env.example` to `.env`:

- `VITE_APP_NAME` — Application display name
- `VITE_API_BASE_URL` — FastAPI base URL (default: `http://127.0.0.1:8000/api/v1`)
