(() => {
  'use strict';
  // Transport « gitlab » de la couche de données (frame/store/frame_data.js) : dépôt des données sur une instance GitLab
  // (gitlab.com, framagit…) par l'API REST v4, jeton d'accès de PROJET de l'appareil (un par pilote, nommé par son
  // trigramme, portée api ou write_repository, créé par l'administrateur, révocable, à expiration). Même forme que le
  // transport « github » (transport_github.js), qui y renvoie quand le réglage de l'appareil désigne une instance GitLab :
  // le réglage reste celui de FD.github (device/keys.json : { provider: 'gitlab', api, repo, branch, token }).
  //   · head() : tête de la branche (GET /projects/:id/repository/branches/:branche) ;
  //   · tree(tête) : chemins et empreintes (sha git des blobs, comme GitHub) de tous les fichiers, page par page (100 par
  //     page, pagination par clés) ; gardé par tête ;
  //   · read(chemin, empreinte) : contenu d'un blob (immuable : jamais relu pour une même empreinte) ;
  //   · commit(lot, message, parent) : UN commit atomique pour tout le lot (POST /repository/commits, actions create /
  //     update / delete), auteur = le trigramme de l'appareil ; la tête relue juste avant doit être le parent, sinon
  //     err.conflict (la couche tire et repousse) ; un commit posé sur une branche partie ailleurs entre-temps le dit
  //     aussi (err.conflict : la couche tire, sa fusion trouve ses propres changements déjà là) ;
  //   · publish(groupes) : publication de fichiers générés (frame/INTEGRATION.md § 15.2), un commit par groupe.
  // Erreur réseau : err.offline ; jeton refusé : message lisible. Le jeton ne sort jamais de l'en-tête PRIVATE-TOKEN :
  // ni dans une adresse, ni dans un message, ni dans la console. L'appel, la boucle de publication et le base64 sont ceux
  // de la base commune (transport_git.js, refonte R-C6).
  const FD = window.FrameData;
  if (!FD?.git || FD.gitlab) return;
  const G = FD.git;

  const INC_FILES_MAX = 100, // au-delà de cent fichiers changés, l'arbre entier (cadencé) est plus simple et pas plus cher
    INC_REQ_MAX = 12; // la comparaison et les dossiers à lister : douze requêtes au plus
  const SHARED = new Map(); // dépôt + jeton → l'état partagé des transports (voir gitlab)

  function gitlab(c) {
    if (!c?.repo || !c.token) throw new Error('gitlab transport: project and token required');
    // l'api de l'instance, de la seule forme https://hôte/api/v4 : jamais un jeton vers une autre forme d'adresse
    if (!/^https:\/\/[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?(?::\d{1,5})?\/api\/v4$/.test(String(c.api || ''))) throw new Error(
      'gitlab transport: api must be https://<host>/api/v4');
    const api = c.api,
      branch = c.branch || 'main',
      project = `${api}/projects/${encodeURIComponent(c.repo)}`,
      who = () => {
        const t = typeof c.author === 'function' ? String(c.author() || '') : '';
        return /^[A-Z0-9]{2,5}$/.test(t) ? t : '';
      };
    let headSha = '';
    /** Appel de l'API (base commune) ; refus → message lisible (jeton, droits), err.status ; err.conflict pour un refus
     *  qui dit que le dépôt a bougé (fichier déjà là, absent, changé entre-temps). */
    // l'état partagé par tous les transports du même dépôt et du même jeton (la page en recrée un à chaque relecture des réglages de l'appareil) : la garde de limite (une attente dite une
    // fois, pour tous), l'arbre lu, la lecture en cours et son point de reprise (SOG-0337)
    const key = [api, c.repo, branch, c.token].join('|');
    let sh = SHARED.get(key);
    if (!sh) {
      if (SHARED.size >= 8) SHARED.delete(SHARED.keys().next().value);
      sh = {
        treeOf: new Map(), // tête → { chemin: empreinte }
        inflight: new Map(), // tête → lecture de l'arbre en cours
        partial: null, // la lecture de l'arbre en cours : { commit, url (la page à lire), out, pages (lues), entries } — reprise là où elle s'est arrêtée
        guard: null,
        lastTree: null // ce que la dernière lecture de l'arbre a rendu : partagé comme le reste (le diagnostic lit le transport de la page, pas forcément celui qui a lu)
      };
      SHARED.set(key, sh);
    }
    const treeOf = sh.treeOf,
      inflight = sh.inflight;
    const guard = sh.guard ||= G.guard(G.caller({
      headers: () => ({
        'PRIVATE-TOKEN': c.token
      }),
      refuse(r, j) {
        const m = String((typeof j.message === 'string' ? j.message : j.message && JSON.stringify(j.message)) || j.error || r
          .statusText).slice(0, 120);
        return {
          // « GitLab <statut> : <message du serveur, 120 signes> » : le cadre dit la phrase du statut (404 : projet introuvable
          // ou jeton sans accès ; 401 : refusé ou expiré ; 403 : sans droit d'écriture ; 400 sur la branche), jamais le jeton
          message: `GitLab ${r.status}: ${m}`,
          conflict: [400, 409, 422].includes(r.status) && /exist|changed|already|conflict|does not/i.test(m)
        };
      }
    }));
    if (!guard.pacing.set) {
      guard.pacing.set = true;
      guard.pacing.gapMs = 600; // entre deux pages de l'arbre : 80 pages à la minute au plus (SOG-0337)
    }
    const call = guard.call;
    const conflict = why => Object.assign(new Error(why), {
      conflict: true
    });
    /** Actions d'un lot sur l'arbre connu : create si le fichier n'y est pas, update sinon, delete pour text null. */
    const actionsOf = (changes, known) => changes.map(x => x.text === null ? {
      action: 'delete',
      file_path: x.path
    } : x.blob ? {
      action: x.path in known ? 'update' : 'create',
      file_path: x.path,
      content: x.blob,
      encoding: 'base64'
    } : {
      action: x.path in known ? 'update' : 'create',
      file_path: x.path,
      content: x.text
    });
    /** Un commit des actions sur la branche ; nouvelle tête. parent : la tête attendue (posé ailleurs : err.conflict). */
    async function post(actions, message, parent) {
      const author = who(),
        j = await (await call(`${project}/repository/commits`, {
          method: 'POST',
          body: {
            branch,
            commit_message: message,
            actions,
            ...(author ? {
              author_name: author,
              author_email: `${author.toLowerCase()}@defa.local`
            } : {})
          }
        })).json();
      headSha = j.id;
      if (parent && (j.parent_ids || [])[0] !== parent) throw Object.assign(conflict('branch moved during the commit'), {
        head: j.id
      });
      return j.id;
    }
    const self = {
      get lastTree() {
        return sh.lastTree;
      },
      limit: guard, // la limite de requêtes : l'attente en cours, ce qui en a été lu (diagnostic) ; frame_data y branche l'état
      id: 'gitlab',
      kind: 'remote',
      /** Qui est le jeton (§ 10.36 : « Tester » de Réglages avertit d'un jeton personnel ou d'une expiration absente ou au-delà d'un an) : { bot (true : jeton de projet
       *  ou de groupe, porté par un robot), username, scopes, expiresAt } — bot et username par GET /user ; scopes et expiresAt par
       *  /personal_access_tokens/self (qui ne dit pas bot, seulement user_id), null s'ils ne se lisent pas ; même jeton, même hôte, mêmes erreurs que le reste. */
      async whoami() {
        const u = await (await call(`${api}/user`)).json();
        let scopes = null,
          expiresAt = null;
        try {
          const t = await (await call(`${api}/personal_access_tokens/self`)).json();
          scopes = Array.isArray(t?.scopes) ? t.scopes.map(String) : null;
          expiresAt = typeof t?.expires_at === 'string' ? t.expires_at : null;
        } catch (e) {
          if (e?.offline) throw e; // hors ligne : dit comme pour /user ; un refus de cette route seule laisse null
        }
        return {
          bot: u?.bot === true,
          username: typeof u?.username === 'string' ? u.username : null,
          scopes,
          expiresAt
        };
      },
      /** SOG-0879 : ce jeton peut-il ÉCRIRE dans ce projet ? Le rôle du compte ou du jeton sur le projet (Developer, 30, ou plus : `permissions` du projet) ET une portée qui écrit (`api` ou
       *  `write_repository`) quand les portées se lisent ; false sinon. Une branche protégée qui refuse les Developers n'est vue qu'à la première écriture, qui le dit. Même jeton, même hôte, mêmes erreurs que le reste. */
      async canWrite() {
        const p = await (await call(project)).json(),
          role = Math.max(p?.permissions?.project_access?.access_level || 0, p?.permissions?.group_access?.access_level || 0);
        if (role < 30) return false;
        let w = null;
        try {
          w = await self.whoami();
        } catch (e) {
          if (e?.offline) throw e;
        }
        return !(Array.isArray(w?.scopes) && !w.scopes.some(s => s === 'api' || s === 'write_repository'));
      },
      /** Tête de la branche (sha du dernier commit). */
      async head() {
        const j = await (await call(`${project}/repository/branches/${encodeURIComponent(branch)}`, {
          priority: 3
        })).json();
        headSha = j.commit?.id || '';
        if (!headSha) throw new Error('GitLab: branch without commit');
        return headSha;
      },
      /** Fichiers du commit : { chemin: empreinte du blob } (pages de 100, pagination par clés, lien « next »). */
      tree(commit, known) {
        if (treeOf.has(commit)) return Promise.resolve({
          ...treeOf.get(commit)
        });
        // une seule lecture à la fois pour une même tête (SOG-0337) : les demandes simultanées (passage, première lecture, module) partagent la même, elles ne la recommencent pas chacune
        let p = inflight.get(commit);
        if (!p) {
          p = self.readTree(commit, known).finally(() => inflight.delete(commit));
          inflight.set(commit, p);
        }
        return p.then(o => ({
          ...o
        }));
      },
      /** SOG-0337, T2 : avec un arbre déjà connu (known : { head, tree }), ne relit que ce qui a changé — UNE comparaison des deux têtes (les chemins touchés), puis, sans récursion, le seul dossier de chaque
       *  fichier ajouté ou modifié (l'empreinte du blob) ; supprimés et renommés sont retirés par leur chemin ; l'arbre gardé reste COMPLET. Null (et l'arbre entier, cadencé, est lu) si la comparaison
       *  est refusée, tronquée, ou touche plus de 100 fichiers, si l'ancienne tête a disparu, si les dossiers à lister coûteraient plus de 12 requêtes, ou si un listing ne dit pas un fichier changé. */
      async incrementalTree(commit, known) {
        if (!known?.head || !known.tree || known.head === commit) return null;
        let cmp;
        try {
          cmp = await (await call(`${project}/repository/compare?from=${encodeURIComponent(known.head)}&to=${encodeURIComponent(commit)}&straight=true`, {
            priority: 0
          })).json();
        } catch (e) {
          if (e?.status && !e.rateLimited && e.status !== 401 && e.status !== 403)
            return null; // l'ancienne tête n'existe plus, ou la comparaison est refusée : l'arbre entier
          throw e;
        }
        const diffs = cmp?.diffs;
        if (!Array.isArray(diffs) || cmp.compare_timeout || cmp.compare_same_ref || diffs.length > INC_FILES_MAX) return null;
        const dirOf = p => p.slice(0, Math.max(0, p.lastIndexOf('/'))),
          ok = p => typeof p === 'string' && p && !p.startsWith('/') && p.length < 1024,
          next = {
            ...known.tree
          },
          want = new Set();
        for (const d of diffs) {
          if (!ok(d?.new_path) || !ok(d?.old_path)) return null;
          if (d.deleted_file) delete next[d.old_path];
          else {
            if (d.renamed_file || d.old_path !== d.new_path) delete next[d.old_path];
            want.add(d.new_path);
          }
        }
        const dirs = new Map(); // dossier → ses fichiers voulus ; le coût d'un dossier : ses entrées connues, cent par page
        for (const p of want) dirs.set(dirOf(p), (dirs.get(dirOf(p)) || 0) + 1);
        const counts = new Map();
        for (const p of Object.keys(known.tree)) counts.set(dirOf(p), (counts.get(dirOf(p)) || 0) + 1);
        let cost = 1;
        for (const [dir, n] of dirs) cost += Math.max(1, Math.ceil(((counts.get(dir) || 0) + n) / 100));
        if (cost > INC_REQ_MAX) return null;
        const listed = {};
        let requests = 1;
        for (const dir of dirs.keys()) {
          let url = `${project}/repository/tree?ref=${encodeURIComponent(commit)}${dir ? `&path=${encodeURIComponent(dir)}` : ''}&per_page=100&pagination=keyset`,
            first = true;
          while (url) {
            if (++requests > INC_REQ_MAX + 4) return null;
            if (!first && guard.pacing.gapMs) await guard.sleep(guard.pacing.gapMs);
            const r = await call(url, {
              suspectLimit: requests > 2,
              priority: 0
            });
            first = false;
            for (const x of await r.json())
              if (x?.type === 'blob' && typeof x.path === 'string' && typeof x.id === 'string') listed[x.path] = x.id;
            const nx = /<([^>]+)>\s*;\s*rel="next"/.exec(r.headers.get('Link') || '');
            url = nx && nx[1].startsWith(`${api}/`) ? nx[1] : '';
          }
        }
        for (const p of want) {
          if (!(p in listed))
            return null; // un fichier que la comparaison dit changé et que son dossier ne montre pas : on ne devine pas
          next[p] = listed[p];
        }
        treeOf.set(commit, next);
        sh.lastTree = {
          commit: String(commit).slice(0, 12),
          incremental: true, // SOG-0337 T2 : seulement ce qui a changé depuis `from`
          from: String(known.head).slice(0, 12),
          changed: diffs.length,
          dirs: dirs.size,
          requests,
          blobs: Object.keys(next).length,
          pages: 0,
          entries: 0,
          resumedAt: 0,
          at: new Date().toISOString()
        };
        return {
          ...next
        };
      },
      async readTree(commit, known) {
        if (known && !(sh.partial && sh.partial.commit === commit)) {
          const inc = await self.incrementalTree(commit, known);
          if (inc) return inc;
        }
        // SOG-0337 : une lecture arrêtée (limite, réseau) REPREND à sa page pour la même tête, elle ne recommence pas de zéro
        const resume = sh.partial && sh.partial.commit === commit ? sh.partial : null,
          out = resume ? resume.out : {};
        let url = resume ? resume.url : `${project}/repository/tree?ref=${encodeURIComponent(commit)}&recursive=true&per_page=100&pagination=keyset`,
          pages = resume ? resume.pages : 0,
          entries = resume ? resume.entries : 0;
        const resumedAt = resume ? pages : 0;
        sh.partial = resume || {
          commit,
          url,
          out,
          pages,
          entries
        };
        while (url) {
          if (++pages > 2000) throw new Error('GitLab tree: too many pages');
          if (pages > 1 && guard.pacing.gapMs) await guard.sleep(guard.pacing.gapMs);
          const r = await call(url, {
            suspectLimit: pages > 1,
            priority: 0 // l'arbre est un travail de fond : l'écran en vue (les lectures de fichiers) passe devant (SOG-0349)
          });
          for (const x of await r.json()) {
            entries++;
            if (x.type === 'blob') out[x.path] = x.id;
          }
          const next = /<([^>]+)>\s*;\s*rel="next"/.exec(r.headers.get('Link') || '');
          // le lien suivant doit rester sur l'API de cette instance (jamais ailleurs avec le jeton)
          url = next && next[1].startsWith(`${api}/`) ? next[1] : '';
          sh.partial = {
            commit,
            url,
            out,
            pages,
            entries
          };
        }
        sh.partial = null;
        treeOf.set(commit, out);
        sh.lastTree = { // ce que la dernière lecture de l'arbre a rendu : dit dans le diagnostic (SOG-0235 : un arbre lu en entier ?)
          commit: String(commit).slice(0, 12),
          pages,
          entries,
          blobs: Object.keys(out).length,
          resumedAt, // la page d'où la lecture a repris après une limite ou une coupure (0 : lue d'un trait)
          at: new Date().toISOString()
        };
        return {
          ...out
        };
      },
      /** Contenu d'un fichier (blob brut, UTF-8). */
      async read(path, sha, o = {}) {
        const r = await call(`${project}/repository/blobs/${encodeURIComponent(sha)}/raw`, {
          signal: o.signal,
          patient: o.patient,
          priority: o.priority,
          onStart: o.onStart
        });
        return new TextDecoder().decode(await G.bounded(r, o
          .max)); // plafonné : le plafond du cadre, que le module peut abaisser (SOG-0358)
      },
      /** Octets d'un fichier (une image : le logo de la compagnie), sans décodage. */
      async readBytes(path, sha, o = {}) {
        const r = await call(`${project}/repository/blobs/${encodeURIComponent(sha)}/raw`, {
          signal: o.signal,
          patient: o.patient,
          priority: o.priority,
          onStart: o.onStart
        });
        return G.bounded(r, o.max);
      },
      /** Un commit pour tout le lot [{ path, text (null : suppression) }] sur parent ; nouvelle tête. remote : arbre
       *  connu (une suppression d'un fichier absent du dépôt est sautée). */
      async commit(changes, message, parent, remote = null) {
        const known = remote?.tree || await self.tree(parent);
        changes = changes.filter(x => x.text !== null || x.path in known);
        if (!changes.length) return parent;
        if (await self.head() !== parent) throw conflict('branch moved');
        return post(actionsOf(changes, known), message, parent);
      },
      /** Publication de fichiers générés (frame/INTEGRATION.md § 15.2 ; boucle de la base commune) : un commit par groupe,
       *  chacun sur la tête relue juste avant ; une suppression d'un fichier absent est sautée. */
      publish: (groups, opts) => G.publish(groups, opts, {
        prepare: async (f, blob) => blob ? {
          path: f.path,
          blob: await G.b64(blob)
        } : {
          path: f.path,
          text: String(f.text ?? '')
        },
        async land(changes, removed, message) {
          const parent = await self.head(),
            known = await self.tree(parent),
            gone = removed.filter(p => p in known);
          const commit = await post(actionsOf([...changes, ...gone.map(path => ({
            path,
            text: null
          }))], known), message, '');
          return {
            commit,
            removed: gone.length
          };
        }
      })
    };
    return self;
  }
  FD.gitlab = gitlab;
})();
