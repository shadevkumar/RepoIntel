import Link from "next/link";

export default function NotFound() {
  return (
    <main className="repository-error-page grid-surface">
      <div>
        <span className="alert-mark" aria-hidden="true">
          404
        </span>
        <div>
          <h1>This route does not exist.</h1>
          <p>
            Return to the repository analyzer and choose a real GitHub project.
          </p>
          <Link href="/">Go to RepoIntel</Link>
        </div>
      </div>
    </main>
  );
}
