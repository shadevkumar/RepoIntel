# Styling And Tailwind

RepoIntel uses Tailwind CSS v4, CSS variables, and shadcn UI components. The current design direction is a minimal dark product interface with neutral surfaces and one soft blue accent.

## Tailwind CSS

Tailwind styles are written as class names directly in JSX.

Example from `app/page.tsx`:

```tsx
<div className="mx-auto w-full max-w-6xl px-4 py-16 sm:px-6">
  ...
</div>
```

This means:

- `mx-auto`: center the element horizontally.
- `w-full`: use the full available width.
- `max-w-6xl`: stop the content from becoming too wide.
- `px-4`: add horizontal padding.
- `py-16`: add vertical padding.
- `sm:px-6`: use larger horizontal padding on small screens and above.

Common mistake: Tailwind class names are not random text. Each class maps to a CSS rule.

## Responsive Classes

Tailwind responsive prefixes apply styles at different screen sizes.

Example:

```tsx
<div className="flex flex-col gap-2 sm:flex-row">
  ...
</div>
```

This means:

- On mobile, use a vertical column.
- On `sm` screens and larger, use a horizontal row.

Common mistake: always check mobile when changing layout classes. A desktop-only fix can create mobile overflow.

## CSS Variables

RepoIntel defines design tokens in `app/globals.css`.

Example:

```css
:root {
  --bg-primary: #090b10;
  --text-primary: #f5f7fb;
  --text-secondary: #a7b1c2;
  --accent-blue: #8aa8ff;
  --border: rgba(255, 255, 255, 0.08);
}
```

These variables keep the visual system consistent. Components use them like this:

```tsx
className="bg-[var(--bg-primary)] text-[var(--text-primary)]"
```

Common mistake: avoid adding many one-off colors. Prefer existing variables unless a new token is truly needed.

## Shared Classes

`app/globals.css` also defines shared classes such as:

- `nav-link`
- `nav-link-active`
- `btn`
- `btn-primary`
- `btn-outline`
- `card`
- `glass-effect`

These classes are useful when the same pattern appears in multiple places.

Common mistake: changing a shared class changes every element that uses it. For a one-page visual adjustment, prefer editing that page's class names first.

## shadcn UI Components

The folder `components/ui/` contains shadcn UI building blocks. RepoIntel uses components such as:

- `Button`
- `Input`
- `Card`
- `Badge`
- `TooltipProvider`

Example from `app/page.tsx`:

```tsx
<Button
  type="submit"
  disabled={loading}
  className="h-14 rounded-[20px] bg-[var(--accent-blue)] px-6"
>
  {loading ? "Analyzing..." : "Analyze repository"}
</Button>
```

The component provides the base behavior. The `className` adds the product-specific visual style.

## Design Rules For This App

Keep the current product direction consistent:

- Use mostly dark neutrals.
- Use soft blue as the main accent.
- Avoid rainbow gradients.
- Avoid heavy glow effects.
- Keep text hierarchy clear.
- Use enough spacing for readability.
- Keep cards and panels quiet.
- Keep important controls easy to identify.

## Decorative Layers

Some visual layers are decorative only. They should not block clicks.

Example:

```tsx
<div className="pointer-events-none absolute inset-0 ..." />
```

`pointer-events-none` means the decorative layer cannot intercept mouse clicks.

Common mistake: an absolute overlay without `pointer-events-none` can sit above buttons and make the UI feel broken.

## When To Edit Which File

Use this order:

1. Edit the page file if the change is only for one page.
2. Edit a project component in `app/components/` if the change belongs to a dashboard or metrics section.
3. Edit `components/ui/` only if the base reusable component itself needs to change.
4. Edit `app/globals.css` only for global tokens or shared classes.

This order keeps changes small and reduces accidental regressions.
