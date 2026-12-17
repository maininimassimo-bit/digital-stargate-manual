'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {setTimeout: delay} = require('node:timers/promises');

async function waitForTicket(ticket, {waitMs = 18000, intervalMs = 100} = {}) {
  assert(path.isAbsolute(ticket) && path.basename(ticket) === 'ticket.json' &&
    Number.isSafeInteger(waitMs) && waitMs > 0 && waitMs <= 18000 &&
    Number.isSafeInteger(intervalMs) && intervalMs > 0 && intervalMs <= 1000,
    'IGAPS_STARTUP_TICKET_CONFIGURATION');
  const ready = path.join(path.dirname(ticket), 'ticket.ready');
  const deadline = performance.now() + waitMs;
  for (;;) {
    try {
      const signal = fs.lstatSync(ready);
      assert(signal.isFile() && !signal.isSymbolicLink() && signal.nlink === 1 &&
        signal.size === 0, 'IGAPS_STARTUP_TICKET_SIGNAL');
      const stat = fs.lstatSync(ticket);
      assert(stat.isFile() && !stat.isSymbolicLink() && stat.nlink === 1 &&
        stat.size > 0 && stat.size <= 32768, 'IGAPS_STARTUP_TICKET_TYPE');
      // The signed ticket consumer verifies bytes, child PID, scope and expiry.
      return;
    } catch (error) {
      if (error.code !== 'ENOENT') throw error;
    }
    const remaining = deadline - performance.now();
    assert(remaining > 0, 'IGAPS_STARTUP_TICKET_TIMEOUT');
    await delay(Math.min(intervalMs, remaining));
  }
}

module.exports = {waitForTicket};
