"use client";

import { AnimatePresence, motion, useReducedMotion } from "framer-motion";

import { Button } from "@/components/ui/button";

interface SplashScreenProps {
  onSkip: () => void;
}

export function SplashScreen({ onSkip }: SplashScreenProps) {
  const reduceMotion = useReducedMotion();

  return (
    <motion.div
      className="fixed inset-0 z-50 flex flex-col items-center justify-center bg-background px-6"
      exit={{ opacity: 0 }}
      transition={{ duration: reduceMotion ? 0.1 : 0.35 }}
    >
      <motion.div
        initial={{ opacity: 0, scale: 0.95 }}
        animate={{ opacity: 1, scale: 1 }}
        transition={{ duration: reduceMotion ? 0 : 0.5 }}
        className="text-center"
      >
        <p className="text-4xl" aria-hidden>
          🌍
        </p>
        <p className="mt-4 text-3xl font-bold text-foreground">TripMind</p>
        <p className="mt-2 text-sm font-medium text-muted">Chart your next journey</p>
      </motion.div>

      <Button variant="ghost" size="sm" onClick={onSkip} className="absolute bottom-8 text-muted">
        Skip
      </Button>
    </motion.div>
  );
}

export function SplashOverlay({ show, onSkip }: { show: boolean; onSkip: () => void }) {
  return (
    <AnimatePresence mode="wait">
      {show ? <SplashScreen key="splash" onSkip={onSkip} /> : null}
    </AnimatePresence>
  );
}
