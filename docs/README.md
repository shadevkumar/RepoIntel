# RepoIntel Frontend Onboarding

This folder explains the RepoIntel frontend for a teammate who is new to frontend development, JavaScript, React, Next.js, and Tailwind CSS.

The goal is to make the project understandable enough to run it, make small UI changes, and avoid breaking the analyzer flow.

## Reading Order

1. [App overview](01-app-overview.md)
2. [Frontend basics used in this app](02-frontend-basics.md)
3. [Next.js project structure](03-nextjs-project-structure.md)
4. [RepoIntel data flow](04-repointel-data-flow.md)
5. [Styling and Tailwind](05-styling-and-tailwind.md)
6. [Running and changing the app](06-running-and-changing-the-app.md)

## What This Frontend Does

The frontend gives users an interface for analyzing a public GitHub repository. It does not perform the repository analysis itself. It collects a GitHub URL, sends it to the backend API, stores the returned report in the browser, and displays that report across dashboard and metrics pages.

The most important files are:

- `app/page.tsx`: home page and repository analyzer form.
- `app/results/page.tsx`: dashboard page that reads the saved report.
- `app/metrics/page.tsx`: metric category overview.
- `app/metrics/code-quality/page.tsx`: code quality detail page.
- `app/metrics/dependencies/page.tsx`: dependency detail page.
- `app/globals.css`: global styling, theme variables, and shared classes.
- `app/layout.tsx`: root layout, fonts, metadata, and app-wide providers.

## What To Learn First

Start with the user flow before reading individual components:

1. The user opens `/`.
2. The user enters or selects a GitHub repository URL.
3. The frontend sends the URL to the backend.
4. The backend returns a repository report.
5. The frontend saves the report in `localStorage`.
6. The frontend navigates to `/results`.
7. Dashboard and metrics pages read the saved report and display it.

Common mistake: do not start by changing many components at once. First understand the flow in `app/page.tsx`, then follow the saved report into `app/results/page.tsx`.
