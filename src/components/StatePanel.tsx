import type { LucideIcon } from "lucide-react";
import type { ReactNode } from "react";

import { cn } from "@/lib/utils";

type StatePanelProps = {
  icon: LucideIcon;
  eyebrow?: string;
  title: string;
  description: string;
  actions?: ReactNode;
  className?: string;
  compact?: boolean;
};

export function StatePanel({
  icon: Icon,
  eyebrow,
  title,
  description,
  actions,
  className,
  compact = false,
}: StatePanelProps) {
  return (
    <section
      className={cn(
        "relative isolate overflow-hidden rounded-lg border border-border bg-surface text-center shadow-card",
        compact ? "px-5 py-8" : "px-6 py-12 sm:px-10 sm:py-16",
        className,
      )}
    >
      <div className="pointer-events-none absolute inset-x-0 top-0 h-1 bg-primary" />
      <div className="mx-auto grid size-12 place-items-center rounded-full bg-primary/10 text-primary">
        <Icon className="size-5" aria-hidden="true" />
      </div>
      {eyebrow && (
        <p className="mt-4 text-xs font-semibold uppercase text-primary">{eyebrow}</p>
      )}
      <h2 className="mt-2 text-xl font-display font-semibold text-foreground sm:text-2xl">{title}</h2>
      <p className="mx-auto mt-2 max-w-md text-sm leading-6 text-muted-foreground">{description}</p>
      {actions && <div className="mt-6 flex flex-wrap items-center justify-center gap-2">{actions}</div>}
    </section>
  );
}