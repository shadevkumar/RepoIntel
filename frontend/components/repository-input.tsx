"use client";

import { FormEvent, useState } from "react";
import type { Route } from "next";
import { useRouter } from "next/navigation";

import { GitHubIcon } from "@/components/github-icon";
import { parseGitHubRepository } from "@/lib/github/repository-reference";

interface RepositoryInputProps {
  compact?: boolean;
  initialValue?: string;
}

export function RepositoryInput({
  compact = false,
  initialValue = "",
}: RepositoryInputProps) {
  const router = useRouter();
  const [value, setValue] = useState(initialValue);
  const [error, setError] = useState<string | null>(null);

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const repository = parseGitHubRepository(value);
    if (!repository) {
      setError("Enter a GitHub URL or an owner/repository name.");
      return;
    }

    setError(null);
    router.push(
      `/repositories/${repository.owner}/${repository.name}` as Route,
    );
  }

  return (
    <form
      className={
        compact ? "repository-form repository-form-compact" : "repository-form"
      }
      onSubmit={submit}
    >
      <div className="repository-field">
        <GitHubIcon width={19} height={19} />
        <label
          className="sr-only"
          htmlFor={compact ? "repository-compact" : "repository"}
        >
          GitHub repository
        </label>
        <input
          id={compact ? "repository-compact" : "repository"}
          autoComplete="url"
          spellCheck={false}
          placeholder="github.com/owner/repository"
          value={value}
          onChange={(event) => setValue(event.target.value)}
          aria-invalid={Boolean(error)}
          aria-describedby={
            error
              ? `${compact ? "repository-compact" : "repository"}-error`
              : undefined
          }
        />
        <button type="submit">
          {compact ? "Refresh" : "Understand repository"}
          <span aria-hidden="true">→</span>
        </button>
      </div>
      {error ? (
        <p
          id={`${compact ? "repository-compact" : "repository"}-error`}
          className="field-error"
          role="alert"
        >
          {error}
        </p>
      ) : null}
    </form>
  );
}
