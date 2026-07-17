"use client";

import React, { useEffect } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { useStoredReport } from "@/lib/useStoredReport";

// Define metric categories and their details
const metricCategories = [
  {
    id: "code-quality",
    name: "Code Quality",
    icon: "M10 20l4-16m4 4l4 4-4 4M6 16l-4-4 4-4",
    color: "var(--accent-green)",
    detailAvailable: true,
    description: "Analyze code structure, patterns, complexity, and adherence to best practices"
  },
  {
    id: "dependencies",
    name: "Dependencies",
    icon: "M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z",
    color: "var(--accent-blue)",
    detailAvailable: true,
    description: "Evaluate dependency health, security vulnerabilities, and supply chain risks"
  },
  {
    id: "security",
    name: "Security",
    icon: "M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z",
    color: "var(--accent-red)",
    detailAvailable: false,
    description: "Detect security vulnerabilities, unsafe practices, and potential attack vectors"
  },
  {
    id: "community",
    name: "Community",
    icon: "M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0z",
    color: "var(--accent-purple)",
    detailAvailable: false,
    description: "Measure community engagement, contribution metrics, and project popularity"
  },
  {
    id: "documentation",
    name: "Documentation",
    icon: "M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z",
    color: "var(--accent-yellow)",
    detailAvailable: false,
    description: "Evaluate documentation quality, completeness, and readability"
  },
  {
    id: "devops",
    name: "DevOps",
    icon: "M19.428 15.428a2 2 0 00-1.022-.547l-2.387-.477a6 6 0 00-3.86.517l-.318.158a6 6 0 01-3.86.517L6.05 15.21a2 2 0 00-1.806.547M8 4h8l-1 1v5.172a2 2 0 00.586 1.414l5 5c1.26 1.26.367 3.414-1.415 3.414H4.828c-1.782 0-2.674-2.154-1.414-3.414l5-5A2 2 0 009 10.172V5L8 4z",
    color: "var(--accent-blue)",
    detailAvailable: false,
    description: "Review CI/CD practices, testing strategies, and deployment automation"
  }
];

export default function Metrics() {
  const { report, loading } = useStoredReport();
  const router = useRouter();

  useEffect(() => {
    if (loading || report) return;
    const redirect = window.setTimeout(() => router.push("/"), 1500);
    return () => window.clearTimeout(redirect);
  }, [loading, report, router]);

  return (
    <main className="min-h-screen flex flex-col">
      {/* Navbar */}
      <header className="glass-effect fixed top-0 left-0 right-0 z-10 py-4 px-6">
        <div className="max-w-7xl mx-auto flex items-center justify-between">
          <h1 className="text-xl font-semibold">
            <Link href="/">
              <span className="bg-clip-text text-transparent bg-gradient-to-r from-[var(--accent-blue)] via-[var(--accent-purple)] to-[var(--accent-green)]">
                RepoIntel
              </span>
            </Link>
          </h1>
          <nav>
            <ul className="flex items-center space-x-1">
              <li><Link href="/" className="nav-link">Home</Link></li>
              <li><Link href="/results" className="nav-link">Dashboard</Link></li>
              <li><Link href="/metrics" className="nav-link nav-link-active">Metrics</Link></li>
            </ul>
          </nav>
        </div>
      </header>

      <div className="container mx-auto px-4 pt-28 pb-16">
        {loading ? (
          <div className="flex items-center justify-center h-64">
            <div className="flex flex-col items-center">
              <div className="animate-spin h-10 w-10 rounded-full border-4 border-[var(--accent-blue)] border-t-transparent mb-4"></div>
              <p className="text-[var(--text-secondary)]">Loading repository data...</p>
            </div>
          </div>
        ) : report ? (
          <div className="animate-fade-in">
            <div className="mb-8 flex flex-col gap-5 sm:flex-row sm:items-center sm:justify-between">
              <div className="min-w-0">
                <h1 className="text-3xl font-bold mb-2">Detailed Metrics</h1>
                <div className="flex flex-wrap items-center gap-y-2">
                  <Link href="/results" className="text-[var(--text-secondary)] hover:text-[var(--text-primary)] flex items-center">
                    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="mr-1">
                      <path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"></path>
                      <polyline points="9 22 9 12 15 12 15 22"></polyline>
                    </svg>
                    <span>Back to Dashboard</span>
                  </Link>
                  <span className="mx-2 text-[var(--text-muted)]">•</span>
                  <a 
                    href={report.repo_url} 
                    target="_blank" 
                    rel="noopener noreferrer" 
                    className="text-[var(--text-secondary)] hover:text-[var(--text-primary)] flex items-center"
                  >
                    <span>{report.repo_name}</span>
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="ml-1">
                      <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"></path>
                      <polyline points="15 3 21 3 21 9"></polyline>
                      <line x1="10" y1="14" x2="21" y2="3"></line>
                    </svg>
                  </a>
                </div>
              </div>
              
              <div className="flex w-full flex-wrap items-center gap-3 sm:w-auto sm:flex-nowrap">
                <div className="flex min-w-32 flex-1 items-center sm:flex-none">
                  <div 
                    className="w-8 h-8 rounded-full flex items-center justify-center mr-2"
                    style={{ backgroundColor: getScoreColor(report.overall_grade) }}
                  >
                    <span className="text-white font-bold">{report.overall_grade}</span>
                  </div>
                  <div className="text-sm">
                    <div className="font-semibold">{report.overall_score}/100</div>
                    <div className="text-[var(--text-muted)] text-xs">Overall Score</div>
                  </div>
                </div>
                
                <button 
                  className="btn btn-primary w-full justify-center sm:w-auto"
                  onClick={() => window.print()}
                >
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M6 9V2h12v7M6 18H4a2 2 0 01-2-2v-5a2 2 0 012-2h16a2 2 0 012 2v5a2 2 0 01-2 2h-2M6 14h12v8H6v-8z" />
                  </svg>
                  Export Report
                </button>
              </div>
            </div>
            
            {/* Metric Category Cards */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {metricCategories.map((category, index) => {
                const categoryKey = category.id === "code-quality"
                  ? "code_quality"
                  : category.id === "security" || category.id === "dependencies"
                    ? "supply_chain"
                    : category.id;
                const categoryData = report.categories[categoryKey];
                const score = categoryData?.score || 0;
                const grade = categoryData?.grade || 'N/A';
                const destination = category.detailAvailable
                  ? `/metrics/${category.id}`
                  : `/results#category-${categoryKey.replace("_", "-")}`;
                
                return (
                  <Link 
                    href={destination}
                    key={index}
                    className="card card-interactive p-6 flex flex-col animate-slide-up"
                    style={{ animationDelay: `${index * 100}ms` }}
                  >
                    <div className="flex items-center">
                      <div 
                        className="w-12 h-12 rounded-xl flex items-center justify-center mr-4"
                        style={{ backgroundColor: `${category.color}20` }}
                      >
                        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke={category.color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                          <path d={category.icon} />
                        </svg>
                      </div>
                      <div>
                        <h3 className="text-lg font-semibold">{category.name}</h3>
                        <div className="flex items-center">
                          {categoryData ? (
                            <>
                              <div 
                                className="text-lg font-bold mr-2" 
                                style={{ color: getScoreColor(grade) }}
                              >
                                {grade}
                              </div>
                              <div className="text-sm text-[var(--text-secondary)]">
                                ({score}/100)
                              </div>
                            </>
                          ) : (
                            <div className="text-sm text-[var(--text-muted)]">No data available</div>
                          )}
                        </div>
                      </div>
                    </div>
                    
                    <p className="text-[var(--text-secondary)] mt-4 text-sm">
                      {category.description}
                    </p>
                    
                    {categoryData && categoryData.findings && categoryData.findings.length > 0 && (
                      <div className="mt-4">
                        <h4 className="text-xs text-[var(--text-muted)] uppercase tracking-wider mb-2">
                          Key Finding
                        </h4>
                        <p className="text-xs text-[var(--text-secondary)]">
                          {categoryData.findings[0].length > 100 
                            ? `${categoryData.findings[0].substring(0, 100)}...` 
                            : categoryData.findings[0]}
                        </p>
                      </div>
                    )}
                    
                    <div className="mt-auto pt-4 flex items-center text-sm text-[var(--accent-blue)]">
                      <span>{category.detailAvailable ? "View detailed metrics" : "View overview findings"}</span>
                      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="ml-1">
                        <line x1="5" y1="12" x2="19" y2="12"></line>
                        <polyline points="12 5 19 12 12 19"></polyline>
                      </svg>
                    </div>
                  </Link>
                );
              })}
            </div>
          </div>
        ) : (
          <div className="flex flex-col items-center justify-center h-64 text-center">
            <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="text-[var(--text-muted)] mb-4">
              <circle cx="12" cy="12" r="10"></circle>
              <path d="M12 8v4M12 16h.01"></path>
            </svg>
            <h2 className="text-xl font-semibold mb-2">No Report Data Found</h2>
            <p className="text-[var(--text-secondary)] mb-6">Please analyze a repository first to see metrics.</p>
            <Link href="/" className="btn btn-primary">
              Go to Analyzer
            </Link>
          </div>
        )}
      </div>
      
      {/* Footer */}
      <footer className="mt-auto border-t border-[var(--border)] py-8">
        <div className="max-w-6xl mx-auto px-4 flex flex-col md:flex-row justify-between items-center gap-4">
          <div className="text-[var(--text-muted)] text-sm">
            &copy; {new Date().getFullYear()} RepoIntel. All rights reserved.
          </div>
          <div className="flex items-center gap-4">
            <Link href="/privacy" className="text-[var(--text-muted)] text-sm hover:text-[var(--text-secondary)]">Privacy</Link>
            <Link href="/terms" className="text-[var(--text-muted)] text-sm hover:text-[var(--text-secondary)]">Terms</Link>
            <Link href="/contact" className="text-[var(--text-muted)] text-sm hover:text-[var(--text-secondary)]">Contact</Link>
          </div>
        </div>
      </footer>
    </main>
  );
}

// Helper function to get color based on grade
function getScoreColor(grade: string): string {
  const gradeColors: Record<string, string> = {
    'A': 'var(--grade-a)',
    'B': 'var(--grade-b)',
    'C': 'var(--grade-c)',
    'D': 'var(--grade-d)',
    'F': 'var(--grade-f)'
  };
  
  return gradeColors[grade] || 'var(--text-muted)';
}
