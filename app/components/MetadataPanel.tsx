"use client";

import React from "react";

interface Props {
  metadata: Record<string, unknown>;
}

export default function MetadataPanel({ metadata }: Props) {
  // Format a date string to a more readable format
  const formatDate = (value: unknown) => {
    if (typeof value !== "string" || !value) return "—";
    try {
      const date = new Date(value);
      return date.toLocaleDateString("en-US", {
        year: "numeric",
        month: "short",
        day: "numeric"
      });
    } catch {
      return value;
    }
  };

  // Format number with commas
  const formatNumber = (value: unknown) => {
    return typeof value === "number" ? value.toLocaleString() : "—";
  };

  // Key metadata to display
  const metadataItems = [
    { label: "Created", value: formatDate(metadata.created_at) },
    { label: "Updated", value: formatDate(metadata.updated_at) },
    { label: "License", value: typeof metadata.license === "string" ? metadata.license : "—" },
    { label: "Stars", value: formatNumber(metadata.stars) },
    { label: "Forks", value: formatNumber(metadata.forks) },
    { label: "Open Issues", value: formatNumber(metadata.open_issues) },
    { label: "Files", value: formatNumber(metadata.total_files) },
    { label: "Dependencies", value: formatNumber(metadata.dependency_count) },
  ];

  // Format topics list
  const topics = Array.isArray(metadata.topics)
    ? metadata.topics.filter((topic): topic is string => typeof topic === "string")
    : [];

  return (
    <div className="bg-[var(--bg-card)] border border-[var(--border)] rounded-2xl p-5">
      <h3 className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)] mb-4">
        Repository Metadata
      </h3>
      
      <div className="grid grid-cols-2 gap-x-4 gap-y-3">
        {metadataItems.map((item) => (
          <div key={item.label} className="flex flex-col">
            <span className="text-xs text-[var(--text-muted)]">{item.label}</span>
            <span className="text-sm">{item.value}</span>
          </div>
        ))}
      </div>
      
      {/* Topics */}
      {topics.length > 0 && (
        <div className="mt-4">
          <span className="text-xs text-[var(--text-muted)]">Topics</span>
          <div className="flex flex-wrap gap-1 mt-1">
            {topics.slice(0, 8).map((topic: string) => (
              <span
                key={topic}
                className="text-xs px-2 py-0.5 bg-[var(--bg-secondary)] rounded-full text-[var(--text-secondary)]"
              >
                {topic}
              </span>
            ))}
            {topics.length > 8 && (
              <span className="text-xs text-[var(--text-muted)]">
                +{topics.length - 8} more
              </span>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
