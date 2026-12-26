/* Publication de fichiers générés par l'accès GitHub de l'appareil (ctx.publish, INTEGRATION § 15.2), sortie de frame/app.js (commit de déplacement, 25 déc. 2026 : le plafond de
 * ce fichier est atteint). Le code est celui de publishFor() du cadre, sans changement de comportement : ce que le cadre sait (l'accès aux données, le chemin d'une donnée, le
 * trigramme) lui est donné en paramètres. Script classique : window.FramePublish. */
(() => {
  'use strict';

  /** create({ FD, dataPathOf, trigram }) → publishFor(id, meta, groups, { onProgress, signal, from }) ; FD : la couche de données du cadre, dataPathOf(chemin) : le chemin de donnée d'un
   *  fichier du dépôt (ou rien), trigram() : le trigramme de l'appareil ('' sans). */
  function create({
    FD,
    dataPathOf,
    trigram
  }) {
    const publishReaders = {}; // adaptateur de chaque module qui publie : copies « reference » écartées après un commit
    /** Fichiers générés publiés dans le dépôt des données par l'accès GitHub de l'appareil, un commit par groupe
     *  [{ name, files: [{ path, text | blob }], removed: [path], message }] ; chemins sous meta.publish seulement, trigramme et
     *  accès requis ; jamais d'exception ; ensuite, les chemins publiés sont revalidés (FD.revalidate). */
    async function publishFor(id, meta, groups, {
      onProgress,
      signal,
      from = 0
    } = {}) {
      const allowed = [].concat(meta.publish || []).filter(x => typeof x === 'string' && x),
        list = [].concat(groups || []),
        paths = g => [...[].concat(g?.files || []).map(f => f?.path), ...[].concat(g?.removed || [])],
        ok = x => !!dataPathOf(x) && allowed.some(a => x === a || a.endsWith('/') && x.startsWith(a)),
        refused = (why, message, extra = {}) => ({
          ok: false,
          refused: why,
          message,
          groups: [],
          ...extra
        });
      if (!allowed.length) return refused('declaration', 'publish not declared (meta.publish)');
      const bad = list.flatMap(paths).find(x => !ok(x));
      if (bad !== undefined) return refused('path', 'path not declared', {
        path: String(bad)
      });
      if (!trigram()) return refused('trigram', 'no trigram on this device');
      const cfg = FD.github?.config?.();
      let tr = null;
      try {
        tr = cfg ? FD.github(cfg) : null;
      } catch {
        tr = null;
      }
      if (!tr?.publish) return refused('access', 'no GitHub access on this device');
      const r = await tr.publish(list.map(g => ({
        ...g,
        message: `${g.message || `Publication ${g.name || ''}`.trim()} (${trigram()})`
      })), {
        onProgress,
        signal,
        from
      });
      const ev = publishReaders[id] ||= FD.adapter({
        id: `frame-publish-${id}`,
        reads: allowed.map(prefix => ({
          prefix,
          policy: 'reference'
        }))
      });
      // les chemins publiés revalidés aussitôt (FD.revalidate) : l'appareil lit les nouvelles versions ; hors ligne, ses copies sont écartées (relues à la prochaine lecture)
      const done = list.slice(from | 0, (from | 0) + (r.groups?.length || 0)).flatMap(paths);
      if (done.length && (await ev.revalidate(done)).offline)
        for (const x of done) await ev.evict(x).catch(() => 0);
      return r;
    }
    return publishFor;
  }
  window.FramePublish = {
    create
  };
})();
