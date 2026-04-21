# App Overview

RepoIntel is a product interface for reviewing public GitHub repositories. It helps a user quickly understand repository quality, maintenance, dependency risk, and related signals.

The frontend is responsible for the user experience. It does not clone repositories, call the GitHub API directly for analysis, or calculate the final scores. Those tasks belong to the backend.

## Main User Flow

The main flow starts on the home page:

1. The user opens the home page at `/`.
2. The user enters a GitHub repository URL, for example `https://github.com/octocat/Hello-World`.
3. The user submits the analyzer form.
4. The frontend calls the backend API.
5. While the backend is working, the frontend shows an analysis progress card.
6. When the backend returns data, the frontend saves the report in the browser.
7. The frontend navigates to `/results`.
8. The user reviews the dashboard and metric pages.

## Visible Pages

### Home Page

Route: `/`

File: `app/page.tsx`

The home page contains:

- The product navigation.
- The hero section.
- The GitHub repository URL input.
- Quick example chips such as `octocat/Hello-World`.
- The analyzer submit button.
- A quiet progress card that shows analysis steps.
- Links to available metric views.

This is the most important page for the analyzer flow.

### Results Page

Route: `/results`

File: `app/results/page.tsx`

The results page loads the saved report from `localStorage` and renders the dashboard. If no report exists, it shows a fallback message and redirects the user back to the analyzer.

### Metrics Page

Route: `/metrics`

File: `app/metrics/page.tsx`

The metrics page gives the user a category overview. It also reads the saved report from `localStorage`.

### Code Quality Page

Route: `/metrics/code-quality`

File: `app/metrics/code-quality/page.tsx`

This page displays the code quality details from the report.

### Dependencies Page

Route: `/metrics/dependencies`

File: `app/metrics/dependencies/page.tsx`

This page displays dependency and supply-chain risk details from the report.

## Frontend Responsibility

The frontend should:

- Collect user input.
- Validate that the input looks like a GitHub URL.
- Send the request to the backend.
- Show loading and error states.
- Store the backend response.
- Render the dashboard and metric views.
- Keep the UI readable, responsive, and consistent.

The frontend should not:

- Change backend request field names without updating the backend.
- Recalculate the backend analysis in the browser.
- Store secrets in frontend code or `.env.local`.
- Depend on private browser state for core behavior beyond the current `localStorage` report.

Common mistake: changing the visual design is safer than changing the data flow. The analyzer depends on the exact API request and saved report key described in the data flow docs.
