(() => {
  'use strict';

  if (window.DSG?.components && window.DSG?.events) return;

  const registry = new Map();
  const subscriptions = new Map();
  let cycle = 0;

  const events = Object.freeze({
    on(type, listener) {
      if (typeof listener !== 'function') throw new TypeError('Event listener must be a function');
      const listeners = subscriptions.get(type) || new Set();
      listeners.add(listener);
      subscriptions.set(type, listeners);
      return () => listeners.delete(listener);
    },

    once(type, listener) {
      const unsubscribe = this.on(type, (detail) => {
        unsubscribe();
        listener(detail);
      });
      return unsubscribe;
    },

    emit(type, detail = {}) {
      document.dispatchEvent(new CustomEvent(`dsg:${type}`, { detail }));
      (subscriptions.get(type) || []).forEach((listener) => {
        try {
          listener(detail);
        } catch (error) {
          console.error(`Digital StarGate event listener failed: ${type}`, error);
        }
      });
    }
  });

  const normalizeComponent = (definition) => {
    if (!definition || typeof definition !== 'object') {
      throw new TypeError('Component definition must be an object');
    }

    const { name, initialize, destroy, order = 100 } = definition;
    if (!name || typeof name !== 'string') throw new TypeError('Component name is required');
    if (typeof initialize !== 'function') throw new TypeError(`Component ${name} requires initialize()`);

    return Object.freeze({
      name,
      initialize,
      destroy: typeof destroy === 'function' ? destroy : null,
      order: Number.isFinite(order) ? order : 100
    });
  };

  const destroyComponent = async (entry, context) => {
    if (entry.lastCycle === 0) return;

    try {
      if (typeof entry.cleanup === 'function') {
        await entry.cleanup();
      }
      if (entry.definition.destroy) {
        await entry.definition.destroy(context);
      }
      entry.cleanup = null;
      entry.state = 'destroyed';
      entry.error = null;
      events.emit('component-destroyed', {
        name: entry.definition.name,
        previousCycle: entry.lastCycle,
        cycle: context.cycle
      });
    } catch (error) {
      entry.cleanup = null;
      entry.state = 'destroy-error';
      entry.error = error;
      console.error(`Digital StarGate component destroy failed: ${entry.definition.name}`, error);
      events.emit('component-destroy-error', {
        name: entry.definition.name,
        previousCycle: entry.lastCycle,
        cycle: context.cycle,
        error
      });
    }
  };

  const runComponent = async (entry, context) => {
    if (entry.lastCycle === context.cycle) return;

    await destroyComponent(entry, context);

    try {
      const result = await entry.definition.initialize(context);
      entry.lastCycle = context.cycle;
      entry.state = 'ready';
      entry.cleanup = typeof result === 'function' ? result : null;
      entry.error = null;
      events.emit('component-ready', { name: entry.definition.name, cycle: context.cycle });
    } catch (error) {
      entry.lastCycle = context.cycle;
      entry.state = 'error';
      entry.error = error;
      console.error(`Digital StarGate component failed: ${entry.definition.name}`, error);
      events.emit('component-error', { name: entry.definition.name, cycle: context.cycle, error });
    }
  };

  const runAll = async (source = 'manual') => {
    cycle += 1;
    const context = Object.freeze({
      cycle,
      source,
      root: document,
      events,
      components
    });

    events.emit('lifecycle-start', { cycle, source });

    const entries = [...registry.values()]
      .sort((left, right) => left.definition.order - right.definition.order);

    for (const entry of entries) {
      await runComponent(entry, context);
    }

    events.emit('lifecycle-ready', { cycle, source, components: entries.length });
  };

  const components = Object.freeze({
    register(definition) {
      const normalized = normalizeComponent(definition);
      if (registry.has(normalized.name)) return registry.get(normalized.name).definition;

      registry.set(normalized.name, {
        definition: normalized,
        state: 'registered',
        lastCycle: 0,
        cleanup: null,
        error: null
      });

      events.emit('component-registered', { name: normalized.name, order: normalized.order });

      if (document.readyState !== 'loading') {
        queueMicrotask(() => runAll('late-registration'));
      }

      return normalized;
    },

    has(name) {
      return registry.has(name);
    },

    get(name) {
      return registry.get(name)?.definition || null;
    },

    status() {
      return [...registry.values()].map((entry) => ({
        name: entry.definition.name,
        order: entry.definition.order,
        state: entry.state,
        lastCycle: entry.lastCycle
      }));
    },

    run(source) {
      return runAll(source);
    }
  });

  // Pair the initial page and navigation reads once, even if one script
  // starts after the other request finishes. Refreshes never use this path.
  const initialReads = new WeakMap();
  const initialRoadmap = (url, consumer, read) => {
    const page = document.querySelector('main') || document.body;
    const key = new URL(url, document.baseURI).href;
    const entry = initialReads.get(page);
    if (entry && entry.key === key && entry.consumer !== consumer) {
      initialReads.delete(page);
      clearTimeout(entry.timer);
      return entry.result;
    }
    const result = read();
    const current = { key, consumer, result };
    const release = () => {
      if (initialReads.get(page) === current) initialReads.delete(page);
      clearTimeout(current.timer);
    };
    initialReads.set(page, current);
    current.timer = setTimeout(release, 12000);
    result.catch(release);
    return result;
  };

  // A package must resolve to one governed item before any consumer displays it.
  const currentRoadmapItem = roadmap => {
    const percent = roadmap?.summary?.percentCompleted;
    const id = roadmap?.currentPackage;
    if (!Number.isFinite(percent) || percent < 0 || percent > 100 ||
        typeof id !== 'string' || !id.trim() || !Array.isArray(roadmap.waves)) {
      throw new Error('Riepilogo roadmap non valido');
    }
    const items = new Map();
    const counts = {completed:0, active:0, planned:0};
    for (const wave of roadmap.waves) {
      if (!Array.isArray(wave?.items)) throw new Error('Gruppo roadmap non valido');
      for (const item of wave.items) {
        if (typeof item?.id !== 'string' || !item.id.trim() || items.has(item.id)) {
          throw new Error('Identità roadmap assente o duplicata');
        }
        if (typeof item.status !== 'string' || !Object.hasOwn(counts, item.status)) {
          throw new Error('Stato del package non valido');
        }
        counts[item.status]++;
        items.set(item.id, item);
      }
    }
    if (!items.has(id)) throw new Error('Package corrente non presente nella roadmap');
    // Match generate-roadmap.mjs, including its rounding rule.
    if (roadmap.summary.total !== items.size ||
        Object.keys(counts).some(key => roadmap.summary[key] !== counts[key]) ||
        percent !== Math.round((counts.completed / items.size) * 100)) {
      throw new Error('Conteggi roadmap non coerenti con i package');
    }
    return items.get(id);
  };

  // A delayed initial navigation read must not undo a later refresh.
  const labelReads = new WeakMap();
  const readPackage = async (label, read) => {
    const token = {};
    if (label) labelReads.set(label, token);
    let roadmap;
    try {
      const result = await read();
      currentRoadmapItem(result);
      roadmap = result;
      return result;
    } finally {
      if (label?.isConnected && labelReads.get(label) === token) {
        label.textContent = roadmap?.currentPackage || 'Roadmap';
        label.title = roadmap ? roadmap.nextMilestone || 'Package corrente' : 'Projection roadmap non disponibile';
      }
    }
  };

  const validSessionId = value => {
    if (typeof value !== 'string' || value.length !== 21 ||
        !/^\d{4}-\d{2}-\d{2}_\d{4}-\d{2}-\d{2}$/.test(value)) return false;
    const [start, end] = value.split('_');
    return start <= end && [start, end].every(day => {
      // UTC round trip rejects dates normalized into the following month.
      const date = new Date(day + 'T00:00:00Z');
      return !day.startsWith('0000-') && Number.isFinite(date.getTime()) &&
        date.toISOString().slice(0, 10) === day;
    });
  };

  // Never publish replacement characters from a damaged projection.
  const readProjectionJson = async response => {
    const bytes = await response.arrayBuffer();
    const text = new TextDecoder('utf-8', { fatal: true, ignoreBOM: true }).decode(bytes);
    try {
      return JSON.parse(text);
    } catch {
      throw new Error('Invalid projection JSON');
    }
  };

  window.DSG = Object.freeze({
    readProjectionJson,
    readScienceJson: readProjectionJson,
    validSessionId,
    currentRoadmapItem,
    readPackage,
    initialRoadmap,
    version: '2.0.0-rc2',
    events,
    components
  });

  const boot = () => runAll('dom-ready');

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot, { once: true });
  } else {
    boot();
  }

  if (window.document$?.subscribe) {
    window.document$.subscribe(() => runAll('instant-navigation'));
  }
})();
