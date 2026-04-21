# Next.js Project Structure

RepoIntel uses the Next.js App Router. In the App Router, routes are created from folders and `page.tsx` files inside the `app/` directory.

## Route Files

The most important route files are:

| Route | File | Purpose |
| --- | --- | --- |
| `/` | `app/page.tsx` | Home page and analyzer form |
| `/results` | `app/results/page.tsx` | Dashboard after analysis |
| `/metrics` | `app/metrics/page.tsx` | Metrics overview |
| `/metrics/code-quality` | `app/metrics/code-quality/page.tsx` | Code quality details |
| `/metrics/dependencies` | `app/metrics/dependencies/page.tsx` | Dependency risk details |

If a folder contains `page.tsx`, Next.js turns that folder into a URL route.

Common mistake: a file named `page.tsx` matters to routing. A file named `dashboard.tsx` inside `app/results/` would not automatically become `/results`.

## Root Layout

File: `app/layout.tsx`

The root layout wraps every page in the app. RepoIntel uses it for:

- App metadata, including the browser title.
- Fonts from `next/font/google`.
- Global CSS import.
- App-wide UI providers such as `TooltipProvider`.

Simplified structure:

```tsx
export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <TooltipProvider>{children}</TooltipProvider>
      </body>
    </html>
  );
}
```

`children` means "the page that is currently being shown."

## Home Page

File: `app/page.tsx`

The home page is interactive, so it starts with `"use client";`.

It handles:

- Repository URL input.
- Quick example chips.
- Submit validation.
- Backend API request.
- Loading progress state.
- Error display.
- Navigation to `/results`.

This file is the best starting point when learning the app.

## Results And Metrics Pages

Files:

- `app/results/page.tsx`
- `app/metrics/page.tsx`
- `app/metrics/code-quality/page.tsx`
- `app/metrics/dependencies/page.tsx`

These pages read the saved report from `localStorage`. They depend on the home page successfully saving `repoIntelReport` after analysis.

Common mistake: opening `/results` directly in a new browser session may show no data because no report has been saved yet.

## App Components

Folder: `app/components/`

This folder contains project-specific dashboard components, for example:

- `Dashboard.tsx`
- `ScoreGauge.tsx`
- `CategoryCard.tsx`
- `DependencyRiskPanel.tsx`
- `MetadataPanel.tsx`
- `FileTypeChart.tsx`
- `RadarChart.tsx`

These components know about RepoIntel report data and should stay focused on this product.

## UI Components

Folder: `components/ui/`

This folder contains reusable shadcn UI components such as:

- `button.tsx`
- `card.tsx`
- `input.tsx`
- `badge.tsx`
- `tooltip.tsx`

These are lower-level building blocks. They should be changed carefully because many pages may use them.

## Utility Functions

File: `lib/utils.ts`

This file contains shared utility code. In this project, it includes the `cn` helper used to combine CSS class names.

Common mistake: if a visual change can be made with a class name in one page, do not change a shared UI component or utility first. Shared files affect more of the app.

## Global Styling

File: `app/globals.css`

This file imports Tailwind CSS and defines RepoIntel theme variables such as:

- `--bg-primary`
- `--text-primary`
- `--text-secondary`
- `--accent-blue`
- `--border`

It also defines shared classes such as `nav-link`, `btn`, `card`, and `glass-effect`.
