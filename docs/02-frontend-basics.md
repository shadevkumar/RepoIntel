# Frontend Basics Used In This App

This page explains only the frontend concepts needed to understand RepoIntel.

## JavaScript Values

JavaScript stores information in values. A value can be text, a number, a boolean, an object, an array, or a function.

Example from `app/page.tsx`:

```ts
const repoExamples = [
  "octocat/Hello-World",
  "facebook/react",
  "vercel/next.js",
  "tailwindlabs/tailwindcss",
];
```

This creates an array of text values. The home page uses this array to render quick example buttons.

## Functions

A function is a reusable block of logic. In RepoIntel, the analyzer form uses a function to handle submit events.

Simplified example:

```ts
const analyzeRepo = async (e: React.FormEvent) => {
  e.preventDefault();
  // Validate input, call the backend, save the response, then navigate.
};
```

Important parts:

- `async` means the function can wait for network work.
- `e.preventDefault()` stops the browser from refreshing the page.
- The function runs when the user submits the form.

Common mistake: if `preventDefault()` is removed from a form submit handler, the page can refresh before the API call finishes.

## TypeScript

TypeScript is JavaScript with types. A type describes the shape of data.

Example from `app/components/Dashboard.tsx`:

```ts
export interface RepoReport {
  repo_name: string;
  repo_url: string;
  overall_score: number;
  overall_grade: string;
  summary: string;
  categories: Record<string, CategoryScore>;
  dependency_risk: DependencyRiskReport;
  metadata: Record<string, unknown>;
  analyzed_at: string;
}
```

This says a repository report should have fields such as `repo_name`, `overall_score`, and `dependency_risk`.

Common mistake: TypeScript types help the editor, but they do not change the backend response. If the backend sends a different shape, the UI still needs to handle it correctly.

## JSX

JSX is the HTML-like syntax used inside React components.

Example:

```tsx
<Button type="submit" disabled={loading}>
  {loading ? "Analyzing..." : "Analyze repository"}
</Button>
```

This renders a button. The text changes depending on the `loading` value.

## Components

A component is a reusable piece of UI. In React, components are functions that return JSX.

Example:

```tsx
export default function Home() {
  return (
    <main>
      {/* page UI goes here */}
    </main>
  );
}
```

`Home` is the component for the `/` route because it is exported from `app/page.tsx`.

## Props

Props are input values passed from one component to another.

Example from the dashboard:

```tsx
<Dashboard report={report} />
```

The `Dashboard` component receives the `report` prop and uses it to render score cards, metadata, charts, and dependency panels.

Common mistake: a child component should not assume a prop exists unless the parent only renders it after the data is ready.

## State

State is data that can change while the user is using the page.

Example from `app/page.tsx`:

```ts
const [repo, setRepo] = useState("");
const [loading, setLoading] = useState(false);
const [error, setError] = useState<string | null>(null);
```

These state values mean:

- `repo`: the current text in the GitHub URL input.
- `loading`: whether analysis is currently running.
- `error`: the current error message, or `null` if there is no error.

When state changes, React updates the screen.

## Events

Events are user actions such as typing, clicking, or submitting a form.

Example:

```tsx
<Input
  value={repo}
  onChange={(e) => setRepo(e.target.value)}
/>
```

When the user types, `onChange` runs and updates the `repo` state.

## Client Components

Some browser features only work in the browser, not on the server. Examples include:

- `useState`
- `useEffect`
- `localStorage`
- click handlers
- form submit handlers

Files that use these features must start with:

```tsx
"use client";
```

RepoIntel uses client components for interactive pages such as `app/page.tsx` and `app/results/page.tsx`.

Common mistake: if a component uses `useState`, `useEffect`, `localStorage`, or browser events, it needs `"use client";` at the top of the file.
