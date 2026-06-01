import { Calculator, PiggyBank, BookmarkCheck, Bell } from "lucide-react";

function Widget({ title, icon: Icon, children }: { title: string; icon: React.ElementType; children: React.ReactNode }) {
  return (
    <div className="rounded-2xl bg-[image:var(--gradient-card)] border border-border/60 p-4 shadow-card">
      <div className="flex items-center gap-2 mb-3">
        <span className="size-7 grid place-items-center rounded-lg bg-primary/15">
          <Icon className="size-3.5 text-primary" />
        </span>
        <h4 className="font-display font-semibold text-sm">{title}</h4>
      </div>
      {children}
    </div>
  );
}

export function SidebarWidgets() {
  return (
    <aside className="hidden xl:flex flex-col gap-4 w-72 shrink-0">
      <Widget title="ROI Calculator" icon={Calculator}>
        <div className="space-y-2 text-sm">
          <label className="block">
            <span className="text-xs text-muted-foreground">Purchase price</span>
            <input defaultValue="$ 420,000" className="mt-1 w-full bg-background/60 border border-border rounded-lg px-3 py-2 text-sm" />
          </label>
          <label className="block">
            <span className="text-xs text-muted-foreground">Monthly rent</span>
            <input defaultValue="$ 2,950" className="mt-1 w-full bg-background/60 border border-border rounded-lg px-3 py-2 text-sm" />
          </label>
          <div className="mt-3 flex items-end justify-between">
            <span className="text-xs text-muted-foreground">Estimated yield</span>
            <span className="text-2xl font-display font-semibold text-gradient">8.4%</span>
          </div>
        </div>
      </Widget>

      <Widget title="Mortgage Estimator" icon={PiggyBank}>
        <div className="text-sm space-y-1">
          <div className="flex justify-between"><span className="text-muted-foreground">Loan</span><span>$ 336,000</span></div>
          <div className="flex justify-between"><span className="text-muted-foreground">Rate</span><span>6.2%</span></div>
          <div className="flex justify-between"><span className="text-muted-foreground">Term</span><span>25 yrs</span></div>
          <div className="flex justify-between pt-2 mt-2 border-t border-border/60 font-medium">
            <span>Monthly</span><span className="text-foreground">$ 2,205</span>
          </div>
        </div>
      </Widget>

      <Widget title="Saved Searches" icon={BookmarkCheck}>
        <ul className="text-sm space-y-2">
          {["Family near Kilimani", "Urban lofts < $300k", "High ROI commercial"].map((s) => (
            <li key={s} className="flex items-center justify-between hover:text-primary cursor-pointer">
              <span>{s}</span><span className="text-xs text-muted-foreground">12</span>
            </li>
          ))}
        </ul>
      </Widget>

      <Widget title="Alerts" icon={Bell}>
        <ul className="text-sm space-y-2">
          <li><span className="text-primary">●</span> Price drop on Azure Sky Penthouse</li>
          <li><span className="text-primary">●</span> Agent Maya replied to your inquiry</li>
          <li><span className="text-muted-foreground">●</span> New listing matching "Lavington"</li>
        </ul>
      </Widget>
    </aside>
  );
}
