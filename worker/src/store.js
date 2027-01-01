/**
 * Persistence for the Sarova concierge Worker.
 * Author: Cavin Otieno
 *
 * State lives in Workers KV when the namespace is bound. Without a binding the
 * store falls back to an in-memory map so the Worker still behaves correctly
 * on a single isolate, which keeps local development and preview deployments
 * working.
 */

// Shared across requests that land on the same isolate, so state created by
// one request is still visible to the next one when no namespace is bound.
const MEMORY = new Map();

export class Store {
  constructor(env) {
    this.kv = env && env.SAROVA_KV ? env.SAROVA_KV : null;
    this.memory = MEMORY;
  }

  async get(key) {
    if (this.kv) {
      const raw = await this.kv.get(key, "json");
      return raw === null ? null : raw;
    }
    return this.memory.has(key) ? this.memory.get(key) : null;
  }

  async put(key, value) {
    if (this.kv) {
      await this.kv.put(key, JSON.stringify(value));
      return;
    }
    this.memory.set(key, value);
  }

  async delete(key) {
    if (this.kv) {
      await this.kv.delete(key);
      return;
    }
    this.memory.delete(key);
  }

  /** Return every stored value whose key starts with the given prefix. */
  async list(prefix) {
    const values = [];

    if (this.kv) {
      let cursor;
      do {
        const page = await this.kv.list({ prefix, cursor });
        for (const key of page.keys) {
          const value = await this.kv.get(key.name, "json");
          if (value !== null) {
            values.push(value);
          }
        }
        cursor = page.list_complete ? undefined : page.cursor;
      } while (cursor);
      return values;
    }

    for (const [key, value] of this.memory.entries()) {
      if (key.startsWith(prefix)) {
        values.push(value);
      }
    }
    return values;
  }
}
