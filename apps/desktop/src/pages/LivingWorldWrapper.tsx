import { Suspense, lazy } from "react";
import { WorldStateProvider } from "../components/world/core";
import { ErrorBoundary } from "../components/ErrorBoundary";

const LivingWorldPage = lazy(() =>
  import("./LivingWorldPage").then((m) => ({ default: m.LivingWorldPage }))
);

export function LivingWorldWrapper() {
  return (
    <WorldStateProvider>
      <ErrorBoundary title="Living World Recovery">
        <Suspense
          fallback={
            <div className="flex min-h-[240px] items-center justify-center text-xs text-cyan-300">
              Loading NEURON Living World...
            </div>
          }
        >
          <LivingWorldPage />
        </Suspense>
      </ErrorBoundary>
    </WorldStateProvider>
  );
}