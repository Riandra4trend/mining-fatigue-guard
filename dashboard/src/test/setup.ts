import "@testing-library/jest-dom/vitest";

Object.defineProperty(window, "scrollTo", { value: (): void => undefined, writable: true });
