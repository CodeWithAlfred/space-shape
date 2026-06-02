import { useState } from "react";
import { Calculator, PiggyBank, Wrench, X, ChevronDown } from "lucide-react";

type ToolId = "roi" | "mortgage";

function FloatingPanel({ title, onClose, children }: { title: string; onClose: () => void; children: React.ReactNode }) {
  return (
    <div className="fixed bottom-24 right-6 z-50 w-80 rounded-2xl bg-[image:var(--gradient-card)] border border-border shadow-glow p-4 animate-in fade-in slide-in-from-bottom-4">
      <div className="flex items-center justify-between mb-3">
        <h4 className="font-display font-semibold text-sm">{title}</h4>
        <button onClick={onClose} className="size-7 grid place-items-center rounded-lg hover:bg-muted transition" aria-label="Close">
          <X className="size-4" />
        </button>
      </div>
      {children}
    </div>
  );
}

function RoiPanel({ onClose }: { onClose: () => void }) {
  return (
    <FloatingPanel title="ROI Calculator" onClose={onClose}>
      <div className="space-y-2 text-sm">
        <label className="block">
          <span className="text-xs text-muted-foreground">Purchase price</span>
          <input defaultValue="$ 420,000" className="mt-1 w-full bg-background border border-border rounded-lg px-3 py-2 text-sm" />
        </label>
        <label className="block">
          <span className="text-xs text-muted-foreground">Monthly rent</span>
          <input defaultValue="$ 2,950" className="mt-1 w-full bg-background border border-border rounded-lg px-3 py-2 text-sm" />
        </label>
        <div className="mt-3 flex items-end justify-between">
          <span className="text-xs text-muted-foreground">Estimated yield</span>
          <span className="text-2xl font-display font-semibold text-gradient">8.4%</span>
        </div>
      </div>
    </FloatingPanel>
  );
}

function MortgagePanel({ onClose }: { onClose: () => void }) {
  return (
    <FloatingPanel title="Mortgage Estimator" onClose={onClose}>
      <div className="text-sm space-y-1">
        <div className="flex justify-between"><span className="text-muted-foreground">Loan</span><span>$ 336,000</span></div>
        <div className="flex justify-between"><span className="text-muted-foreground">Rate</span><span>6.2%</span></div>
        <div className="flex justify-between"><span className="text-muted-foreground">Term</span><span>25 yrs</span></div>
        <div className="flex justify-between pt-2 mt-2 border-t border-border font-medium">
          <span>Monthly</span><span className="text-foreground">$ 2,205</span>
        </div>
      </div>
    </FloatingPanel>
  );
}

export function FloatingTools() {
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState<ToolId | null>(null);

  const tools: { id: ToolId; label: string; icon: React.ElementType }[] = [
    { id: "roi", label: "ROI Calculator", icon: Calculator },
    { id: "mortgage", label: "Mortgage Estimator", icon: PiggyBank },
  ];

  return (
    <>
      <div className="fixed bottom-6 right-6 z-50 flex flex-col items-end gap-2">
        {open && (
          <div className="rounded-2xl border border-border bg-[image:var(--gradient-card)] shadow-card p-2 w-56 animate-in fade-in slide-in-from-bottom-2">
            {tools.map((t) => (
              <button
                key={t.id}
                onClick={() => { setActive(t.id); setOpen(false); }}
                className="w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm hover:bg-muted transition text-left"
              >
                <t.icon className="size-4 text-primary" />
                {t.label}
              </button>
            ))}
          </div>
        )}
        <button
          onClick={() => setOpen((v) => !v)}
          className="inline-flex items-center gap-2 px-4 h-12 rounded-full bg-[image:var(--gradient-indigo)] text-primary-foreground font-medium shadow-glow hover:opacity-95 transition"
        >
          <Wrench className="size-4" />
          Tools
          <ChevronDown className={`size-4 transition-transform ${open ? "rotate-180" : ""}`} />
        </button>
      </div>

      {active === "roi" && <RoiPanel onClose={() => setActive(null)} />}
      {active === "mortgage" && <MortgagePanel onClose={() => setActive(null)} />}
    </>
  );
}
