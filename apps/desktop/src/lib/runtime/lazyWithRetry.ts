import { lazy, type ComponentType, type LazyExoticComponent } from "react";
import { recordDiagnostic } from "./diagnostics";

export function lazyWithRetry<T extends ComponentType<any>>(
  importer: () => Promise<{ default: T }>,
  moduleName: string,
  maxRetries = 2
): LazyExoticComponent<T> {
  return lazy(async () => {
    let lastError: unknown;
    for (let attempt = 0; attempt <= maxRetries; attempt++) {
      try {
        return await importer();
      } catch (err) {
        lastError = err;
        const msg = err instanceof Error ? err.message : String(err);
        recordDiagnostic(
          "warn",
          `Dynamic import '${moduleName}' failed (attempt ${attempt + 1}/${maxRetries + 1}): ${msg}`
        );
        if (attempt < maxRetries) {
          await new Promise((r) => setTimeout(r, 300 * (attempt + 1)));
        }
      }
    }
    const finalMsg =
      lastError instanceof Error ? lastError.message : String(lastError);
    recordDiagnostic(
      "error",
      `Dynamic import '${moduleName}' exhausted retries: ${finalMsg}`
    );
    throw lastError instanceof Error ? lastError : new Error(finalMsg);
  });
}
