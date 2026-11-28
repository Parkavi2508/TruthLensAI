import { useEffect, useState } from "react";

export default function AnimatedNumber({ value, duration = 380, suffix = "" }) {
  const numericTarget =
    typeof value === "number" && Number.isFinite(value) ? value : null;
  const [display, setDisplay] = useState(numericTarget ?? 0);

  useEffect(() => {
    if (numericTarget === null) return;

    const prefersReduced =
      typeof window !== "undefined" &&
      window.matchMedia &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    if (prefersReduced || duration <= 0) {
      setDisplay(numericTarget);
      return;
    }

    let rafId = null;
    const startVal = 0;
    const startTime = performance.now();

    function tick(now) {
      const elapsed = now - startTime;
      const progress = Math.min(elapsed / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      const current = Math.round(startVal + (numericTarget - startVal) * eased);
      setDisplay(current);
      if (progress < 1) {
        rafId = requestAnimationFrame(tick);
      }
    }

    rafId = requestAnimationFrame(tick);
    return () => {
      if (rafId) cancelAnimationFrame(rafId);
    };
  }, [numericTarget, duration]);

  if (numericTarget === null) {
    return <span>{value ?? "—"}</span>;
  }

  return (
    <span>
      {display.toLocaleString()}
      {suffix}
    </span>
  );
}
