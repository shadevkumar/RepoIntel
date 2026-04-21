"use client";

import React, { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { CategoryScore } from "./Dashboard";

interface Props {
  categories: Record<string, CategoryScore>;
}

export default function RadarChart({ categories }: Props) {
  // Define points of a radar chart (hexagon)
  const points = 6;
  const angleStep = (Math.PI * 2) / points;
  const radius = 50;
  const center = { x: 60, y: 60 };
  
  // Category colors
  const categoryColors: Record<string, string> = {
    documentation: "var(--accent-blue, #3b82f6)",
    code_quality: "var(--accent-green, #10b981)",
    maintenance: "var(--accent-yellow, #f59e0b)",
    community: "var(--accent-purple, #8b5cf6)",
    devops: "var(--accent-red, #ef4444)",
    supply_chain: "#ff6633"
  };
  
  // Calculate polygon points based on score values
  const categoryNames = Object.keys(categories);
  const categoryValues = categoryNames.map(name => categories[name]?.score || 0);
  
  // Create points for the radar chart
  const createPolygonPoints = (values: number[]) => {
    return values.map((value, i) => {
      // Map the value (0-100) to a radius percentage (0-100%)
      const scaledRadius = (value / 100) * radius;
      const angle = i * angleStep - Math.PI / 2; // Start from top (subtract PI/2)
      const x = center.x + scaledRadius * Math.cos(angle);
      const y = center.y + scaledRadius * Math.sin(angle);
      return `${x},${y}`;
    }).join(" ");
  };
  
  // Create points for the grid lines
  const createGridPoints = (level: number) => {
    const points = [];
    for (let i = 0; i < 6; i++) {
      const angle = i * angleStep - Math.PI / 2; // Start from top
      const scaledRadius = (level / 100) * radius;
      const x = center.x + scaledRadius * Math.cos(angle);
      const y = center.y + scaledRadius * Math.sin(angle);
      points.push({ x, y });
    }
    return points;
  };

  // Create grid lines at 25%, 50%, 75% and 100%
  const gridLevels = [25, 50, 75, 100];
  const axisPaths = Array.from({ length: points }, (_, i) => {
    const angle = i * angleStep - Math.PI / 2;
    const x = center.x + radius * Math.cos(angle);
    const y = center.y + radius * Math.sin(angle);
    return `M${center.x},${center.y} L${x},${y}`;
  });

  // SVG path for animation
  const polygonPoints = createPolygonPoints(categoryValues);
  const [pathLength, setPathLength] = useState(0);
  
  // For animating the polygon
  const [animationComplete, setAnimationComplete] = useState(false);
  
  // Calculate path length for animation
  const polygonStrokePath = categoryValues.map((value, i) => {
    const angle = i * angleStep - Math.PI / 2;
    const scaledRadius = (value / 100) * radius;
    const x = center.x + scaledRadius * Math.cos(angle);
    const y = center.y + scaledRadius * Math.sin(angle);
    return i === 0 ? `M${x},${y}` : `L${x},${y}`;
  }).join(" ") + "Z"; // Close the path

  return (
    <div className="flex items-center justify-center h-36 relative">
      {/* Gradient definitions for glow effects */}
      <svg width="0" height="0">
        <defs>
          <radialGradient id="radar-glow" cx="50%" cy="50%" r="50%" fx="50%" fy="50%">
            <stop offset="0%" stopColor="var(--accent-blue)" stopOpacity="0.4" />
            <stop offset="100%" stopColor="var(--accent-blue)" stopOpacity="0" />
          </radialGradient>
        </defs>
      </svg>
    
      <svg width="120" height="120" viewBox="0 0 120 120">
        {/* Subtle glow effect */}
        <motion.circle
          cx={center.x}
          cy={center.y}
          r={radius * 0.7}
          fill="url(#radar-glow)"
          initial={{ opacity: 0 }}
          animate={{ opacity: animationComplete ? 0.6 : 0 }}
          transition={{ duration: 1, delay: 1.2 }}
        />

        {/* Grid background */}
        {gridLevels.map((level) => (
          <motion.polygon
            key={level}
            points={createGridPoints(level).map(p => `${p.x},${p.y}`).join(" ")}
            fill="none"
            stroke="var(--border, #374151)"
            strokeWidth="0.5"
            opacity={level === 100 ? 0.4 : 0.2}
            initial={{ opacity: 0 }}
            animate={{ opacity: level === 100 ? 0.4 : 0.2 }}
            transition={{ duration: 0.5, delay: 0.1 * level / 25 }}
          />
        ))}
        
        {/* Axis lines */}
        {axisPaths.map((path, i) => (
          <motion.path
            key={i}
            d={path}
            stroke="var(--border, #374151)"
            strokeWidth="0.5"
            opacity="0.3"
            initial={{ pathLength: 0, opacity: 0 }}
            animate={{ pathLength: 1, opacity: 0.3 }}
            transition={{ duration: 0.7, delay: 0.1 * i }}
          />
        ))}
        
        {/* Animated stroke path for the polygon */}
        <motion.path
          d={polygonStrokePath}
          fill="none"
          stroke="var(--accent-blue, #3b82f6)"
          strokeWidth="2"
          strokeLinejoin="round"
          filter="drop-shadow(0 0 3px rgba(59, 130, 246, 0.5))"
          initial={{ pathLength: 0 }}
          animate={{ pathLength: 1 }}
          onAnimationComplete={() => setAnimationComplete(true)}
          transition={{ 
            duration: 1.5, 
            ease: "easeOut" 
          }}
        />
        
        {/* Fill with lower opacity that appears after stroke animation completes */}
        <motion.polygon
          points={polygonPoints}
          fill="rgba(59, 130, 246, 0.15)"
          initial={{ opacity: 0 }}
          animate={{ opacity: animationComplete ? 1 : 0 }}
          transition={{ duration: 0.5 }}
          style={{ filter: "drop-shadow(0 0 8px rgba(59, 130, 246, 0.2))" }}
        />
        
        {/* Data points with pop-in animation */}
        {categoryValues.map((value, i) => {
          const angle = i * angleStep - Math.PI / 2;
          const scaledRadius = (value / 100) * radius;
          const x = center.x + scaledRadius * Math.cos(angle);
          const y = center.y + scaledRadius * Math.sin(angle);
          const category = categoryNames[i];
          const color = categoryColors[category] || "var(--accent-blue)";
          
          return (
            <motion.circle
              key={i}
              cx={x}
              cy={y}
              r="2.5"
              fill="var(--bg-card)"
              stroke={color}
              strokeWidth="2"
              initial={{ scale: 0, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              transition={{ 
                type: "spring",
                stiffness: 400,
                damping: 15,
                delay: 1.5 + (i * 0.1) 
              }}
            />
          );
        })}
      </svg>
    </div>
  );
}