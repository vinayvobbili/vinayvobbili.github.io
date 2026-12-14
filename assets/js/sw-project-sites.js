// Runs inside the blog's service worker (imported by data/swconf.js, so before the theme's own
// listeners). The worker's scope is the whole domain, project sites included, and the theme's worker
// served them cache-first and kept empty copies of some of their files. So:
//   - a request under a project site (pwa.cache.deny_paths) is left to the browser entirely;
//   - a new worker takes over at once, instead of waiting for every blog tab to close;
//   - it drops the old caches, and reloads any open project page that had copies in one of them.
(() => {
  const inProject = (url) => {
    const path = new URL(url).pathname;
    return swconf.interceptor.paths.some((p) => path === p || path.startsWith(p + '/'));
  };

  self.addEventListener('fetch', (event) => {
    if (inProject(event.request.url)) event.stopImmediatePropagation();
  });

  self.addEventListener('install', () => self.skipWaiting());

  const dropOldCaches = async () => {
    let hadProjectCopies = false;
    for (const name of await caches.keys()) {
      if (!swconf.purge && name === swconf.cacheName) continue;
      const requests = await (await caches.open(name)).keys();
      hadProjectCopies = hadProjectCopies || requests.some((r) => inProject(r.url));
      await caches.delete(name);
    }
    if (!hadProjectCopies) return;
    for (const client of await self.clients.matchAll({ type: 'window' })) {
      // not awaited: the navigation itself waits for activation to finish
      if (inProject(client.url)) client.navigate(client.url).catch(() => {});
    }
  };

  self.addEventListener('activate', (event) => {
    event.stopImmediatePropagation(); // in place of the theme's cleanup, which would race this one
    event.waitUntil(dropOldCaches());
  });
})();
