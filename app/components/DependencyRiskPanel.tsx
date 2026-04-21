"use client";

import React, { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { DependencyRiskReport, DependencyRisk } from "./Dashboard";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow
} from "@/components/ui/table";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { 
  Tooltip, 
  TooltipContent, 
  TooltipProvider, 
  TooltipTrigger 
} from "@/components/ui/tooltip";
import { Shield, AlertCircle, AlertTriangle, CheckCircle, ChevronDown, ChevronUp, Calendar, Users, Package, ExternalLink } from "lucide-react";
import { cn } from "@/lib/utils";

interface Props {
  report: DependencyRiskReport;
}

const RISK_COLORS: Record<string, string> = {
  critical: "var(--accent-red)",
  high: "#ff8844",
  medium: "var(--accent-yellow)",
  low: "var(--accent-green)",
};

const RISK_BG: Record<string, string> = {
  critical: "var(--accent-red-dim)",
  high: "#ff884420",
  medium: "var(--accent-yellow-dim)",
  low: "var(--accent-green-dim)",
};

function RiskBadge({ level }: { level: string }) {
  let variant: "default" | "destructive" | "outline" | "secondary" = "outline";
  let icon = null;
  
  switch(level) {
    case "critical":
      variant = "destructive";
      icon = <AlertCircle className="w-3 h-3 mr-1" />;
      break;
    case "high":
      // Custom orange style applied via className
      variant = "outline";
      icon = <AlertTriangle className="w-3 h-3 mr-1" />;
      break;
    case "medium":
      // Use outline with custom class for "warning" style
      variant = "outline";
      icon = <AlertTriangle className="w-3 h-3 mr-1" />;
      break;
    case "low":
      // Custom green style applied via className
      variant = "outline";
      icon = <CheckCircle className="w-3 h-3 mr-1" />;
      break;
  }
  
  return (
    <Badge 
      variant={variant} 
      className={cn(
        "font-mono text-xs py-0.5 px-2 flex items-center transition-all hover:scale-105",
        level === "high" && "bg-[#ff8844] text-white border-[#ff8844]",
        level === "medium" && "bg-[var(--accent-yellow-dim)] text-[var(--accent-yellow)] border-[var(--accent-yellow)]",
        level === "low" && "bg-[var(--accent-green)] text-black border-[var(--accent-green)]"
      )}
    >
      {icon}
      {level}
    </Badge>
  );
}

function DependencyRow({ dep }: { dep: DependencyRisk }) {
  const [expanded, setExpanded] = useState(false);
  const color = RISK_COLORS[dep.risk_level] || "var(--text-muted)";
  
  // Critical items have a pulse effect
  const hasPulse = dep.risk_level === 'critical';

  return (
    <motion.div 
      layout
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ type: "spring", damping: 20 }}
      className={cn(
        "relative border-b border-[var(--border)] border-opacity-40 cursor-pointer",
        hasPulse && "animate-pulse-glow",
        "hover:bg-background/40 transition-all duration-200 overflow-hidden",
        "group",
        expanded ? "bg-background/30" : ""
      )}
      style={{
        borderLeftWidth: "3px",
        borderLeftColor: color,
        borderLeftStyle: "solid",
      }}
    >
      <div
        className="py-3 px-4 flex items-center justify-between"
        onClick={() => setExpanded(!expanded)}
      >
        <div className="flex items-center gap-3 min-w-0">
          <span className="text-sm font-mono font-medium truncate">
            {dep.name}
          </span>
          <span className="text-[10px] font-mono text-[var(--text-muted)] flex-shrink-0">
            {dep.version}
          </span>
        </div>

        <div className="flex items-center gap-2 flex-shrink-0">
          <TooltipProvider>
            {dep.cve_count > 0 && (
              <Tooltip>
                <TooltipTrigger asChild>
                  <Badge 
                    variant="outline" 
                    className="bg-[var(--accent-red-dim)] text-[var(--accent-red)] border-[var(--accent-red)]/30 font-mono hover:scale-105 transition-transform"
                  >
                    {dep.cve_count} CVE{dep.cve_count > 1 ? "s" : ""}
                  </Badge>
                </TooltipTrigger>
                <TooltipContent className="w-60 p-2 font-mono text-xs">
                  <div className="font-semibold mb-1">Security Vulnerabilities:</div>
                  <ul className="list-disc list-inside">
                    {dep.cve_ids.map(cve => (
                      <li key={cve} className="text-[var(--accent-red)]">{cve}</li>
                    ))}
                  </ul>
                </TooltipContent>
              </Tooltip>
            )}
            
            {dep.is_abandoned && (
              <Tooltip>
                <TooltipTrigger asChild>
                  <Badge variant="outline" className="bg-[var(--accent-yellow-dim)] text-[var(--accent-yellow)] border-[var(--accent-yellow)]/30 font-mono">
                    abandoned
                  </Badge>
                </TooltipTrigger>
                <TooltipContent>
                  This package appears to be abandoned with no recent activity
                </TooltipContent>
              </Tooltip>
            )}
            
            {dep.is_deprecated && (
              <Tooltip>
                <TooltipTrigger asChild>
                  <Badge variant="outline" className="bg-[var(--accent-red-dim)] text-[var(--accent-red)] border-[var(--accent-red)]/30 font-mono">
                    deprecated
                  </Badge>
                </TooltipTrigger>
                <TooltipContent>
                  This package has been officially deprecated by its authors
                </TooltipContent>
              </Tooltip>
            )}
            
            {dep.maintainer_count === 1 && (
              <Tooltip>
                <TooltipTrigger asChild>
                  <Badge variant="outline" className="bg-[var(--accent-purple-dim)] text-[var(--accent-purple)] border-[var(--accent-purple)]/30 font-mono">
                    1 maintainer
                  </Badge>
                </TooltipTrigger>
                <TooltipContent>
                  Single maintainer dependency poses supply chain risk
                </TooltipContent>
              </Tooltip>
            )}
          </TooltipProvider>
          
          <RiskBadge level={dep.risk_level} />
          
          <motion.div 
            animate={{ rotate: expanded ? 180 : 0 }}
            transition={{ duration: 0.2 }}
            className="text-[var(--text-muted)] ml-1"
          >
            <ChevronDown className="w-4 h-4" />
          </motion.div>
        </div>
      </div>

      {/* Expanded details */}
      <AnimatePresence>
        {expanded && (
          <motion.div 
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ type: "spring", damping: 20, stiffness: 300 }}
            className="overflow-hidden"
          >
            <div className="px-4 pb-4 pt-1 font-mono bg-background/20">
              <div className="space-y-3">
                {dep.issues.length > 0 && (
                  <div className="space-y-1.5">
                    {dep.issues.map((issue, i) => (
                      <motion.div 
                        key={i} 
                        className="flex items-start gap-2 text-xs"
                        initial={{ opacity: 0, x: -5 }}
                        animate={{ opacity: 1, x: 0 }}
                        transition={{ delay: i * 0.1 }}
                      >
                        <AlertCircle className="w-3 h-3 mt-0.5 flex-shrink-0" style={{ color }} />
                        <span className="text-[var(--text-secondary)]">{issue}</span>
                      </motion.div>
                    ))}
                  </div>
                )}

                {dep.cve_ids.length > 0 && (
                  <motion.div 
                    className="flex flex-wrap gap-1.5 mt-1"
                    initial={{ opacity: 0, y: 5 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.2 }}
                  >
                    {dep.cve_ids.map((cve, i) => (
                      <motion.div
                        key={cve}
                        whileHover={{ scale: 1.05 }}
                        whileTap={{ scale: 0.95 }}
                      >
                        <a
                          href={`https://osv.dev/vulnerability/${cve}`}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center text-[10px] font-mono px-2 py-1 rounded bg-[var(--accent-red-dim)] text-[var(--accent-red)] hover:bg-[var(--accent-red-dim)]/80 transition-colors"
                          onClick={(e) => e.stopPropagation()}
                        >
                          {cve}
                          <ExternalLink className="w-2.5 h-2.5 ml-1" />
                        </a>
                      </motion.div>
                    ))}
                  </motion.div>
                )}

                <div className="flex flex-wrap gap-4 text-[10px] text-[var(--text-muted)] pt-2 border-t border-border/40">
                  <span className="flex items-center gap-1">
                    <Calendar className="w-3 h-3" />
                    Last published: {dep.last_publish}
                  </span>
                  <span className="flex items-center gap-1">
                    <Users className="w-3 h-3" />
                    Maintainers: {dep.maintainer_count}
                  </span>
                  {dep.weekly_downloads > 0 && (
                    <span className="flex items-center gap-1">
                      <Package className="w-3 h-3" />
                      Downloads/week: {dep.weekly_downloads.toLocaleString()}
                    </span>
                  )}
                </div>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}

export default function DependencyRiskPanel({ report }: Props) {
  const [showAll, setShowAll] = useState(false);
  const [filterLevel, setFilterLevel] = useState<string | null>(null);

  const filtered = filterLevel
    ? report.dependencies.filter((d) => d.risk_level === filterLevel)
    : report.dependencies;

  const displayed = showAll ? filtered : filtered.slice(0, 10);

  return (
    <Card className="bg-background/60 backdrop-blur-xl border border-border/50 overflow-hidden animate-fade-in">
      <motion.div 
        className="p-5 space-y-4"
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
      >
        {/* Header with terminal/SOC feel */}
        <div className="flex items-center justify-between border-b border-border pb-4">
          <div>
            <h3 className="font-mono text-sm font-semibold flex items-center gap-2 text-[var(--accent-red)]">
              <Shield className="w-4 h-4" />
              SECURITY OPERATIONS // DEPENDENCY RISK SCANNER
            </h3>
            <p className="text-xs text-[var(--text-muted)] font-mono mt-0.5 flex items-center">
              <span className="w-2 h-2 bg-[var(--accent-green)] rounded-full mr-2 animate-pulse" />
              CVEs, Abandonment, Bus Factor, Supply Chain Analysis
            </p>
          </div>

          <div className="text-right">
            <div className="flex items-center gap-1.5">
              <span className="text-xs text-[var(--text-muted)] font-mono">RISK LEVEL:</span>
              <RiskBadge level={report.overall_risk_level} />
            </div>
          </div>
        </div>

        {/* Risk summary stats */}
        <div className="grid grid-cols-5 gap-3 mb-2">
          {[
            { label: "Total", value: report.total_dependencies, color: "var(--text-primary)", icon: <Package className="w-4 h-4" /> },
            { label: "Critical", value: report.critical_count, color: "var(--accent-red)", icon: <AlertCircle className="w-4 h-4" /> },
            { label: "High", value: report.high_count, color: "#ff8844", icon: <AlertTriangle className="w-4 h-4" /> },
            { label: "Medium", value: report.medium_count, color: "var(--accent-yellow)", icon: <AlertTriangle className="w-4 h-4" /> },
            { label: "Low", value: report.low_count, color: "var(--accent-green)", icon: <CheckCircle className="w-4 h-4" /> },
          ].map((stat) => (
            <Card
              key={stat.label}
              className={cn(
                "transition-all border-t-[3px] hover:shadow-md hover:-translate-y-1",
                filterLevel === stat.label.toLowerCase() ? "ring-1 ring-[var(--border-bright)]" : ""
              )}
              style={{ borderTopColor: stat.color }}
              onClick={() =>
                setFilterLevel(
                  filterLevel === stat.label.toLowerCase()
                    ? null
                    : stat.label === "Total"
                    ? null
                    : stat.label.toLowerCase()
                )
              }
            >
              <CardContent className="p-3 cursor-pointer">
                <div className="font-mono text-center">
                  <motion.div
                    className="text-2xl font-bold"
                    initial={{ opacity: 0, scale: 0.5 }}
                    animate={{ opacity: 1, scale: 1 }}
                    transition={{ 
                      type: "spring", 
                      stiffness: 300, 
                      damping: 20,
                      delay: 0.2 + (["Critical", "High", "Medium", "Low"].indexOf(stat.label) * 0.1)
                    }}
                    style={{ color: stat.color }}
                  >
                    {stat.value}
                  </motion.div>
                  <div className="text-[10px] text-[var(--text-muted)] mt-1 flex items-center justify-center gap-1">
                    <span>{stat.icon}</span>
                    <span>{stat.label}</span>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>

        {/* Supply chain score bar - SOC style */}
        <Card className="bg-background/80 border-border/40 overflow-hidden">
          <CardContent className="p-4">
            <div className="flex justify-between items-center mb-1.5">
              <span className="text-xs font-medium flex items-center gap-2 font-mono">
                <Shield className="w-3.5 h-3.5" />
                SUPPLY CHAIN INTEGRITY
              </span>
              <motion.span
                className="text-sm font-bold font-mono"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                transition={{ duration: 0.5, delay: 0.2 }}
                style={{
                  color:
                    report.supply_chain_score >= 80
                      ? "var(--accent-green)"
                      : report.supply_chain_score >= 50
                      ? "var(--accent-yellow)"
                      : "var(--accent-red)",
                }}
              >
                {report.supply_chain_score}/100
              </motion.span>
            </div>
            <div className="w-full h-2 rounded-full bg-[var(--bg-primary)] overflow-hidden">
              <motion.div
                className="h-full rounded-full"
                initial={{ width: 0 }}
                animate={{ width: `${report.supply_chain_score}%` }}
                transition={{ duration: 1, delay: 0.3, ease: "easeOut" }}
                style={{
                  backgroundColor:
                    report.supply_chain_score >= 80
                      ? "var(--accent-green)"
                      : report.supply_chain_score >= 50
                      ? "var(--accent-yellow)"
                      : "var(--accent-red)",
                  boxShadow: report.supply_chain_score < 50 ? "0 0 10px var(--accent-red)" : "none"
                }}
              />
            </div>
            <p className="text-[11px] text-[var(--text-muted)] mt-2.5 font-mono leading-relaxed">
              {report.risk_summary}
            </p>
          </CardContent>
        </Card>

        {/* Dependency table */}
        {report.dependencies.length > 0 ? (
          <>
            <div className="font-mono text-xs text-[var(--accent-green)] mt-6 mb-2 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <span className="w-2 h-2 bg-[var(--accent-green)] rounded-full animate-pulse" />
                {filterLevel
                  ? `${filterLevel.toUpperCase()} RISK PACKAGES (${filtered.length})`
                  : `ALL PACKAGES — SORTED BY RISK (${filtered.length})`}
              </div>
              
              <Badge variant="outline" className="font-mono text-[var(--text-muted)]">
                SCAN COMPLETE
              </Badge>
            </div>
            
            <div className="border border-border/50 rounded-md overflow-hidden">
              <div className="rounded-md overflow-hidden">
                <AnimatePresence>
                  <motion.div
                    layout
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    exit={{ opacity: 0 }}
                  >
                    {displayed.map((dep) => (
                      <DependencyRow key={dep.name} dep={dep} />
                    ))}
                  </motion.div>
                </AnimatePresence>
              </div>
            </div>
            
            {filtered.length > 10 && (
              <div className="flex justify-center mt-4">
                <Button
                  variant="outline"
                  className="font-mono text-xs flex items-center gap-1"
                  onClick={() => setShowAll(!showAll)}
                >
                  {showAll ? (
                    <>Show less <ChevronUp className="w-3 h-3 ml-1" /></>
                  ) : (
                    <>Show all {filtered.length} dependencies <ChevronDown className="w-3 h-3 ml-1" /></>
                  )}
                </Button>
              </div>
            )}
          </>
        ) : (
          <Card className="bg-background/40">
            <CardContent className="py-8 text-center">
              <p className="text-sm text-[var(--text-muted)] font-mono">
                No dependencies detected in this repository.
              </p>
            </CardContent>
          </Card>
        )}
      </motion.div>
    </Card>
  );
}
