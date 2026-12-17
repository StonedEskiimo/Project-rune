// Project Rune web build: a "no caching" service worker.
// Godot's own one keeps an offline copy of the game, which made phones keep
// showing old versions. This one clears any saved copy, always loads the game
// fresh from the site, and reloads open pages once so they pick up the update.
self.addEventListener('install', (event) => {
	self.skipWaiting();
});
self.addEventListener('activate', (event) => {
	event.waitUntil((async () => {
		const keys = await caches.keys();
		await Promise.all(keys.map((k) => caches.delete(k)));
		await self.clients.claim();
		const open = await self.clients.matchAll({ type: 'window' });
		for (const c of open) {
			try { c.navigate(c.url); } catch (e) { /* ignore */ }
		}
	})());
});
// No fetch handler: every request goes straight to the network.
