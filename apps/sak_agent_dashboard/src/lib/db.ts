/**
 * Mocked SQLite access to a memory shard.
 *
 * `better-sqlite3` (native addon) is stripped for Node.js container compatibility
 * and replaced with an in-memory mock that also reads JSON-encoded shard
 * fixtures when present.
 */

import fs from "fs";
import path from "path";

/** The subset of better-sqlite3 we use, so callers need no `any`. */
export interface ReadonlyDatabase {
  prepare(sql: string): {
    get(...params: unknown[]): Record<string, unknown> | undefined;
    all(...params: unknown[]): Record<string, unknown>[];
  };
  close(): void;
}

/** The subset of better-sqlite3 for read/write operations. */
export interface WritableDatabase {
  prepare(sql: string): {
    get(...params: unknown[]): Record<string, unknown> | undefined;
    all(...params: unknown[]): Record<string, unknown>[];
    run(...params: unknown[]): { changes: number; lastInsertRowid: number | bigint };
  };
  close(): void;
}

interface JsonShardData {
  facts?: Record<string, unknown>[];
  observations?: Record<string, unknown>[];
}

function createMockDb(data: JsonShardData = {}): WritableDatabase {
  const facts = Array.isArray(data.facts) ? data.facts : [];
  const observations = Array.isArray(data.observations) ? data.observations : [];

  return {
    prepare: (sql: string) => {
      const normalized = sql.trim().toLowerCase();
      return {
        get: () => {
          if (normalized.includes("count(*)") && normalized.includes("from facts")) {
            return { n: facts.length };
          }
          if (normalized.includes("count(*)") && normalized.includes("from observations")) {
            return { n: observations.length };
          }
          return undefined;
        },
        all: () => {
          if (normalized.includes("from facts")) {
            return [...facts];
          }
          if (normalized.includes("from observations")) {
            return [...observations];
          }
          return [];
        },
        run: () => ({ changes: 0, lastInsertRowid: 0 }),
      };
    },
    close: () => {},
  };
}

// MOCKED — in-memory stub replacing native better-sqlite3
export const db: WritableDatabase = createMockDb();

function loadShardData(resolvedPath: string): JsonShardData {
  try {
    const raw = fs.readFileSync(resolvedPath, "utf8").trimStart();
    if (!raw.startsWith("{")) return {};
    const parsed: unknown = JSON.parse(raw);
    if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) {
      return parsed as JsonShardData;
    }
  } catch {
    // Non-JSON or unreadable shard falls back to empty mock
  }
  return {};
}

/**
 * Open `file` read-only (mocked), run `read`, and always close the handle.
 * Returns null when the shard does not exist.
 */
export function openDb<T>(file: string, read: (db: ReadonlyDatabase) => T): T | null {
  const resolved = path.resolve(file);
  if (!fs.existsSync(resolved)) return null;

  const mock = createMockDb(loadShardData(resolved));
  try {
    return read(mock);
  } finally {
    mock.close();
  }
}

/**
 * Open `file` read-write (mocked), run `mutate`, and always close the handle.
 * Returns null when the shard does not exist.
 */
export function openWritableDb<T>(file: string, mutate: (db: WritableDatabase) => T): T | null {
  const resolved = path.resolve(file);
  if (!fs.existsSync(resolved)) return null;

  const mock = createMockDb(loadShardData(resolved));
  try {
    return mutate(mock);
  } finally {
    mock.close();
  }
}
