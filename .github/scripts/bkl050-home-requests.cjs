'use strict';
// Observe only the page requests. The preflight uses a separate APIRequestContext.
module.exports = function observeHome(page, base) {
  const paths = ['data/roadmap.json', 'data/home-session-summary.json',
    'data/realtime/latest-observation.json', 'javascripts/homepage-effects.js', 'javascripts/dsg-enterprise-core.js'];
  const watched = new Map(paths.map(path => [new URL(path, base).href, path]));
  const states = Object.fromEntries(paths.map(path => [path, {requests: 0, responses: 0, failed: 0, status: null, transfers: []}]));
  const active = new WeakMap();
  function sample(request) {
    const url = new URL(request.url());
    url.search = '';
    url.hash = '';
    const path = watched.get(url.href);
    return path && states[path];
  }
  function requested(req) {
    const state = sample(req);
    if (!state) return;
    state.requests++;
    const transfer = {status: null, phase: 'requested'};
    state.transfers.push(transfer);
    active.set(req, {state, transfer});
  }
  function responded(res) {
    const {state, transfer} = active.get(res.request()) || {};
    if (state) {
      state.responses++;
      state.status = transfer.status = res.status();
      transfer.phase = 'headers';
    }
  }
  function finished(req) {
    const entry = active.get(req);
    if (!entry) return;
    entry.transfer.phase = 'finished';
    active.delete(req);
  }
  function failed(req) {
    const entry = active.get(req);
    if (!entry) return;
    const {state, transfer} = entry;
    state.failed++;
    transfer.phase = transfer.status === null ? 'failed_before_headers' : 'failed_after_headers';
    // Never log arbitrary error strings, URLs or response bodies.
    const reason = req.failure()?.errorText;
    transfer.reason = ['net::ERR_ABORTED', 'net::ERR_CONNECTION_RESET', 'net::ERR_TIMED_OUT',
      'net::ERR_CONTENT_LENGTH_MISMATCH', 'net::ERR_INCOMPLETE_CHUNKED_ENCODING',
      'net::ERR_FAILED', 'net::ERR_NAME_NOT_RESOLVED'].includes(reason) ? reason : 'unclassified';
    active.delete(req);
  }
  page.on('request', requested);
  page.on('response', responded);
  page.on('requestfinished', finished);
  page.on('requestfailed', failed);
  return function stop() {
    page.off('request', requested);
    page.off('response', responded);
    page.off('requestfinished', finished);
    page.off('requestfailed', failed);
    return states;
  };
};
