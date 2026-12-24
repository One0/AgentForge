import type { ReactNode } from "react";

export type BadgeVariant = "neutral" | "blue" | "cyan" | "emerald" | "amber" | "rose";

const VARIANT_CLASSES: Record<BadgeVariant, string> = {
  neutral: "border-[var(--af-border)] bg-[var(--af-surface-muted)] text-[var(--af-text-muted)]",
  blue: "border-[var(--af-blue)]/40 bg-[var(--af-blue)]/12 text-[var(--af-blue-text)]",
  cyan: "border-[var(--af-cyan)]/40 bg-[var(--af-cyan)]/12 text-[var(--af-cyan-text)]",
  emerald: "border-emerald-500/40 bg-emerald-500/12 text-emerald-600 dark:text-emerald-300",
  amber: "border-amber-500/40 bg-amber-500/12 text-amber-700 dark:text-amber-300",
  rose: "border-rose-500/40 bg-rose-500/12 text-rose-700 dark:text-rose-300",
};

interface BadgeProps {
  variant?: BadgeVariant;
  children: ReactNode;
  className?: string;
}

export function Badge({ variant = "neutral", children, className = "" }: BadgeProps) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium tracking-tight whitespace-nowrap ${VARIANT_CLASSES[variant]} ${className}`}
    >
      {children}
    </span>
  );
}
