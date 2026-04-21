"use client";

import React, { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Card, CardHeader, CardContent, CardFooter } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { HoverCard, HoverCardTrigger, HoverCardContent } from "@/components/ui/hover-card";
import { ChevronDown, ChevronUp } from "lucide-react";
import { cn } from "@/lib/utils";

interface Props {
  label: string;
  icon: string;
  color: string;
  gradeColor: string;
  score: number;
  grade: string;
  findings: string[];
  suggestions: string[];
  delay?: number;
}

export default function CategoryCard({
  label,
  icon,
  color,
  gradeColor,
  score,
  grade,
  findings,
  suggestions,
  delay = 0,
}: Props) {
  const [isExpanded, setIsExpanded] = useState(false);
  
  return (
    <Card className="bg-background/60 backdrop-blur-xl border border-border/50 overflow-hidden
                   transition-all duration-300 hover:translate-y-[-2px] hover:shadow-lg hover:shadow-[var(--bg-secondary)]">
      <CardHeader className="pb-3">
        <div className="flex justify-between items-center">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg flex items-center justify-center" 
                 style={{ backgroundColor: `${color}20` }}>
              <svg 
                width="16" 
                height="16" 
                viewBox="0 0 24 24" 
                fill="none" 
                stroke={color} 
                strokeWidth="2" 
                strokeLinecap="round" 
                strokeLinejoin="round"
              >
                <path d={icon} />
              </svg>
            </div>
            <h3 className="text-sm font-semibold">{label}</h3>
          </div>

          <HoverCard>
            <HoverCardTrigger asChild>
              <Badge 
                className="hover:scale-105 transition-transform cursor-help px-2.5 py-1 font-mono"
                style={{ 
                  backgroundColor: `${gradeColor}20`, 
                  color: gradeColor, 
                  borderColor: `${gradeColor}40` 
                }}
              >
                {grade}
              </Badge>
            </HoverCardTrigger>
            <HoverCardContent side="top" className="w-52 bg-background/90 backdrop-blur-lg border-border/50 p-3">
              <div className="text-xs">
                <div className="flex justify-between mb-1">
                  <span className="text-[var(--text-secondary)]">Score:</span> 
                  <span className="font-mono font-semibold">{score}/100</span>
                </div>
                <div className="text-[var(--text-muted)] text-[10px]">
                  {grade === 'A' && 'Excellent - Exceeds best practices'}
                  {grade === 'B' && 'Good - Follows best practices'}
                  {grade === 'C' && 'Average - Needs some improvements'}
                  {grade === 'D' && 'Below average - Needs significant work'}
                  {grade === 'F' && 'Poor - Requires immediate attention'}
                </div>
              </div>
            </HoverCardContent>
          </HoverCard>
        </div>
        
        {/* Score bar */}
        <div className="mt-3 h-1.5 bg-[var(--bg-secondary)] rounded-full overflow-hidden">
          <motion.div 
            className="h-full rounded-full"
            style={{ backgroundColor: gradeColor }}
            initial={{ width: 0 }}
            animate={{ width: `${score}%` }}
            transition={{ duration: 0.8, delay: delay / 1000 + 0.2, ease: "easeOut" }}
          />
        </div>
      </CardHeader>

      <CardContent className="pb-0">
        <AnimatePresence initial={false}>
          {/* Always show at least 1 finding */}
          <div className="space-y-3">
            {/* Findings section */}
            {findings && findings.length > 0 && (
              <div>
                <h4 className="text-xs text-[var(--text-muted)] uppercase tracking-wider mb-2 font-medium">
                  Findings
                </h4>
                <ul className="text-xs space-y-1.5 text-[var(--text-secondary)]">
                  {findings.slice(0, isExpanded ? findings.length : 2).map((finding, i) => (
                    <motion.li 
                      key={i} 
                      className="flex items-start gap-2"
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: i * 0.1 }}
                    >
                      <span className="text-[var(--text-secondary)] opacity-70 mt-0.5 flex-shrink-0">•</span>
                      <span>{finding}</span>
                    </motion.li>
                  ))}
                </ul>
              </div>
            )}
            
            {/* Suggestions section - only show in expanded view except first suggestion */}
            {suggestions && suggestions.length > 0 && (
              <motion.div 
                initial={{ opacity: 1 }}
                animate={{ opacity: 1 }}
              >
                <h4 className="text-xs text-[var(--text-muted)] uppercase tracking-wider mb-2 font-medium">
                  Suggestions
                </h4>
                <ul className="text-xs space-y-1.5 text-[var(--text-secondary)]">
                  {/* Always show first suggestion */}
                  <motion.li 
                    key={0} 
                    className="flex items-start gap-2"
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                  >
                    <span className="text-[var(--accent-green)] mt-0.5 flex-shrink-0">→</span>
                    <span>{suggestions[0]}</span>
                  </motion.li>

                  {/* Show more suggestions if expanded */}
                  {isExpanded && suggestions.slice(1).map((suggestion, i) => (
                    <motion.li 
                      key={i+1} 
                      className="flex items-start gap-2"
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: (i + findings.length) * 0.05 }}
                    >
                      <span className="text-[var(--accent-green)] mt-0.5 flex-shrink-0">→</span>
                      <span>{suggestion}</span>
                    </motion.li>
                  ))}
                </ul>
              </motion.div>
            )}
          </div>
        </AnimatePresence>
      </CardContent>
      
      {/* Expand/collapse button */}
      {(findings.length > 2 || suggestions.length > 1) && (
        <CardFooter className="pt-2 pb-2 flex justify-center">
          <motion.button
            onClick={() => setIsExpanded(!isExpanded)}
            className="text-xs text-[var(--text-muted)] hover:text-[var(--text-secondary)] flex items-center gap-1 transition-colors"
            whileHover={{ scale: 1.05 }}
            whileTap={{ scale: 0.98 }}
          >
            {isExpanded ? (
              <>Show less <ChevronUp className="w-3 h-3" /></>
            ) : (
              <>Show more <ChevronDown className="w-3 h-3" /></>
            )}
          </motion.button>
        </CardFooter>
      )}
    </Card>
  );
}