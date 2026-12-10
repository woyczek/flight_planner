// Meta du module keepmap (SOG-0728, SOG-0874) : une vue FIXE gardée (meta.fixed et meta.keepAlive) avec sa couche de superposition (ctx.overlay), pour les essais des pages gardées. Poste de
// développement seulement (localStorage sogFrame:dev = 1). Des littéraux : aucun import, aucun accès à window.

export const meta = {
  id: 'keepmap',
  apps: ['pilot'],
  level: 1,
  fixed: true,
  keepAlive: true, // la page, sa couche et ses boutons sont gardés quand on la quitte (suspend / resume) : frame/INTEGRATION.md § 6.3
  files: ['meta.js'],
  reads: [],
  writes: []
};
