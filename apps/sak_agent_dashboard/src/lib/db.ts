/**
 * Mocked SQLite access to a memory shard.
 *
 * `better-sqlite3` (native addon) is stripped for Node.js container compatibility
 * and replaced with an in-memory no-op mock preserving `openDb` and `openWritableDb`.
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

// MOCKED — in-memory stub replacing native better-sqlite3
export const db: WritableDatabase = {
  prepare: () => ({
    get: () => undefined,
    all: () => [],
    run: () => ({ changes: 0, lastInsertRowid: 0 }),
  }),
  close: () => {},
};

/**
 * Open `file` read-only (mocked), run `read`, and always close the handle.
 * Returns null when the shard does not exist.
 */
export function openDb<T>(file: string, read: (db: ReadonlyDatabase) => T): T | null {
  const resolved = path.resolve(file);
  if (!fs.existsSync(resolved)) return null;

  try {
    return read(db);
  } finally {
    db.close();
  }
}

/**
 * Open `file` read-write (mocked), run `mutate`, and always close the handle.
 * Returns null when the shard does not exist.
 */
export function openWritableDb<T>(file: string, mutate: (db: WritableDatabase) => T): T | null {
  const resolved = path.resolve(file);
  if (!fs.existsSync(resolved)) return null;

  try {
    return mutate(db);
  } finally {
    db.close();
  }
}
