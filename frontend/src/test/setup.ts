import "@testing-library/jest-dom/vitest";
import { afterEach, vi } from "vitest";
import { cleanup } from "@testing-library/react";

// TZ=UTC is set in vite.config.ts (test.env) so format tests prove the IST logic.
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});
