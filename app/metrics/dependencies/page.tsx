"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import type { RepoReport, DependencyRiskReport, DependencyRisk } from "../../components/Dashboard";

export default function DependenciesMetrics() {
  const [report, setReport] = useState<RepoReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<"all" | "critical" | "high" | "medium" | "low">("all");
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

  const dependencyData = report?.dependency_risk;

  const filteredDependencies = dependencyData?.dependencies.filter(dep => {
    if (activeTab === "all") return true;
    if (activeTab === "critical") return dep.risk_level === "CRITICAL";
    if (activeTab === "high") return dep.risk_level === "HIGH";
    if (activeTab === "medium") return dep.risk_level === "MEDIUM";
    if (activeTab === "low") return dep.risk_level === "LOW";
    return true;
  }) || [];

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
              <h1 className="text-3xl font-bold">Dependencies Analysis</h1>
            </div>
            
            {/* Navigation tabs for detailed metrics */}
            <div className="mb-8 overflow-x-auto">
              <div className="flex space-x-2 border-b border-[var(--border)] py-1">
                <Link href="/results" className="nav-link">Overview</Link>
                <Link href="/metrics/code-quality" className="nav-link">Code Quality</Link>
                <Link href="/metrics/dependencies" className="nav-link nav-link-active">Dependencies</Link>
                <Link href="/metrics/security" className="nav-link">Security</Link>
                <Link href="/metrics/community" className="nav-link">Community</Link>
                <Link href="/metrics/documentation" className="nav-link">Documentation</Link>
              </div>
            </div>
            
            {dependencyData ? (
              <div className="space-y-8">
                {/* Summary Cards */}
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                  <div className="card p-6">
                    <h3 className="text-xs uppercase tracking-wide text-[var(--text-muted)]">Overall Risk</h3>
                    <div className="flex items-center mt-2">
                      <div 
                        className="w-3 h-3 rounded-full mr-2" 
                        style={{ backgroundColor: getRiskLevelColor(dependencyData.overall_risk_level) }} 
                      />
                      <span className="text-2xl font-bold">{dependencyData.overall_risk_level}</span>
                    </div>
                    <div className="text-sm text-[var(--text-secondary)] mt-1">
                      Score: {dependencyData.overall_risk_score}/100
                    </div>
                  </div>
                  
                  <div className="card p-6">
                    <h3 className="text-xs uppercase tracking-wide text-[var(--text-muted)]">Total Dependencies</h3>
                    <div className="text-2xl font-bold mt-2">{dependencyData.total_dependencies}</div>
                    <div className="text-sm text-[var(--text-secondary)] mt-1">Analyzed packages</div>
                  </div>
                  
                  <div className="card p-6">
                    <h3 className="text-xs uppercase tracking-wide text-[var(--text-muted)]">Critical/High Risk</h3>
                    <div className="text-2xl font-bold mt-2 text-[var(--accent-red)]">
                      {dependencyData.critical_count + dependencyData.high_count}
                    </div>
                    <div className="text-sm text-[var(--text-secondary)] mt-1">
                      {dependencyData.critical_count} critical, {dependencyData.high_count} high
                    </div>
                  </div>
                  
                  <div className="card p-6">
                    <h3 className="text-xs uppercase tracking-wide text-[var(--text-muted)]">Supply Chain Score</h3>
                    <div className="text-2xl font-bold mt-2">{dependencyData.supply_chain_score}/100</div>
                    <div className="text-sm text-[var(--text-secondary)] mt-1">
                      Ecosystem health metric
                    </div>
                  </div>
                </div>
                
                {/* Risk Summary */}
                <div className="card p-6">
                  <h2 className="text-xl font-semibold mb-4">Risk Summary</h2>
                  <p className="text-[var(--text-secondary)]">{dependencyData.risk_summary}</p>
                </div>
                
                {/* Dependency List */}
                <div>
                  <div className="flex items-center justify-between mb-4">
                    <h2 className="text-xl font-semibold">Dependencies</h2>
                    
                    {/* Filter tabs */}
                    <div className="flex">
                      <button 
                        className={`px-3 py-1 text-sm rounded-lg mr-2 ${activeTab === "all" ? "bg-[var(--bg-secondary)] text-[var(--text-primary)]" : "text-[var(--text-secondary)]"}`}
                        onClick={() => setActiveTab("all")}
                      >
                        All ({dependencyData.dependencies.length})
                      </button>
                      {dependencyData.critical_count > 0 && (
                        <button 
                          className={`px-3 py-1 text-sm rounded-lg mr-2 ${activeTab === "critical" ? "bg-[var(--accent-red-dim)] text-[var(--accent-red)]" : "text-[var(--text-secondary)]"}`}
                          onClick={() => setActiveTab("critical")}
                        >
                          Critical ({dependencyData.critical_count})
                        </button>
                      )}
                      {dependencyData.high_count > 0 && (
                        <button 
                          className={`px-3 py-1 text-sm rounded-lg mr-2 ${activeTab === "high" ? "bg-[var(--accent-yellow-dim)] text-[var(--accent-yellow)]" : "text-[var(--text-secondary)]"}`}
                          onClick={() => setActiveTab("high")}
                        >
                          High ({dependencyData.high_count})
                        </button>
                      )}
                      <button 
                        className={`px-3 py-1 text-sm rounded-lg mr-2 ${activeTab === "medium" ? "bg-[var(--accent-blue-dim)] text-[var(--accent-blue)]" : "text-[var(--text-secondary)]"}`}
                        onClick={() => setActiveTab("medium")}
                      >
                        Medium
                      </button>
                      <button 
                        className={`px-3 py-1 text-sm rounded-lg ${activeTab === "low" ? "bg-[var(--accent-green-dim)] text-[var(--accent-green)]" : "text-[var(--text-secondary)]"}`}
                        onClick={() => setActiveTab("low")}
                      >
                        Low
                      </button>
                    </div>
                  </div>
                  
                  {/* Dependency Table */}
                  <div className="overflow-x-auto">
                    <table className="w-full">
                      <thead className="bg-[var(--bg-secondary)] text-[var(--text-secondary)] text-sm">
                        <tr>
                          <th className="text-left p-3 rounded-tl-lg">Name</th>
                          <th className="text-left p-3">Version</th>
                          <th className="text-left p-3">Risk Level</th>
                          <th className="text-left p-3">Issues</th>
                          <th className="text-left p-3">CVEs</th>
                          <th className="text-left p-3 rounded-tr-lg">Last Published</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[var(--border)]">
                        {filteredDependencies.length > 0 ? (
                          filteredDependencies.map((dep, index) => (
                            <tr key={index} className="bg-[var(--bg-card)]">
                              <td className="p-3">
                                <div className="font-medium">{dep.name}</div>
                                {dep.is_deprecated && (
                                  <span className="badge badge-red text-xs">Deprecated</span>
                                )}
                                {dep.is_abandoned && (
                                  <span className="badge badge-red text-xs ml-1">Abandoned</span>
                                )}
                              </td>
                              <td className="p-3 font-mono text-sm">{dep.version}</td>
                              <td className="p-3">
                                <div
                                  className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${getRiskLevelClass(dep.risk_level)}`}
                                >
                                  {dep.risk_level}
                                </div>
                              </td>
                              <td className="p-3">
                                <div className="text-sm text-[var(--text-secondary)]">
                                  {dep.issues.length > 0 ? (
                                    <ul className="list-disc list-inside">
                                      {dep.issues.slice(0, 2).map((issue, i) => (
                                        <li key={i} className="truncate max-w-[200px]">{issue}</li>
                                      ))}
                                      {dep.issues.length > 2 && (
                                        <li className="text-[var(--text-muted)]">+{dep.issues.length - 2} more</li>
                                      )}
                                    </ul>
                                  ) : (
                                    "None"
                                  )}
                                </div>
                              </td>
                              <td className="p-3">
                                {dep.cve_count > 0 ? (
                                  <span className="text-[var(--accent-red)] font-medium">{dep.cve_count}</span>
                                ) : (
                                  <span className="text-[var(--text-muted)]">0</span>
                                )}
                              </td>
                              <td className="p-3 text-sm text-[var(--text-secondary)]">
                                {dep.last_publish ? formatDate(dep.last_publish) : "Unknown"}
                              </td>
                            </tr>
                          ))
                        ) : (
                          <tr>
                            <td colSpan={6} className="p-6 text-center text-[var(--text-secondary)]">
                              No dependencies found with the selected risk level.
                            </td>
                          </tr>
                        )}
                      </tbody>
                    </table>
                  </div>
                </div>
                
                {/* Best Practices */}
                <div className="card p-6">
                  <h2 className="text-xl font-semibold mb-4 flex items-center">
                    <svg width="20" height="20" className="mr-2 text-[var(--accent-blue)]" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                      <path d="M22 11.08V12a10 10 0 11-5.93-9.14"></path>
                      <polyline points="22 4 12 14.01 9 11.01"></polyline>
                    </svg>
                    Dependency Management Best Practices
                  </h2>
                  <ul className="space-y-3">
                    <li className="flex items-start">
                      <span className="text-[var(--accent-blue)] mr-2 mt-1">•</span>
                      <span className="text-[var(--text-secondary)]">Regularly update dependencies to their latest stable versions.</span>
                    </li>
                    <li className="flex items-start">
                      <span className="text-[var(--accent-blue)] mr-2 mt-1">•</span>
                      <span className="text-[var(--text-secondary)]">Use a dependency scanning tool in your CI pipeline.</span>
                    </li>
                    <li className="flex items-start">
                      <span className="text-[var(--accent-blue)] mr-2 mt-1">•</span>
                      <span className="text-[var(--text-secondary)]">Lock dependency versions to avoid unexpected changes.</span>
                    </li>
                    <li className="flex items-start">
                      <span className="text-[var(--accent-blue)] mr-2 mt-1">•</span>
                      <span className="text-[var(--text-secondary)]">Evaluate dependencies before adding them to your project.</span>
                    </li>
                    <li className="flex items-start">
                      <span className="text-[var(--accent-blue)] mr-2 mt-1">•</span>
                      <span className="text-[var(--text-secondary)]">Consider using fewer dependencies to reduce attack surface.</span>
                    </li>
                  </ul>
                </div>
              </div>
            ) : (
              <div className="card p-6 text-center">
                <p className="text-[var(--text-secondary)]">No dependency metrics available for this repository.</p>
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
function getRiskLevelColor(level: string): string {
  const colors: Record<string, string> = {
    'CRITICAL': 'var(--grade-f)',
    'HIGH': 'var(--grade-d)',
    'MEDIUM': 'var(--grade-c)',
    'LOW': 'var(--grade-a)'
  };
  
  return colors[level] || 'var(--text-muted)';
}

function getRiskLevelClass(level: string): string {
  const classes: Record<string, string> = {
    'CRITICAL': 'bg-[var(--accent-red-dim)] text-[var(--accent-red)]',
    'HIGH': 'bg-[var(--accent-yellow-dim)] text-[var(--accent-yellow)]',
    'MEDIUM': 'bg-[var(--accent-blue-dim)] text-[var(--accent-blue)]',
    'LOW': 'bg-[var(--accent-green-dim)] text-[var(--accent-green)]'
  };
  
  return classes[level] || 'bg-[var(--bg-secondary)] text-[var(--text-secondary)]';
}

function formatDate(dateString: string): string {
  try {
    const date = new Date(dateString);
    return new Intl.DateTimeFormat('en-US', { 
      year: 'numeric', 
      month: 'short', 
      day: '2-digit' 
    }).format(date);
  } catch {
    return dateString;
  }
}