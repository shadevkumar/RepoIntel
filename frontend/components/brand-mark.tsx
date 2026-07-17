import Link from "next/link";

export function BrandMark() {
  return (
    <Link href="/" className="brand-mark" aria-label="RepoIntel home">
      <span className="brand-glyph" aria-hidden="true">
        <i />
        <i />
        <i />
        <i />
      </span>
      <span>RepoIntel</span>
    </Link>
  );
}
