# Replio (frontend)

Nuxt 4 + Tailwind CSS single-page app for the Replio Flask API.

## Requirements

- Node.js 22.22 or newer (or 24.15+). Check with `node -v`.
- The Replio backend running (default `http://localhost:5000`).

## Run it

1. `npm install` (needs internet, do this at home)
2. Copy `.env.example` to `.env` (only needed if the API is not at `http://localhost:5000/api`)
3. `npm run dev`, then open `http://localhost:3000`

`npm run build` makes a production build. No API keys live in the frontend; the AI key stays in the backend `.env`.

## Pages

- `/login`: log in or create an account (show/hide password, confirm password on sign-up)
- `/verify`: the page the emailed verification link opens
- `/`: public landing page
- `/dashboard`: status counts, filters and message history
- `/new`: paste a customer message and get a drafted reply
- `/enquiries/<id>`: edit the reply, mark it answered, or answer a flagged enquiry
- `/business`: business details and the FAQ list
- `/settings`: theme (light, dark or match device), account email and verification, change password
