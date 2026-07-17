"use client";

import React from "react";

interface Props {
  fileTypes: Record<string, number>;
}

export default function FileTypeChart({ fileTypes }: Props) {
  // Get the file types sorted by count (highest first)
  const entries = Object.entries(fileTypes)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 10); // Show top 10 file types
  
  // Calculate total files for percentages
  const totalFiles = entries.reduce((sum, [, count]) => sum + count, 0);
  
  // Color palette for different file types
  const colorMap: Record<string, string> = {
    js: "#f7df1e",    // JavaScript - yellow
    jsx: "#61dafb",   // React - light blue
    ts: "#3178c6",    // TypeScript - blue
    tsx: "#3178c6",   // TypeScript - blue
    py: "#3776ab",    // Python - blue
    rb: "#cc342d",    // Ruby - red
    go: "#00add8",    // Go - light blue
    java: "#ea2d2e",  // Java - red
    php: "#777bb4",   // PHP - purple
    css: "#264de4",   // CSS - blue
    scss: "#cc6699",  // SCSS - pink
    html: "#e34c26",  // HTML - orange
    md: "#083fa1",    // Markdown - navy
    json: "#292929",  // JSON - dark gray
    yaml: "#cb171e",  // YAML - red
    yml: "#cb171e",   // YML - red
    xml: "#f36f00",   // XML - orange
    svg: "#ffb13b",   // SVG - amber
    sh: "#4eaa25",    // Shell - green
    sql: "#e38c00",   // SQL - amber
    c: "#555555",     // C - gray
    cpp: "#f34b7d",   // C++ - pink
    cs: "#178600",    // C# - green
    rs: "#dea584",    // Rust - orange
    toml: "#9c4221",  // TOML - brown
    graphql: "#e10098", // GraphQL - pink
    swift: "#f05138", // Swift - orange
    kt: "#a97bff",    // Kotlin - purple
    // Add more as needed
  };
  
  // Get color for file extension or fall back to gray
  const getColor = (ext: string): string => {
    return colorMap[ext.toLowerCase()] || "var(--text-muted)";
  };

  return (
    <div className="bg-[var(--bg-card)] border border-[var(--border)] rounded-2xl p-5">
      <h3 className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)] mb-4">
        File Types
      </h3>
      
      <div className="space-y-2.5">
        {entries.map(([ext, count]) => {
          const percentage = Math.round((count / totalFiles) * 100);
          return (
            <div key={ext} className="flex flex-col">
              <div className="flex justify-between items-center mb-1">
                <div className="flex items-center">
                  <div 
                    className="w-2.5 h-2.5 rounded-full mr-2" 
                    style={{ backgroundColor: getColor(ext) }}
                  />
                  <span className="text-xs font-mono">
                    {ext || "no_ext"}
                  </span>
                </div>
                <div className="text-xs text-[var(--text-muted)]">
                  {count} ({percentage}%)
                </div>
              </div>
              <div className="h-1.5 rounded-full w-full bg-[var(--bg-secondary)] overflow-hidden">
                <div 
                  className="h-full rounded-full transition-all duration-500"
                  style={{ 
                    width: `${percentage}%`,
                    backgroundColor: getColor(ext)
                  }}
                />
              </div>
            </div>
          );
        })}
      </div>
      
      {Object.keys(fileTypes).length > 10 && (
        <div className="mt-3 text-xs text-[var(--text-muted)] text-center">
          +{Object.keys(fileTypes).length - 10} more file types
        </div>
      )}
    </div>
  );
}
