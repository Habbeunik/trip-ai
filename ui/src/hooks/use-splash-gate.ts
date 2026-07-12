"use client";

import { useCallback, useEffect, useState } from "react";

import { SPLASH_STORAGE_KEY } from "@/lib/constants";

interface UseSplashGateOptions {
  /** Minimum time splash stays visible (ms). */
  minDurationMs?: number;
}

export function useSplashGate({ minDurationMs = 2400 }: UseSplashGateOptions = {}) {
  const [showSplash, setShowSplash] = useState(true);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const seen = sessionStorage.getItem(SPLASH_STORAGE_KEY);
    if (seen === "1") {
      setShowSplash(false);
    }
    setReady(true);
  }, []);

  const dismissSplash = useCallback(() => {
    sessionStorage.setItem(SPLASH_STORAGE_KEY, "1");
    setShowSplash(false);
  }, []);

  const skipSplash = useCallback(() => {
    dismissSplash();
  }, [dismissSplash]);

  useEffect(() => {
    if (!ready || !showSplash) return;

    const timer = window.setTimeout(dismissSplash, minDurationMs);
    return () => window.clearTimeout(timer);
  }, [ready, showSplash, minDurationMs, dismissSplash]);

  return {
    ready,
    showSplash: ready && showSplash,
    skipSplash,
  };
}
