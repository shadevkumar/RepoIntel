# RepoIntel Data Flow

This page explains how data moves through the frontend.

## Short Version

1. The user enters a GitHub repository URL on `/`.
2. The frontend validates that it looks like a GitHub URL.
3. The frontend sends a `POST` request to the backend.
4. The backend returns a repository report.
5. The frontend saves the report in `localStorage`.
6. The frontend navigates to `/results`.
7. Results and metrics pages read the saved report.

## API Contract

The frontend calls:

```text
POST ${NEXT_PUBLIC_API_URL}/analyze
```

The request body must be:

```json
{
  "repo_url": "https://github.com/owner/repo"
}
```

Example:

```json
{
  "repo_url": "https://github.com/octocat/Hello-World"
}
```

The backend returns a repository report object. The frontend type for this report is defined in `app/components/Dashboard.tsx` as `RepoReport`.

Common mistake: do not rename `repo_url` to `repoUrl` in the API request. The backend expects `repo_url`.

## Backend URL

The backend base URL comes from this environment variable:

```text
NEXT_PUBLIC_API_URL
```

In local development, `.env.local` should usually contain:

```bash
NEXT_PUBLIC_API_URL=http://localhost:8000
```

The code also has a fallback:

```ts
const apiUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
```

The `NEXT_PUBLIC_` prefix is important. In Next.js, browser-side environment variables must use this prefix.

Common mistake: `API_URL=http://localhost:8000` will not be available to browser code. Use `NEXT_PUBLIC_API_URL`.

## Submit Flow In The Home Page

The submit logic lives in `app/page.tsx`.

Simplified version:

```ts
const res = await fetch(`${apiUrl}/analyze`, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ repo_url: repo }),
});
```

Important details:

- `fetch` sends the network request.
- `method: "POST"` means the frontend is sending data to the backend.
- `headers` tells the backend the body is JSON.
- `JSON.stringify` converts a JavaScript object into JSON text.

## Saving The Report

After the backend returns data, the frontend saves it:

```ts
localStorage.setItem("repoIntelReport", JSON.stringify(data));
```

This stores the report in the browser under the key:

```text
repoIntelReport
```

Results and metrics pages use the same key to load the report.

Common mistake: changing the key in one page but not the others will break the dashboard. If the key changes, every reader and writer must be updated together.

## Navigating To Results

After saving the report, the home page navigates to `/results`:

```ts
router.push("/results");
```

`router` comes from Next.js:

```ts
const router = useRouter();
```

This changes the page without a full browser reload.

## Results Page Loading

The results page reads from `localStorage` inside `useEffect`.

Simplified version:

```ts
useEffect(() => {
  const storedReport = localStorage.getItem("repoIntelReport");
  if (storedReport) {
    setReport(JSON.parse(storedReport));
  }
}, []);
```

`useEffect` is used because `localStorage` exists only in the browser.

Common mistake: do not read `localStorage` in a server component. Pages that use `localStorage` need `"use client";`.

## Error And Loading States

The home page uses state to control the user experience:

- `loading`: disables the form and changes the button label to `Analyzing...`.
- `error`: shows a visible error message.
- `currentStep`: updates the progress card while the backend is working.

Good frontend changes should preserve these states. A polished interface should still make it clear when the app is working, finished, or blocked by an error.
