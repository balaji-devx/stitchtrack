import "@testing-library/jest-dom/vitest";
import { afterEach, beforeEach } from "vitest";
import { cleanup } from "@testing-library/react";

function createMemoryStorage(): Storage {
  let store: Record<string, string> = {};
  return {
    get length() {
      return Object.keys(store).length;
    },
    clear() {
      store = {};
    },
    getItem(key: string) {
      return Object.prototype.hasOwnProperty.call(store, key) ? store[key] : null;
    },
    key(index: number) {
      return Object.keys(store)[index] ?? null;
    },
    removeItem(key: string) {
      delete store[key];
    },
    setItem(key: string, value: string) {
      store[key] = String(value);
    },
  };
}

beforeEach(() => {
  const memStorage = createMemoryStorage();
  Object.defineProperty(window, "localStorage", { value: memStorage, configurable: true, writable: true });
  Object.defineProperty(globalThis, "localStorage", { value: memStorage, configurable: true, writable: true });
});

afterEach(() => {
  cleanup();
  window.localStorage.clear();
});
