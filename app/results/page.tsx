"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import Dashboard from "../components/Dashboard";
import type { RepoReport } from "../components/Dashboard";

export default function Results() {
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
              <li><Link href="/results" className="nav-link nav-link-active">Dashboard</Link></li>
              <li><Link href="/metrics" className="nav-link">Metrics</Link></li>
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
            <div className="flex items-center justify-between mb-8">
              <div>
                <h1 className="text-3xl font-bold">{report.repo_name}</h1>
                <a 
                  href={report.repo_url} 
                  target="_blank" 
                  rel="noopener noreferrer"
                  className="text-[var(--text-muted)] hover:text-[var(--accent-blue)] text-sm font-mono transition-colors"
                >
                  {report.repo_url}
                </a>
              </div>
              
              <div className="flex items-center gap-2">
                <Link 
                  href="/"
                  className="btn btn-outline"
                >
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M19 12H5M12 19l-7-7 7-7" />
                  </svg>
                  Analyze Another Repo
                </Link>
                
                <button 
                  className="btn btn-primary"
                  onClick={() => window.print()}
                >
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M6 9V2h12v7M6 18H4a2 2 0 01-2-2v-5a2 2 0 012-2h16a2 2 0 012 2v5a2 2 0 01-2 2h-2M6 14h12v8H6v-8z" />
                  </svg>
                  Export Report
                </button>
              </div>
            </div>
            
            {/* Navigation tabs for detailed metrics */}
            <div className="mb-8 overflow-x-auto">
              <div className="flex space-x-2 border-b border-[var(--border)] py-1">
                <Link href="/results" className="nav-link nav-link-active">Overview</Link>
                <Link href="/metrics/code-quality" className="nav-link">Code Quality</Link>
                <Link href="/metrics/dependencies" className="nav-link">Dependencies</Link>
                <Link href="/metrics/security" className="nav-link">Security</Link>
                <Link href="/metrics/community" className="nav-link">Community</Link>
                <Link href="/metrics/documentation" className="nav-link">Documentation</Link>
              </div>
            </div>
            
            <Dashboard report={report} />
          </div>
        ) : (
          <div className="flex flex-col items-center justify-center h-64 text-center">
            <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="text-[var(--text-muted)] mb-4">
              <circle cx="12" cy="12" r="10"></circle>
              <path d="M12 8v4M12 16h.01"></path>
            </svg>
            <h2 className="text-xl font-semibold mb-2">No Report Data Found</h2>
            <p className="text-[var(--text-secondary)] mb-6">Please analyze a repository first to see results.</p>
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