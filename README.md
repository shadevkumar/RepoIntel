# RepoIntel Frontend

RepoIntel is a Next.js frontend for analyzing public GitHub repositories. A user enters a GitHub repository URL, the frontend sends that URL to the RepoIntel backend, and the returned report is shown in the dashboard and metrics pages.

This repository contains the frontend application only. The Python FastAPI backend lives outside this Next.js app.

## Tech Stack

- Next.js 16
- React 19
- TypeScript
- Tailwind CSS v4
- shadcn UI components
- Framer Motion for small UI animations

## Quick Start

Install dependencies:

```bash
npm install
```

Create or update `.env.local`:

```bash
NEXT_PUBLIC_API_URL=http://localhost:8000
```

Run the frontend:

```bash
npm run dev -- -p 3001
```

Open:

```text
http://localhost:3001
```

Build the app:

```bash
npm run build
```

## Frontend Docs

Begin with the onboarding guide:

- [Frontend onboarding docs](docs/README.md)

The docs explain the app flow, the Next.js project structure, basic React and TypeScript concepts, styling with Tailwind, and how the frontend connects to the backend API.
