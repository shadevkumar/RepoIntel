"use client";

import React, { useEffect, useState } from "react";
import { motion, useMotionValue, useTransform, animate, AnimatePresence } from "framer-motion";

interface Props {
  score: number;
  grade: string;
}

export default function ScoreGauge({ score, grade }: Props) {
  // For counting animation
  const count = useMotionValue(0);
  const roundedCount = useTransform(count, (latest) => Math.round(latest));
  const [displayScore, setDisplayScore] = useState(0);
  
  // For arc animation
  const [arcLength, setArcLength] = useState(0);
  
  // Color mapping based on grade
  const gradeColors: Record<string, string> = {
    A: "var(--grade-a, #00e599)",
    B: "var(--grade-b, #84cc16)",
    C: "var(--grade-c, #f59e0b)",
    D: "var(--grade-d, #fb7185)",
    F: "var(--grade-f, #ef4444)",
  };
  
  const color = gradeColors[grade] || "#9ca3af";
  
  // Calculate arc path for the gauge
  const calculateArcPath = (percentage: number) => {
    const radius = 50;
    const startAngle = -180;
    const endAngle = startAngle + (percentage / 100 * 180);
    
    // Calculate start and end points
    const startX = radius + radius * Math.cos(startAngle * Math.PI / 180);
    const startY = radius + radius * Math.sin(startAngle * Math.PI / 180);
    const endX = radius + radius * Math.cos(endAngle * Math.PI / 180);
    const endY = radius + radius * Math.sin(endAngle * Math.PI / 180);
    
    // Create arc path
    const largeArcFlag = percentage > 50 ? 1 : 0;
    return `M ${startX} ${startY} A ${radius} ${radius} 0 ${largeArcFlag} 1 ${endX} ${endY}`;
  };
  
  // Animate score and arc on mount
  useEffect(() => {
    const controls = animate(count, score, {
      duration: 1.5,
      ease: "easeOut",
      onUpdate: latest => {
        setDisplayScore(Math.round(latest));
        setArcLength(latest);
      },
    });
    
    return controls.stop;
  }, [count, score]);

  return (
    <div className="relative w-44 h-44 group">
      {/* Background glow effect that pulses and intensifies on hover */}
      <div 
        className="absolute inset-0 rounded-full blur-lg group-hover:blur-xl transition-all duration-500"
        style={{ 
          background: `radial-gradient(circle, ${color}40 0%, transparent 70%)`,
          animation: "pulse-glow 3s infinite ease-in-out"
        }}
      />
      
      {/* SVG gauge */}
      <svg 
        viewBox="0 0 100 100" 
        className="absolute inset-0 w-full h-full -rotate-90 transform"
      >
        {/* Background track */}
        <path
          d="M 50 90 A 40 40 0 1 1 50 10 A 40 40 0 1 1 50 90"
          fill="none"
          strokeWidth="8"
          stroke="var(--bg-secondary)"
          strokeLinecap="round"
          className="opacity-30"
          strokeDasharray="251.2"
          strokeDashoffset="125.6"
        />
        
        {/* Animated progress arc */}
        <motion.path
          d="M 50 90 A 40 40 0 1 1 50 10 A 40 40 0 1 1 50 90"
          fill="none"
          strokeWidth="8"
          stroke={color}
          strokeLinecap="round"
          style={{
            filter: `drop-shadow(0 0 4px ${color})`,
            strokeDasharray: 251.2,
            strokeDashoffset: useTransform(
              count,
              [0, 100],
              [251.2, 251.2 - (251.2 * score) / 100]
            ),
          }}
        />
      </svg>
      
      {/* Center circle with score and grade */}
      <div className="absolute inset-0 flex flex-col items-center justify-center z-10">
        <AnimatePresence>
          <motion.div 
            key={displayScore}
            initial={{ opacity: 0, scale: 0.8 }}
            animate={{ opacity: 1, scale: 1 }}
            className="font-mono text-4xl font-bold"
            style={{ color }}
          >
            {displayScore}
          </motion.div>
        </AnimatePresence>
        <motion.div 
          className="text-sm font-bold font-mono mt-1"
          initial={{ opacity: 0 }}
          animate={{ opacity: 0.9 }}
          transition={{ delay: 0.5 }}
          style={{ color }}
        >
          {grade}
        </motion.div>
      </div>
    </div>
  );
}
