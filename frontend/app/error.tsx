"use client";

import Link from "next/link";
import { useEffect } from "react";

interface GlobalErrorProps {
  error: Error & { digest?: string };
  reset: () => void;
}

export default function GlobalError({ error, reset }: GlobalErrorProps) {
  useEffect(() => {
    console.error(error);
  }, [error]);

  return (
    <main className="repository-error-page grid-surface">
      <div>
        <span className="alert-mark" aria-hidden="true">
          !
        </span>
        <div>
          <h1>RepoIntel hit an unexpected error.</h1>
          <p>
            You can retry the current view or return to the repository analyzer.
          </p>
          <div className="error-actions">
            <button type="button" onClick={reset}>
              Try again
            </button>
            <Link href="/">Go home</Link>
          </div>
        </div>
      </div>
    </main>
  );
}
