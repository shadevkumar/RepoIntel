"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import type { RepoReport, CategoryScore } from "../../components/Dashboard";

export default function CodeQualityMetrics() {
  const [report, setReport] = useState<RepoReport | null>(null);
  const [loading, setLoading] = useState(true);
  const router = useRouter();

  useEffect(() => {
    // Get report data from localStorage
    try {
      const storedReport = localStorage.getItem("repoIntelReport");
      if (storedReport) {
        const parsedReport = JSON.parse(storedReport);
        setReport(parsedReport);
      } else {
        // No report found, redirect to home after a brief delay
        setTimeout(() => {
          router.push("/");
        }, 1500);
      }
    } catch (error) {
      console.error("Error loading report:", error);
    } finally {
      setLoading(false);
    }
  }, [router]);

  const codeQualityData = report?.categories?.code_quality;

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
            <div className="flex items-center mb-8">
              <Link href="/results" className="text-[var(--text-secondary)] hover:text-[var(--text-primary)] flex items-center mr-4">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M19 12H5M12 19l-7-7 7-7" />
                </svg>
                <span className="ml-1">Back to Dashboard</span>
              </Link>
              <h1 className="text-3xl font-bold">Code Quality Metrics</h1>
            </div>
            
            {/* Navigation tabs for detailed metrics */}
            <div className="mb-8 overflow-x-auto">
              <div className="flex space-x-2 border-b border-[var(--border)] py-1">
                <Link href="/results" className="nav-link">Overview</Link>
                <Link href="/metrics/code-quality" className="nav-link nav-link-active">Code Quality</Link>
                <Link href="/metrics/dependencies" className="nav-link">Dependencies</Link>
                <Link href="/metrics/security" className="nav-link">Security</Link>
                <Link href="/metrics/community" className="nav-link">Community</Link>
                <Link href="/metrics/documentation" className="nav-link">Documentation</Link>
              </div>
            </div>
            
            {codeQualityData ? (
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                {/* Main score card */}
                <div className="lg:col-span-1">
                  <div className="card p-6 flex flex-col items-center">
                    <div className="text-5xl font-bold" style={{ color: getScoreColor(codeQualityData.grade) }}>
                      {codeQualityData.grade}
                    </div>
                    <div className="text-2xl font-semibold mt-2">{codeQualityData.score}/100</div>
                    <div className="w-full h-3 bg-[var(--bg-secondary)] rounded-full mt-4 overflow-hidden">
                      <div 
                        className="h-full rounded-full" 
                        style={{ 
                          width: `${codeQualityData.score}%`,
                          backgroundColor: getScoreColor(codeQualityData.grade)
                        }}
                      />
                    </div>
                    <div className="text-sm text-[var(--text-muted)] mt-2">
                      Code quality score
                    </div>
                    
                    <div className="mt-6 w-full">
                      <h3 className="text-sm text-[var(--text-muted)] uppercase tracking-wider mb-3">Summary</h3>
                      <p className="text-[var(--text-secondary)]">
                        {getSummaryByGrade(codeQualityData.grade)}
                      </p>
                    </div>
                  </div>
                </div>
                
                {/* Findings and Suggestions */}
                <div className="lg:col-span-2 grid grid-cols-1 gap-6">
                  {/* Findings */}
                  <div className="card p-6">
                    <h2 className="text-xl font-semibold mb-4 flex items-center">
                      <svg width="20" height="20" className="mr-2 text-[var(--accent-yellow)]" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                        <path d="M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z"></path>
                        <line x1="12" y1="9" x2="12" y2="13"></line>
                        <line x1="12" y1="17" x2="12.01" y2="17"></line>
                      </svg>
                      Findings
                    </h2>
                    <ul className="space-y-3">
                      {codeQualityData.findings.map((finding, index) => (
                        <li key={index} className="flex items-start">
                          <span className="text-[var(--text-muted)] mr-2 mt-1">•</span>
                          <span className="text-[var(--text-secondary)]">{finding}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                  
                  {/* Suggestions */}
                  <div className="card p-6">
                    <h2 className="text-xl font-semibold mb-4 flex items-center">
                      <svg width="20" height="20" className="mr-2 text-[var(--accent-green)]" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                        <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"></polygon>
                      </svg>
                      Suggestions for Improvement
                    </h2>
                    <ul className="space-y-3">
                      {codeQualityData.suggestions.map((suggestion, index) => (
                        <li key={index} className="flex items-start">
                          <span className="text-[var(--accent-green)] mr-2 mt-1">→</span>
                          <span className="text-[var(--text-secondary)]">{suggestion}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                  
                  {/* Best Practices */}
                  <div className="card p-6">
                    <h2 className="text-xl font-semibold mb-4 flex items-center">
                      <svg width="20" height="20" className="mr-2 text-[var(--accent-blue)]" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                        <path d="M22 11.08V12a10 10 0 11-5.93-9.14"></path>
                        <polyline points="22 4 12 14.01 9 11.01"></polyline>
                      </svg>
                      Best Practices
                    </h2>
                    <ul className="space-y-3">
                      <li className="flex items-start">
                        <span className="text-[var(--accent-blue)] mr-2 mt-1">•</span>
                        <span className="text-[var(--text-secondary)]">Use consistent naming conventions across the codebase.</span>
                      </li>
                      <li className="flex items-start">
                        <span className="text-[var(--accent-blue)] mr-2 mt-1">•</span>
                        <span className="text-[var(--text-secondary)]">Implement automated testing with good coverage.</span>
                      </li>
                      <li className="flex items-start">
                        <span className="text-[var(--accent-blue)] mr-2 mt-1">•</span>
                        <span className="text-[var(--text-secondary)]">Utilize linting tools to enforce code style guidelines.</span>
                      </li>
                      <li className="flex items-start">
                        <span className="text-[var(--accent-blue)] mr-2 mt-1">•</span>
                        <span className="text-[var(--text-secondary)]">Keep functions small and focused on a single responsibility.</span>
                      </li>
                      <li className="flex items-start">
                        <span className="text-[var(--accent-blue)] mr-2 mt-1">•</span>
                        <span className="text-[var(--text-secondary)]">Document complex logic and edge cases.</span>
                      </li>
                    </ul>
                  </div>
                </div>
              </div>
            ) : (
              <div className="card p-6 text-center">
                <p className="text-[var(--text-secondary)]">No code quality metrics available for this repository.</p>
              </div>
            )}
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

// Helper functions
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

function getSummaryByGrade(grade: string): string {
  const gradeSummaries: Record<string, string> = {
    'A': 'Excellent code quality with best practices implemented. The codebase is well-structured, consistent, and maintained.',
    'B': 'Good code quality with minor areas for improvement. Most best practices are followed with some inconsistencies.',
    'C': 'Average code quality with several areas for improvement. Some best practices are followed, but consistency could be better.',
    'D': 'Below average code quality with significant areas for improvement. Many best practices are not being followed.',
    'F': 'Poor code quality with major issues. The codebase requires substantial refactoring and improvement.'
  };
  
  return gradeSummaries[grade] || 'No summary available for this code quality grade.';
}