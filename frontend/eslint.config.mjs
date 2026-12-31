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
      // F9 closed (Phase F): the API boundary is typed (lib/types.ts +
      // generic postJSON/getJSON/postRaw/getRaw + errMsg narrowing), so any
      // new explicit `any` is a lint error, not a warning.
      "@typescript-eslint/no-explicit-any": "error",
    },
  },
]);
