"use client";

import React from "react";
import { motion, Variants } from "framer-motion";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import DependencyRiskPanel from "./DependencyRiskPanel";
import ScoreGauge from "./ScoreGauge";
import CategoryCard from "./CategoryCard";
import RadarChart from "./RadarChart";
import MetadataPanel from "./MetadataPanel";
import FileTypeChart from "./FileTypeChart";
import { cn } from "@/lib/utils";

// Types that will be defined in the page.ts file
export interface CategoryScore {
  score: number;
  grade: string;
  findings: string[];
  suggestions: string[];
}

export interface DependencyRisk {
  name: string;
  version: string;
  risk_level: string;
  risk_score: number;
  issues: string[];
  cve_count: number;
  cve_ids: string[];
  last_publish: string;
  maintainer_count: number;
  is_deprecated: boolean;
  is_abandoned: boolean;
  weekly_downloads: number;
}

export interface DependencyRiskReport {
  total_dependencies: number;
  critical_count: number;
  high_count: number;
  medium_count: number;
  low_count: number;
  overall_risk_score: number;
  overall_risk_level: string;
  supply_chain_score: number;
  dependencies: DependencyRisk[];
  risk_summary: string;
}

export interface RepoReport {
  repo_name: string;
  repo_url: string;
  overall_score: number;
  overall_grade: string;
  summary: string;
  categories: Record<string, CategoryScore>;
  dependency_risk: DependencyRiskReport;
  metadata: Record<string, unknown>;
  analyzed_at: string;
}

interface Props {
  report: RepoReport;
}

const CATEGORY_CONFIG: Record<
  string,
  { icon: string; color: string; label: string }
> = {
  documentation: {
    icon: "M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z",
    color: "var(--accent-blue)",
    label: "Documentation",
  },
  code_quality: {
    icon: "M10 20l4-16m4 4l4 4-4 4M6 16l-4-4 4-4",
    color: "var(--accent-green)",
    label: "Code Quality",
  },
  maintenance: {
    icon: "M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15",
    color: "var(--accent-yellow)",
    label: "Maintenance",
  },
  community: {
    icon: "M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0z",
    color: "var(--accent-purple)",
    label: "Community",
  },
  devops: {
    icon: "M19.428 15.428a2 2 0 00-1.022-.547l-2.387-.477a6 6 0 00-3.86.517l-.318.158a6 6 0 01-3.86.517L6.05 15.21a2 2 0 00-1.806.547M8 4h8l-1 1v5.172a2 2 0 00.586 1.414l5 5c1.26 1.26.367 3.414-1.415 3.414H4.828c-1.782 0-2.674-2.154-1.414-3.414l5-5A2 2 0 009 10.172V5L8 4z",
    color: "var(--accent-red)",
    label: "DevOps",
  },
  supply_chain: {
    icon: "M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z",
    color: "#ff6633",
    label: "Supply Chain",
  },
};

function gradeColor(grade: string): string {
  const map: Record<string, string> = {
    A: "var(--grade-a)",
    B: "var(--grade-b)",
    C: "var(--grade-c)",
    D: "var(--grade-d)",
    F: "var(--grade-f)",
  };
  return map[grade] || "var(--text-muted)";
}

export default function Dashboard({ report }: Props) {
  // Animation variants for staggered animations
  const containerVariants: Variants = {
    hidden: { opacity: 0 },
    show: {
      opacity: 1,
      transition: {
        staggerChildren: 0.1,
      }
    }
  };
  
  const itemVariants: Variants = {
    hidden: { opacity: 0, y: 20 },
    show: { 
      opacity: 1, 
      y: 0,
      transition: {
        type: "spring" as const,
        stiffness: 260,
        damping: 20,
      }
    }
  };

  return (
    <motion.div 
      className="mt-6 pb-8 space-y-6"
      variants={containerVariants}
      initial="hidden"
      animate="show"
    >
      {/* Header row: Overall Score + Summary */}
      <motion.div className="grid grid-cols-1 lg:grid-cols-3 gap-4" variants={containerVariants}>
        {/* Score Gauge */}
        <motion.div variants={itemVariants} className="lg:col-span-1">
          <Card className="bg-background/60 backdrop-blur-xl border border-border/50 p-6 flex flex-col items-center justify-center">
            <ScoreGauge
              score={report.overall_score}
              grade={report.overall_grade}
            />
            <h2 className="mt-3 text-lg font-bold">{report.repo_name}</h2>
            <a
              href={report.repo_url}
              target="_blank"
              rel="noopener noreferrer"
              className="text-xs font-mono text-[var(--text-muted)] hover:text-[var(--accent-green)] transition-colors mt-1"
            >
              {report.repo_url.replace("https://", "")}
            </a>
          </Card>
        </motion.div>

        {/* Summary + Radar */}
        <motion.div className="lg:col-span-2 grid grid-cols-1 sm:grid-cols-2 gap-4" variants={containerVariants}>
          {/* Summary */}
          <motion.div variants={itemVariants}>
            <Card className="bg-background/60 backdrop-blur-xl border border-border/50 h-full">
              <CardHeader className="pb-2">
                <CardTitle className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                  AI Summary
                </CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-sm text-[var(--text-secondary)] leading-relaxed">
                  {report.summary}
                </p>

                {/* Quick stats row */}
                <div className="mt-4 grid grid-cols-3 gap-2">
                  {[
                    {
                      label: "Language",
                      value: String(report.metadata.language || "—"),
                    },
                    {
                      label: "Stars",
                      value: String(report.metadata.stars?.toLocaleString() || "0"),
                    },
                    {
                      label: "Files",
                      value: String(report.metadata.total_files?.toLocaleString() || "0"),
                    },
                  ].map((stat) => (
                    <div
                      key={stat.label}
                      className="text-center p-2 rounded-lg bg-[var(--bg-secondary)]"
                    >
                      <div className="text-xs text-[var(--text-muted)]">
                        {stat.label}
                      </div>
                      <div className="text-sm font-semibold mt-0.5 font-mono">
                        {stat.value}
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </motion.div>

          {/* Radar Chart */}
          <motion.div variants={itemVariants}>
            <Card className="bg-background/60 backdrop-blur-xl border border-border/50 h-full">
              <CardHeader className="pb-2">
                <CardTitle className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                  Category Breakdown
                </CardTitle>
              </CardHeader>
              <CardContent>
                <RadarChart categories={report.categories} />
              </CardContent>
            </Card>
          </motion.div>
        </motion.div>
      </motion.div>

      {/* Category Cards */}
      <motion.div 
        className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4"
        variants={containerVariants}
      >
        {Object.entries(report.categories).map(([key, cat], i) => {
          const config = CATEGORY_CONFIG[key];
          if (!config) return null;
          return (
            <motion.div key={key} variants={itemVariants}>
              <CategoryCard
                label={config.label}
                icon={config.icon}
                color={config.color}
                gradeColor={gradeColor(cat.grade)}
                score={cat.score}
                grade={cat.grade}
                findings={cat.findings}
                suggestions={cat.suggestions}
                delay={i * 100}
              />
            </motion.div>
          );
        })}
      </motion.div>

      {/* Dependency Risk Panel (the differentiator) */}
      {report.dependency_risk && report.dependency_risk.total_dependencies > 0 && (
        <motion.div variants={itemVariants}>
          <DependencyRiskPanel report={report.dependency_risk} />
        </motion.div>
      )}

      {/* Bottom row: Metadata + File Types */}
      <motion.div 
        className="grid grid-cols-1 lg:grid-cols-2 gap-4"
        variants={containerVariants}
      >
        <motion.div variants={itemVariants}>
          <MetadataPanel metadata={report.metadata} />
        </motion.div>
        <motion.div variants={itemVariants}>
          <FileTypeChart fileTypes={(report.metadata.file_types as Record<string, number>) || {}} />
        </motion.div>
      </motion.div>
    </motion.div>
  );
}