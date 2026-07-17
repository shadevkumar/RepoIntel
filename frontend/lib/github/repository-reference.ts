export interface GitHubRepositoryReference {
  owner: string;
  name: string;
  slug: string;
  url: string;
}

const REPOSITORY_PART = /^[A-Za-z0-9_.-]+$/;

export function parseGitHubRepository(
  value: string,
): GitHubRepositoryReference | null {
  let candidate = value.trim();
  if (!candidate) return null;

  if (/^[^/\s]+\/[^/\s]+$/.test(candidate)) {
    candidate = `https://github.com/${candidate}`;
  } else if (!candidate.includes("://")) {
    candidate = `https://${candidate}`;
  }

  try {
    const parsed = new URL(candidate);
    if (parsed.protocol !== "https:") return null;
    if (!["github.com", "www.github.com"].includes(parsed.hostname))
      return null;

    const parts = parsed.pathname.split("/").filter(Boolean);
    if (parts.length !== 2) return null;

    const owner = parts[0];
    const name = parts[1].endsWith(".git") ? parts[1].slice(0, -4) : parts[1];
    if (!REPOSITORY_PART.test(owner) || !REPOSITORY_PART.test(name))
      return null;

    return {
      owner,
      name,
      slug: `${owner}/${name}`,
      url: `https://github.com/${owner}/${name}`,
    };
  } catch {
    return null;
  }
}
