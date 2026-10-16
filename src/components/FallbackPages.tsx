import type { ErrorComponentProps } from "@tanstack/react-router";
import { Link, useRouter } from "@tanstack/react-router";
import { AlertTriangle, Compass } from "lucide-react";
import { useEffect } from "react";

import { Button } from "@/components/ui/button";
import { StatePanel } from "@/components/StatePanel";
import { reportLovableError } from "@/lib/lovable-error-reporting";

export function MissingPage() {
  return (
    <main className="grid min-h-screen place-items-center bg-background px-5 py-12">
      <StatePanel
        className="w-full max-w-xl"
        icon={Compass}
        eyebrow="404"
        title="This page is off the map"
        description="The link may be outdated, or the page may have moved. You can return home or continue browsing properties."
        actions={
          <>
            <Button asChild><Link to="/fyp">Browse properties</Link></Button>
            <Button asChild variant="outline"><Link to="/">Go home</Link></Button>
          </>
        }
      />
    </main>
  );
}

export function AppErrorPage({ error, reset }: ErrorComponentProps) {
  const router = useRouter();

  useEffect(() => {
    console.error(error);
    reportLovableError(error, { boundary: "tanstack_error_component" });
  }, [error]);

  return (
    <main className="grid min-h-screen place-items-center bg-background px-5 py-12">
      <StatePanel
        className="w-full max-w-xl"
        icon={AlertTriangle}
        eyebrow="Unable to load"
        title="We hit an unexpected problem"
        description="Your information is safe. Try loading this page again, or return home and continue browsing."
        actions={
          <>
            <Button onClick={() => { router.invalidate(); reset(); }}>Try again</Button>
            <Button asChild variant="outline"><Link to="/">Go home</Link></Button>
          </>
        }
      />
    </main>
  );
}