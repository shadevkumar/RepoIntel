import Link from "next/link";

export function BrandMark() {
  return (
    <Link href="/" className="brand-mark" aria-label="RepoIntel home">
      <span>Repo</span>
      <em>Intel</em>
    </Link>
  );
}
