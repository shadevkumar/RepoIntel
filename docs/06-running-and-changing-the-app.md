# Running And Changing The App

This page explains how to run the RepoIntel frontend and make small changes safely.

## Prerequisites

Install:

- Node.js
- npm
- The Python backend dependencies, if you also need to run the backend locally

The frontend is a Next.js app. The backend is a separate FastAPI app.

## Install Frontend Dependencies

From the frontend project folder:

```bash
npm install
```

This installs the packages listed in `package.json`.

## Configure The Backend URL

Create or update `.env.local`:

```bash
NEXT_PUBLIC_API_URL=http://localhost:8000
```

This tells the browser where to send analyzer requests.

Common mistake: after changing `.env.local`, restart the Next.js dev server. Environment variables are read when the server starts.

## Run The Frontend

Run:

```bash
npm run dev -- -p 3001
```

Open:

```text
http://localhost:3001
```

If port `3001` is already in use, choose another port:

```bash
npm run dev -- -p 3002
```

## Run The Backend

The frontend expects the backend to be available at:

```text
http://localhost:8000
```

The backend must expose:

```text
POST /analyze
```

and accept:

```json
{
  "repo_url": "https://github.com/owner/repo"
}
```

This document does not cover backend internals. For frontend work, the important rule is to keep this contract unchanged unless the backend is updated at the same time.

## Test The Main Flow Manually

1. Open `http://localhost:3001`.
2. Click the `octocat/Hello-World` example chip.
3. Click `Analyze repository`.
4. Confirm the button changes to `Analyzing...`.
5. Confirm the progress card updates.
6. Confirm the app navigates to `/results`.
7. Confirm the results page shows `octocat/Hello-World`.

If the page shows no report data, return to `/` and run the analyzer again.

## Make A Small UI Change

Start with a small visible change in `app/page.tsx`.

Example: change the hero supporting sentence, then save the file.

Next.js should update the browser automatically. This is called hot reloading.

After the change, check:

- The page still loads.
- The analyzer form still accepts input.
- The example chips still fill the input.
- The submit button still calls the backend.
- The app still reaches `/results`.

Common mistake: do not change the form field name sent to the backend while making a visual change. The backend expects `repo_url`.

## Run A Production Build

Before considering a change ready, run:

```bash
npm run build
```

This checks that Next.js can compile the app for production.

If the build fails, read the first error carefully. Fix the first clear error before changing unrelated files.

## Debugging Checklist

If the app does not work:

- Check that the frontend dev server is running.
- Check that the backend is running on `http://localhost:8000`.
- Check `.env.local` for `NEXT_PUBLIC_API_URL`.
- Restart the frontend after changing `.env.local`.
- Open the browser console for JavaScript errors.
- Check the Network tab for the `/analyze` request.
- Confirm the request body contains `repo_url`.
- Confirm `localStorage` contains `repoIntelReport` after a successful analysis.

## Files To Avoid For Frontend-Only Work

For ordinary frontend UI changes, avoid editing backend files such as:

- `main.py`
- Python virtual environment folders
- backend dependency files

Frontend-only changes should usually stay inside:

- `app/`
- `components/`
- `lib/`
- `docs/`

Common mistake: changing backend code to fix a frontend styling issue usually creates unnecessary risk. First confirm whether the problem is visual, data-related, or API-related.
