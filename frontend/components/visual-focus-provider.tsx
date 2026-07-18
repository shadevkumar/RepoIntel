"use client";

import {
  createContext,
  useContext,
  useMemo,
  useState,
  type ReactNode,
} from "react";

interface VisualFocus {
  entityIds: string[];
  relationshipIds: string[];
  flowIds: string[];
  focusEntityId: string | null;
  explanation: string | null;
}

interface VisualFocusContextValue extends VisualFocus {
  setFocus: (focus: VisualFocus) => void;
}

const VisualFocusContext = createContext<VisualFocusContextValue | null>(null);

const EMPTY_FOCUS: VisualFocus = {
  entityIds: [],
  relationshipIds: [],
  flowIds: [],
  focusEntityId: null,
  explanation: null,
};

export function VisualFocusProvider({ children }: { children: ReactNode }) {
  const [focus, setFocus] = useState(EMPTY_FOCUS);
  const value = useMemo(() => ({ ...focus, setFocus }), [focus]);
  return (
    <VisualFocusContext.Provider value={value}>
      {children}
    </VisualFocusContext.Provider>
  );
}

export function useVisualFocus(): VisualFocusContextValue {
  const context = useContext(VisualFocusContext);
  if (!context)
    throw new Error("useVisualFocus must be used inside VisualFocusProvider.");
  return context;
}
