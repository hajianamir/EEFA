import { defineConfig, globalIgnores } from "eslint/config";
import nextVitals from "eslint-config-next/core-web-vitals";
import nextTs from "eslint-config-next/typescript";

// Flat ESLint config (Phase C / D23): Next core-web-vitals + TypeScript.
// Unused eslint-disable directives are reported so suppressions stay honest
// (F8: blanket disables must be precise + justified, or removed).
export default defineConfig([
  ...nextVitals,
  ...nextTs,
  globalIgnores([".next/**", "out/**", "node_modules/**", "next-env.d.ts", "playwright-report/**", "test-results/**"]),
  { linterOptions: { reportUnusedDisableDirectives: "warn" } },
  {
    rules: {
      // API-boundary debt (docs/DEFECTS.md F9): ~140 explicit `any` where the
      // frontend mirrors loosely-typed backend JSON. Backend strict schemas
      // (Phase B) are the runtime contract; keep findings visible as warnings
      // instead of blocking on a full API-surface typing refactor.
      "@typescript-eslint/no-explicit-any": "warn",
    },
  },
]);
