// aerodb — la couche sol d'un terrain (V3 § 10.40 ; SOG-0046, SOG-0135, SOG-0841) : proc/ground/<OACI>.json lu et nettoyé (ground), lu dans
// OpenStreetMap par le lanceur (fetchGround : travail ground/fetch), où en est sa lecture (groundStatus), et la lecture qui suit les procédures d'un
// terrain (readGroundAfter). Sorti d'aerodb.js tel quel (déplacement, 7 déc. 2026 : son plafond d'I65) : même API, mêmes réponses. aerodb.js charge ce
// script au premier appel et crée UN service par service aerodb (create), avec ce qu'il lui prête : sa lecture des fichiers, son lecteur, ses révisions,
// le lanceur, son annonce des changements, son horloge, sa lecture des fichiers de procédures et son API (`api.ground`, `api.fetchGround` : ce que les
// bancs remplacent reste ce qui est appelé).
(function() {
  'use strict';
  if (window.AeroDBGround) return;

  function create({
    read,
    reader,
    revs,
    launcher,
    emit,
    now,
    valueOf,
    procSource,
    api,
    keepsOff = async () =>
      false // la décision unique des lectures d'office qui remplacent ce qui est gardé (flight_need.js `holds`, la clé de Réglages lue par le cadre) ; ce que aerodb.js prête ; défaut : lire
  }) {
    /** La couche sol d'un terrain (proc/ground/<OACI>.json, § 10.40) : le fichier du dépôt des données est une entrée NON FIABLE (chaque pilote peut y pousser) : copie bornée et nettoyée, jamais l'objet lu.
     *  Rend null si ce n'est pas un fichier « osm » de ce terrain ; sinon { icao, cycle, source, attribution, items } dont les éléments valides seuls restent (au plus 5 000 ; id « w123 » / « n45 », kind twy
     *  (ligne de 2 à 2 000 points) | park | hold (un point), nom de 16 signes au plus, sans signe de commande ni < > & " ', coordonnées finies dans le globe). */
    const GROUND_MAX = 5000,
      cleanGround = (k, v) => {
        if (!v || typeof v !== 'object' || v.icao !== k || v.source !== 'osm' || !Array.isArray(v.items)) return null;
        const pt = p => Array.isArray(p) && p.length >= 2 && Number.isFinite(p[0]) && Number.isFinite(p[1]) && Math.abs(p[0]) <= 180 &&
          Math.abs(p[1]) <= 90 ? [p[0], p[1]] : null,
          text = (s, n) => typeof s === 'string' ? s.replace(/[\u0000-\u001f\u007f-\u009f<>&"']/g, ' ').replace(/\s+/g, ' ').trim().slice(
            0, n) : '',
          items = [];
        for (const it of v.items.slice(0, GROUND_MAX)) {
          if (!it || typeof it !== 'object' || !['twy', 'park', 'hold', 'apron'].includes(it.kind) || typeof it.id !== 'string' || !
            /^[wn]\d{1,12}$/.test(it.id)) continue;
          const out = {
            id: it.id,
            kind: it.kind,
            name: text(it.name, 16)
          };
          if (it.kind === 'twy' || it.kind === 'apron') {
            const line = Array.isArray(it.line) ? it.line.slice(0, 2000).map(pt) : [];
            if (line.length < (it.kind === 'apron' ? 3 : 2) || line.includes(null)) continue;
            out.line = line;
            if (it.kind === 'apron') {
              const c = pt(it.point);
              if (!c) continue;
              out.point = c; // le centre de l'aire : où poser son nom
            }
          } else {
            if (it.kind === 'park' && it.gate === true) out.gate = true;
            if (it.kind === 'hold' && typeof it.rwy === 'string' && /^\d{2}[LRC]?(?:\/\d{2}[LRC]?)?$/.test(it.rwy)) out.rwy = it
              .rwy; // la piste que le repère protège (« 02/20 »)
            const p = pt(it.point);
            if (!p) continue;
            out.point = p;
          }
          items.push(out);
        }
        return {
          icao: k,
          cycle: typeof v.cycle === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(v.cycle) ? v.cycle : null,
          source: 'osm',
          attribution: text(v.attribution, 120) || '© OpenStreetMap contributors, ODbL',
          items
        };
      },
      groundBusy = new Map(), // OACI → lecture de la couche sol en cours
      groundSt = new Map(), // OACI → { state: 'ok' | 'failed', reason?, message?, at } : le dernier résultat (groundStatus)
      groundLoad = {
        at: -Infinity
      },
      /** Garde le résultat d'une lecture du sol (ni un « à blanc » ni une annulation) et annonce l'échec : on('change', { ground, groundFailed: true }). SOG-0841 (lot 2, c) : le poste occupé par une autre opération (409) n'est pas un échec du sol : `busy` (avec l'opération que le lanceur dit), annoncé { ground, groundBusy: true }, jamais « Sol non lu ». */
      noteGround = (k, out, auto = false) => {
        if (out?.ok === true && out.dry !== true) groundSt.set(k, {
          state: 'ok',
          at: now()
        });
        // SOG-0841 / SOG-0203 : une lecture SANS geste qui trouve le poste occupé (409, ou cédée puis abandonnée) se tait : rien de gardé, rien d'annoncé (le lanceur ne la met pas en
        // file ; la prochaine demande la refait) ; « Votre demande partira » serait faux. Un vrai échec reste dit (SOG-0135)
        else if (out?.ok === false && out.reason !== 'cancelled' && !(auto && (out.reason === 'busy' || (out.held === true && out.why ===
            'host-429')))) {
          groundSt.set(k, {
            state: out.reason === 'busy' ? 'busy' : 'failed',
            reason: String(out.reason || 'failed'),
            message: String(out.message || '').slice(0, 300),
            at: now(),
            running: out.reason === 'busy' && out.running || undefined,
            ...(Number.isFinite(out.wait) ? {
              wait: out.wait
            } : {})
          });
          emit({
            ground: k,
            [out.reason === 'busy' ? 'groundBusy' : 'groundFailed']: true
          });
        }
      },
      /** Les derniers résultats que le lanceur a gardés (travail ground/state, lecture seule) : pour un terrain sans résultat en mémoire (page rechargée) ; au plus une fois par minute, un lanceur occupé ou absent n'y change rien. */
      loadGroundState = async () => {
          if (typeof launcher?.job !== 'function' || !launcher.info?.() || launcher.info().lan || now() - groundLoad.at < 60000) return;
          groundLoad.at = now();
          const res = (await launcher.job('regen/job', {
            set: 'ground',
            verb: 'state',
            args: {}
          }).catch(() => null))?.result;
          if (res?.ok !== true || !res.aerodromes || typeof res.aerodromes !== 'object') return;
          for (const [k, v] of Object.entries(res.aerodromes).slice(0, 400)) {
            if (!/^[A-Z0-9]{4}$/.test(k) || !v || typeof v !== 'object' || groundSt.has(k)) continue;
            groundSt.set(k, v.ok === true ? {
              state: 'ok',
              at: String(v.at || '')
            } : {
              state: 'failed',
              reason: String(v.reason || 'failed').slice(0, 20),
              message: String(v.message || '').slice(0, 300),
              at: String(v.at || '')
            });
          }
        },
        /** La couche sol d'un terrain, lue à la suite de ses procédures (SOG-0135) si son fichier manque ou date d'avant le cycle en vigueur ; en arrière-plan : la réponse des procédures ne l'attend pas, un échec (lanceur occupé, rien dans OpenStreetMap, trop tôt) est sans suite. fetchGround dit le changement (on('change', { ground })). */
        readGroundAfter = k => {
          svc.readGroundAuto(k);
        },
        /** L'état de la lecture du sol d'un terrain, sans le fait « procédures lues » (groundStatus le comble). */
        stateOf = async k => {
          if (groundBusy.has(k)) return {
            state: 'reading'
          };
          if (!groundSt.has(k)) await loadGroundState();
          if (groundSt.has(k)) return {
            ...groundSt.get(k)
          };
          return {
            state: (await api.ground(k).catch(() => null)) ? 'ok' : 'none'
          };
        };
    const svc = {
      /** La couche sol d'un terrain (V3 § 10.40, SOG-0046) : { icao, cycle, source: 'osm', attribution, items [{ id, kind: 'twy' | 'park' | 'hold', name, line: [[lon, lat]…] | point: [lon, lat] }] } lue dans
       *  proc/ground/<OACI>.json (écrit par le travail ground/fetch du lanceur : OpenStreetMap, ODbL), ou null sans fichier, pour un code mal formé ou un fichier qui n'est pas celui du terrain. Le fichier
       *  est une entrée non fiable : copie bornée (5 000 éléments, 2 000 points par ligne, noms de 16 signes sans < > & " '), les éléments invalides retirés. L'attribution est à montrer tant que la couche est dessinée. */
      async ground(icao) {
        const k = String(icao || '').trim().toUpperCase();
        if (!/^[A-Z0-9]{4}$/.test(k)) return null;
        return cleanGround(k, valueOf(await read(`proc/ground/${k}.json`, true)));
      },
      /** Lit la couche sol d'un terrain dans OpenStreetMap par le lanceur (travail ground/fetch : UNE requête Overpass, ~30 s, jamais depuis la page) et l'installe dans proc/ground/ (un commit, sans envoi) :
       *  le geste du pilote depuis Données. Rend { ok: true, icao, items: { twy, park, hold }, bytes, truncated, warnings, commit, ground } ou { ok: false, reason, message?, wait? } — reason : 'bad-icao', 'no-launcher',
       *  'paired' (le geste se fait sur le poste), 'busy', 'too-soon' (30 s entre deux lectures ; `wait`), 'no-data' (rien d'OpenStreetMap dans l'aérodrome), 'cancelled', 'failed'. `onProgress({ step, done, total })`,
       *  `signal` (AbortSignal). `{ dry: true }` : à blanc, le plan seulement, rien d'appelé ni d'écrit. SOG-0841 (lot 2) : `auto` (3e argument, interne au service du sol : readGroundAuto seulement ; aerodb.js ne le transmet pas, aucun écran ne le pose, jamais « Lire le sol » ni « Réessayer ») marque la lecture SANS geste (`auto: true` au corps du travail : elle cède à un geste, le lanceur la reprend) ; `busy` porte `running`, l'opération que le lanceur dit (ctx.launcher.busy.text) : « pas maintenant », jamais un échec (et, pour une lecture sans geste, rien de gardé ni d'annoncé). */
      async fetchGround(icao, {
        onProgress,
        signal,
        dry,
        why
      } = {}, auto = false) {
        const k = String(icao || '').trim().toUpperCase(),
          no = (reason, more = {}) => ({
            ok: false,
            reason,
            ...more
          });
        if (!/^[A-Z0-9]{4}$/.test(k)) return no('bad-icao');
        if (signal?.aborted) return no('cancelled');
        if (typeof launcher?.job !== 'function' || !launcher.info?.()) return no('no-launcher');
        if (launcher.info().lan) return no('paired');
        if (groundBusy.has(k)) return no('busy');
        const run = (async () => {
          const r = await launcher.job('regen/job', {
            set: 'ground',
            verb: 'fetch',
            ...(typeof why === 'string' && why && why.length <= 24 ? {
              why
            } :
            {}), // SOG-0916 b (c) : le MOTIF vient de l'appelant (le lanceur le garde dans sa liste de travaux, `other` sans lui) ; AeroDB n'en invente aucun
            ...(auto === true && dry !== true ? {
              auto: true
            } : {}), // la clé n'existe que pour une lecture sans geste (K85 : un geste envoie le corps sans « auto »)
            args: dry === true ? {
              icao: k,
              dry: true
            } : {
              icao: k
            }
          }, {
            onProgress: st => {
              try {
                onProgress?.(st?.state === 'waiting' ?
                { // une cession (V3 Frame) : l'état seul, jamais step, done et total vides
                  state: 'waiting'
                } : {
                  step: st.step,
                  done: st.done,
                  total: st.total
                });
              } catch {
                /* écouteur du module en échec : la lecture continue */
              }
            },
            signal
          });
          if (!r) return no('no-launcher');
          const res = r.result;
          if (r.cancelled) return no('cancelled');
          if (res?.ok !== true) {
            if (r.status === 409) return no('busy', Object.fromEntries(Object.entries(r).filter(([key]) => key === 'running')));
            if (r.status === 429 || r.reason === 'too-soon') return no('too-soon', {
              wait: Number.isFinite(r.wait) ? r.wait : null
            });
            if (r.status === 403) return no('paired');
            if (r.state === 'cancelled') return no('cancelled');
            const why = res?.ok === false && typeof res.reason === 'string' ? res.reason : 'failed';
            return no(['no-data', 'cancelled', 'failed'].includes(why) ? why : 'failed', {
              message: String(res?.message || r.message || (r.offline ? 'launcher unreachable' : '')),
              ...(res?.held === true ? {
                held: true,
                why: String(res.why || '').slice(0, 20)
              } :
              {}), // le lanceur n'a rien demandé à l'hôte (pause d'une heure après un 429, ou déjà vu ce cycle) : noteGround le lit
              ...(Array.isArray(res?.warnings) ? {
                warnings: res.warnings
              } : {})
            });
          }
          if (res.dry === true) return {
            ok: true,
            dry: true,
            icao: k,
            plan: res.plan && typeof res.plan === 'object' ? res.plan : null
          };
          const path = `proc/ground/${k}.json`;
          revs.delete(
            path); // écrit par le lanceur hors de la couche de données : sa copie locale est périmée (comme fetchProcedures)
          if (typeof reader.revalidate === 'function') await Promise.resolve(reader.revalidate([path,
            'proc/ground/index.json'
          ])).catch(() => null);
          else await Promise.resolve(reader.evict?.(path)).catch(() => 0);
          return {
            ok: true,
            icao: k,
            items: res.items && typeof res.items === 'object' ? res.items : null,
            bytes: Number.isFinite(res.bytes) ? res.bytes : null,
            truncated: res.truncated === true,
            warnings: Array.isArray(res.warnings) ? res.warnings : [],
            commit: res.commit ?? null,
            ground: await api.ground(k)
          };
        })();
        groundBusy.set(k, run);
        let out = null;
        try {
          out = await run;
          noteGround(k, out, auto === true && dry !== true);
          return out;
        } finally {
          groundBusy.delete(k);
          // 23 déc. 2026 (« le sol est écrit mais la page dit aucun ») : l'annonce d'un sol écrit vient APRÈS le résultat gardé et le travail retiré ; avant, elle partait dans le travail : la page qui la reçoit lisait « en cours » et rien ne suivait
          if (out?.ok === true && out.dry !== true) emit({
            ground: k
          });
        }
      },
      /** Où en est la couche sol d'un terrain (SOG-0135, refus de recette du 10 nov. : une lecture du sol qui échoue ne se tait plus) : { state: 'none' (rien lu, rien tenté) | 'reading' | 'ok' | 'failed', reason?, message?, at?, wait? }. `failed` garde la raison
       *  (`busy` : le lanceur faisait autre chose ou envoyait ; `too-soon`, `failed` : Overpass occupé ou injoignable, `no-data` : OpenStreetMap n'a rien sur ce terrain…) et le texte du lanceur, tels que le dernier essai les a dits ; le lanceur garde le dernier résultat de chaque terrain
       *  (data/local/ground_state.json, travail ground/state) : ils survivent à un rechargement de la page. Le panneau Sol de la Carte et la ligne des procédures disent « Sol non lu : <raison> · Réessayer » (Réessayer : fetchGround). SOG-0841 (lot 2) : `busy` { reason: 'busy', running?, at } — la dernière lecture a trouvé le poste occupé par une autre opération (409, ou une lecture sans geste cédée puis abandonnée) : « pas maintenant », la phrase d'attente du cadre (ctx.launcher.busy.text(état)), jamais « Sol non lu », gardé dans la page seulement ; `none` porte `procs: true` quand les procédures du terrain sont lues (son fichier publié ou lu à la main) mais que son sol n'a jamais été tenté : un fait lu à chaque appel, jamais gardé ni écrit. */
      async groundStatus(icao) {
        const k = String(icao || '').trim().toUpperCase();
        if (!/^[A-Z0-9]{4}$/.test(k)) return {
          state: 'none'
        };
        // SOG-0841 (2a) : le fait « procédures lues » est comblé à CHAQUE lecture, quel que soit l'état, y compris un état venu du lanceur ou gardé avant ce champ ; jamais gardé,
        // jamais retiré tant que le fichier des procédures est là (les fichiers seulement : ni fiches construites, ni lanceur)
        const st = await stateOf(k),
          procs = await procSource(k).then(s => !!(valueOf(s.pub) || valueOf(s.man)), () => false);
        return procs ? {
          ...st,
          procs: true
        } : st;
      },
      /** La lecture du sol SANS geste du pilote (SOG-0203 : la Carte la demande quand elle montre un terrain ; SOG-0135 : celle qui suit les procédures) : rien si le lanceur tient le terrain pour le cycle en cours (verbe ground/state { icaos } → held, SA règle ground.is_current) ; avant : rien si le fichier du
       *  terrain est du cycle en vigueur ({ ok: true, icao, current: true }), sinon le travail ground/fetch marqué `auto: true` par AeroDB (aucun drapeau pour les écrans) : il cède à
       *  tout geste du pilote, le lanceur le reprend seul ; s'il trouve le poste occupé, est abandonné, ou l'hôte en pause une heure après un 429 (`held`, `why: 'host-429'`), il se tait (ni état, ni annonce). Rend la réponse de fetchGround ; jamais
       *  d'exception ; 'bad-icao' pour un code mal formé. */
      async readGroundAuto(icao, {
        why
      } = {}) {
        const k = String(icao || '').trim().toUpperCase();
        if (!/^[A-Z0-9]{4}$/.test(k)) return {
          ok: false,
          reason: 'bad-icao'
        };
        try {
          // « tenu » = la règle du LANCEUR (ground.is_current : le cycle en cours, ni passé ni futur), lue par le verbe de lecture ground/state { icaos } : la page ne rejuge pas le cycle (23 déc. 2026)
          const held = (await launcher?.job?.('regen/job', {
            set: 'ground',
            verb: 'state',
            args: {
              icaos: [k]
            }
          }).catch(() => null))?.result?.held;
          if (held && held[k] === true) return {
            ok: true,
            icao: k,
            current: true
          };
          // le sol est GARDÉ d'un cycle passé (son fichier est là, le lanceur ne le dit pas tenu) : le remplacer d'office est « tenir à jour », la case décide (l'ergonome, 31 déc. 2026) ; un sol ABSENT se lit toujours (le geste du pilote)
          if (await Promise.resolve().then(() => keepsOff(async () => !!await api.ground(k))).catch(() => false) === true) return {
            ok: true,
            icao: k,
            kept: true
          };
          return await svc.fetchGround(k, {
            why
          }, true);
        } catch {
          return {
            ok: false,
            reason: 'failed'
          };
        }
      },
      readGroundAfter
    };
    return svc;
  }

  window.AeroDBGround = {
    create
  };
})();
