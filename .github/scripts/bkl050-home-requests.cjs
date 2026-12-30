'use strict';
// Observe only the page requests. The preflight uses a separate APIRequestContext.
module.exports = function observeHome(page, base) {
  const paths = ['data/roadmap.json', 'data/home-session-summary.json',
    'data/realtime/latest-observation.json', 'javascripts/homepage-effects.js', 'javascripts/dsg-enterprise-core.js'];
  const watched = new Map(paths.map(path => [new URL(path, base).href, path]));
  const states = Object.fromEntries(paths.map(path => [path, {requests: 0, responses: 0, failed: 0, status: null}]));
  function sample(request) {
    const url = new URL(request.url());
    url.search = '';
    url.hash = '';
    const path = watched.get(url.href);
    return path && states[path];
  }
  function requested(req) {
    const state = sample(req);
    if (state) state.requests++;
  }
  function responded(res) {
    const state = sample(res.request());
    if (state) {
      state.responses++;
      state.status = res.status();
    }
  }
  function failed(req) {
    const state = sample(req);
    if (state) state.failed++;
  }
  page.on('request', requested);
  page.on('response', responded);
  page.on('requestfailed', failed);
  return function stop() {
    page.off('request', requested);
    page.off('response', responded);
    page.off('requestfailed', failed);
    return states;
  };
};
