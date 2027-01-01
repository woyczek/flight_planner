// Service worker du cadre V3 (frame/SPEC.md § 3.6) : l'appli démarre et tourne hors ligne. Il garde les fichiers de
// l'appli — le cadre (frame/…), les modules (modules/…) et l'icône — et seulement eux : les données (data/…, API GitHub)
// passent par la couche de données et son cache, les routes du lanceur (/__setup/…) et les pages V2 vont au réseau.
//   · copie servie tout de suite, revérifiée en arrière-plan (une adresse = son chemin, sans l'empreinte ?v= que le
//     lanceur ou la publication posent : une même copie quelle que soit l'empreinte) ;
//   · un fichier changé : la version suivante est relue ENTIÈRE dans un cache à part (STAGE), jamais dans celui que les
//     pages ouvertes lisent ; une relecture qui échoue en route est jetée (rien n'est mêlé), retentée plus tard ; complète,
//     les pages reçoivent « sog-frame-update » (le cadre propose de recharger) et elle remplace l'ancienne d'un coup au
//     chargement suivant d'une page (ou au « Recharger ») : une page ouverte ne reçoit jamais un fichier d'une autre version
//     que la sienne (31 oct. 2026 : Réglages vides — l'ancien app.js chargeait les réglages déjà relus, déplacés par R-S9) ;
//   · installation : les fichiers du cadre ; ensuite, ceux que la page demande (message « precache » : point d'entrée
//     de chaque module de l'application), puis tout fichier de l'appli au premier passage ;
//   · stockage des copies indisponible (navigateur privé, quota, panne) : le service worker s'installe quand même et
//     laisse passer au réseau — l'appli marche, sans le hors ligne.
// SOG-0840 : le nom du cache ne vient JAMAIS d'une page (un service worker n'a pas de variable que la page puisse poser) ; seul l'essai qui joue ce fichier dans un faux `self` (frame/lib/test/sw_update.html) en
// donne un de la famille d'essai « sog-frame-test-vN » : il ne touche alors jamais « sog-frame-v1 », le cache de l'application, et le vrai service worker ne touche jamais ceux de l'essai.
const TEST_CACHE = /^sog-frame-test-v\d+$/.test(self.SOG_FRAME_CACHE) ? self.SOG_FRAME_CACHE : '',
  CACHE = TEST_CACHE || 'sog-frame-v1',
  OWN = k => TEST_CACHE ? k.startsWith('sog-frame-test-') : k.startsWith('sog-frame-') && !k.startsWith(
    'sog-frame-test-'), // la famille que ce fichier nettoie : la sienne
  STAGE = `${CACHE}-next`, // la version suivante en cours de relecture, ou complète (READY) en attente d'un chargement
  SCOPE = new URL('./', self.location).pathname, // …/frame/
  ROOT = new URL('../', self.location).pathname, // racine de la suite
  SHELL = ['./', 'app.js', 'frame.css', 'design/tokens.css', 'design/primitives.css', 'design/metro.css', 'design/swiss.css',
    'design/cupertino.css', 'design/material.css', 'design/aqua.css', 'design/flightlog.css', 'design/tactique.css', 'lib/icons.js',
    'lib/plural.js',
    'lib/fault_text.js',
    'lib/signal_image.js',
    'lib/hit_target.js', 'lib/opacity_slider.js', 'lib/recette_verdicts.js', 'lib/recette_paths.js', 'lib/search_words.js',
    'lib/untrusted.js', 'lib/need_words.js', 'lib/guard_words.js',
    'manifest.webmanifest',
    'store/frame_data.js', 'store/transport_git.js', 'store/transport_github.js', 'store/transport_gitlab.js',
    'store/transport_launcher.js', 'aerodb/zones.js', 'aerodb/aircraft.js', 'aerodb/aerodb.js', 'aerodb/registry.js', 'aerodb/sheets.js',
    'aerodb/base_absent.js', 'aerodb/demo_sheets.json',
    'aerodb/pelican.js', 'aerodb/basulm.js', 'aerodb/delivered.js', 'aerodb/scoop.js', 'aerodb/words.js', 'aerodb/heli.js',
    'aerodb/heli_block.js',
    'aerodb/held.js', 'aerodb/perimeter.js',
    'aerodb/ground.js', 'aerodb/demo_flight.js', 'aerodb/demo_flight.json', 'aerodb/rad_take.js',
    // aerodb/lnmperf.js et aerodb/aar.js : chargés par aerodb à leur première demande, gardés alors (pas à l'installation)
    'settings/admin_links.js', 'settings/config.js', 'settings/join.js', 'lib/qr.js', 'lib/clipboard.js', 'lib/token_expiry.js',
    'lib/conflicts_screen.js', 'lib/long_tasks.js', 'lib/module_files.js', 'lib/company_logo.js', 'lib/esc.js', 'lib/typing.js',
    'lib/page_wait.js',
    'lib/classic_replay.js', 'lib/size_text.js',
    'lib/net_feeds.js',
    'lib/atc_watch.js',
    'lib/airspace_entry.js',
    'lib/ask_body.js', 'lib/day_text.js',
    'lib/csv.js',
    'settings/kit.js',
    'settings/sites_read.js',
    'settings/launcher.js',
    'settings/sync_summary.js', 'settings/sync_unsent.js',
    'settings/where.js', 'settings/backup_registry.js', 'settings/backup.js', 'settings/backup_screen.js',
    'settings/access.js', 'settings/diagnostic.js', 'settings/space.js', 'settings/jobs.js', 'lib/job_cause_words.js', 'lib/jobs_view.js',
    'lib/jobs_pill.js',
    'lib/sync_kind.js', 'lib/lang_pref.js', 'lib/level_block.js', 'lib/first_start.js', 'lib/ivao_mark.js', 'lib/presentation_link.js',
    'lib/cycle_line.js',
    'lib/sync_late.js',
    'lib/notes_more.js',
    'lib/launcher_note.js',
    'lib/publish_files.js',
    'lib/overlay.js',
    'lib/profiler_wait.js',
    'lib/kept_pages.js',
    'lib/side_pane.js',
    'lib/frame_screens.js',
    'lib/exit_guard.js',
    'lib/frame_menu.js',
    'lib/form_factor.js',
    'lib/notes_clear.js',
    'lib/limit_band.js',
    'lib/relay_queue.js',
    'lib/sync_ask.js',
    'lib/stale_tag.js',
    'lib/load_failed.js',
    'lib/relaunch.js',
    'lib/auto_base.js',
    'lib/launcher_stop.js',
    'lib/entry_level.js',
    'settings/admin.js',
    'settings/groups.js', 'settings/cards.js',
    'settings/actions.js',
    'settings/settings.js',
    'lib/markdown.js',
    'lib/dom.js', 'lib/current_flight.js', 'lib/held_doc.js', 'lib/flight_time.js', 'lib/flight_path.js', 'lib/vertical_path.js',
    'lib/procedures.js',
    'lib/wind.js', 'lib/adnames.js',
    'lib/fms.js', 'lib/time.js',
    'lib/geo.js', 'lib/mag_course.js', 'lib/launcher.js', 'lib/busy.js', 'lib/theme.js', 'lib/trail.js', 'lib/text.js', 'lib/fold.js',
    'lib/typed_lines.js',
    'lib/live_cadence.js', 'lib/need_watch.js', 'lib/need_flight.js', 'lib/need_say.js', 'lib/need_offer.js', 'lib/need_kit.js',
    'lib/need_memory.js',
    'lib/home_field.js', 'lib/ad_field.js', 'lib/suggest_list.js', // la phrase « se téléchargent » est lue à sa source (need_say.js)
    'help/tutorial_start.js',
    'help/help.js', 'help/roadmap.js', 'help/roadmap.json', 'help/recette.js', 'help/recette.json', 'help/signaler.js',
    // l'aide (manuel, tutoriels) : seulement dans la langue de l'appli, demandée par la page (message « precache ») ;
    // les autres langues et les captures des tutoriels sont gardées à leur première lecture
    '../assets/favicon-flight.svg'
  ];
// Poste avec lanceur (la page est servie par la boucle locale : localhost, 127.0.0.1) : le réseau est le lanceur de ce poste, à portée de main
// et toujours la dernière version ; la copie ne sert qu'à tenir si le lanceur est arrêté. Une nouvelle version s'y applique d'elle-même, sans
// question, dès le chargement de la page qui la suit (SOG-0168, 10 nov. 2026 : « l'utilisateur teste une vieille copie sans le savoir »).
// Sur un autre appareil (téléphone, GitHub Pages), la question « Recharger » reste : elle protège un vol en cours.
const LOCAL = ['localhost', '127.0.0.1', '[::1]', '::1'].includes(self.location.hostname);
/** Fichier de l'appli (gardé) ? Le cadre, les modules, l'icône ; pas les essais. */
const ours = u => u.origin === self.location.origin && (u.pathname.startsWith(SCOPE) || u.pathname.startsWith(`${ROOT}modules/`) || u
  .pathname === `${ROOT}assets/favicon-flight.svg`) && !u.pathname.includes('/test/');
/** Clé d'une copie : adresse sans requête ni ancre ; le dossier du cadre = sa page. */
const keyOf = url => {
  const u = new URL(url, self.location);
  return u.origin + (u.pathname === SCOPE ? `${SCOPE}index.html` : u.pathname);
};

/** Magasin des copies ; null s'il est indisponible. */
const store = () => caches.open(CACHE).catch(() => null);
/** Marque d'une version suivante complète, dans STAGE. */
const READY = `${self.location.origin}${SCOPE}__sog-stage-ready`;
self.addEventListener('install', e => {
  e.waitUntil((async () => {
    const c = await store();
    if (!c) return self.skipWaiting();
    await Promise.all(SHELL.map(async p => {
      const key = keyOf(new URL(p, self
        .location)); // la page : lue à l'adresse de sa copie, comme à chaque revérification
      try {
        const r = await fetch(key, {
          cache: 'no-cache'
        });
        if (r.ok) await c.put(key, r);
      } catch {
        /* hors ligne à l'installation : gardé au premier passage */
      }
    }));
    await self.skipWaiting();
  })());
});
self.addEventListener('activate', e => {
  e.waitUntil((async () => {
    for (const k of await caches.keys().catch(() => []))
      if (OWN(k) && k !== CACHE && k !== STAGE) await caches.delete(k).catch(() => {});
    await self.clients.claim();
  })());
});
self.addEventListener('message', e => {
  // « Recharger » de la page : un worker en attente prend la main ; sinon toutes les copies sont relues (cache ignoré),
  // puis la page en est prévenue (port de réponse) et recharge
  if (e.data?.type === 'skip-waiting') return void self.skipWaiting();
  if (e.data?.type === 'refresh') return void e.waitUntil((async () => {
    const c = await store();
    if (c && (await stageReady() || await refreshAll(c, false))) await swap(c);
    e.ports[0]?.postMessage({
      type: 'refreshed'
    });
  })());
  // « Vérifier maintenant » de la page (SOG-0876) : le cadre (app.js) relu sans cache et comparé à sa copie ; changé, ou la page ayant lu une version plus récente (force), la version
  // suivante entière est relue (refreshAll, qui prévient les pages) ; réponse { ok (le réseau a répondu), ready (une version suivante complète attend) } par le port
  if (e.data?.type === 'check') return void e.waitUntil((async () => {
    const c = await store();
    let ok = true,
      changed = !!e.data.force;
    if (c) try {
      const url = `${SCOPE}app.js`,
        r = await fetch(url, {
          cache: 'no-cache'
        }),
        old = await c.match(keyOf(url));
      ok = r.ok;
      if (r.ok && old && (await old.text()) !== await r.text()) changed = true;
    } catch {
      ok = false;
    }
    if (ok && changed && !LOCAL && !await stageReady()) await refreshAll(c);
    e.ports[0]?.postMessage({
      type: 'checked',
      ok,
      ready: await stageReady()
    });
  })());
  // points d'entrée des modules de l'application : gardés dès la première visite
  if (e.data?.type === 'precache') e.waitUntil((async () => {
    const c = await store();
    if (!c) return;
    for (const url of Array.isArray(e.data?.urls) ? e.data.urls.slice(0, 200) :
    []) { // un tableau, 200 adresses au plus (Sécurisation, 23 déc. 2026)
      // une adresse d'un autre site (un message mal formé ou forgé) n'est ni lue ni gardée : seulement ce que le cadre sert lui-même (ours)
      let u = null;

      try {
        u = new URL(url, self.location);
      } catch {
        /* adresse illisible : ignorée */
      }
      if (!u || !ours(u)) continue;
      if (await c.match(keyOf(url))) continue;
      try {
        const r = await fetch(url, {
          cache: 'no-cache'
        });
        if (r.ok) await c.put(keyOf(url), r);
      } catch {
        /* hors ligne : plus tard */
      }
    }
  })());
});
self.addEventListener('fetch', e => {
  const req = e.request,
    u = new URL(req.url);
  if (req.method !== 'GET' || !ours(u)) return; // données, API, lanceur, pages V2 : réseau, sans copie ici
  e.respondWith(serve(req, e));
});

let checking = null;
/** Copie tout de suite (revérifiée en arrière-plan), sinon réseau (gardé) ; hors ligne sans copie : 503. */
async function serve(req, e) {
  const c = await store();
  if (!c) return fetch(req).catch(() => new Response('offline', {
    status: 503,
    headers: {
      'x-sog-offline': '1'
    }
  }));
  // un chargement de page prend la version suivante complète, d'un coup, avant de lire quoi que ce soit ; avec le lanceur du poste, UNE demande
  // (son empreinte de ce qu'il sert) : égale à celle de la copie, rien d'autre n'est demandé ; différente, les copies sont relues d'abord
  if (req.mode === 'navigate' && LOCAL) await localCheck(c);
  else if (req.mode === 'navigate' && await stageReady()) await swap(c);
  const key = keyOf(req.url),
    hit = await c.match(key),
    old = hit?.clone(); // copie lue plus tard pour la comparaison (le corps de hit part à la page)
  // poste avec lanceur : la copie est celle du lanceur (empreinte vérifiée à la navigation), aucun fichier n'est revérifié un à un
  if (LOCAL && hit) {
    if (!await resyncing(c)) return hit;
    // SOG-0957 : la relecture des copies n'est pas finie (lanceur lent ou occupé, elle a dépassé les 4 s d'attente de la page) : une copie peut être
    // l'ancienne, une autre la nouvelle ; la page n'en reçoit aucune, elle lit le lanceur (la copie est gardée au passage, à jour) ; lanceur muet : la copie
    const r = await fetch(req.mode === 'navigate' ? key : req, {
      cache: 'no-cache'
    }).catch(() => null);
    if (!r?.ok) return hit;
    await c.put(key, r.clone()).catch(
      () => {}); // une copie qui ne se garde pas (quota, réponse partielle) : la page garde sa réponse, la relecture la reprendra
    return r;
  }
  // la page est revérifiée à l'adresse de sa copie (…/frame/index.html) : un serveur peut répondre autrement pour le
  // dossier (le lanceur ne pose ses empreintes ?v= que sur index.html) et chaque chargement verrait sinon une nouvelle
  // version — l'avis « Nouvelle version » revenait en boucle
  const net = fetch(req.mode === 'navigate' ? key : req, {
    cache: 'no-cache'
  }).then(async r => {
    if (!r.ok) return r;
    const changed = old && (await old.text()) !== (await r.clone().text());
    // gardé tout de suite seulement s'il manquait ; changé, il attend la version suivante entière (refreshAll), pour que
    // la page ouverte continue de lire des fichiers de sa propre version
    if (!old) await c.put(key, r.clone());
    if (changed && !LOCAL && !await stageReady()) checking ||= refreshAll(c).finally(() => checking = null);
    return r;
  }).catch(() => null);
  if (hit) {
    e.waitUntil(net);
    return hit;
  }
  return (await net) || new Response('offline', {
    status: 503,
    headers: {
      'x-sog-offline': '1'
    }
  });
}
/** Clé, dans le cache des copies, de l'empreinte du lanceur au moment où elles ont été relues. */
const STAMP = `${self.location.origin}${SCOPE}__sog-frame-stamp`;
/** Poste avec lanceur, à chaque navigation : UNE demande, l'empreinte de tout ce que le lanceur sert au cadre (GET /__setup/frame-stamp). Égale
 *  à celle de la copie : rien d'autre n'est demandé. Différente : toutes les copies relues d'abord (syncLocal ; la page attend 4 s au plus), puis la
 *  nouvelle empreinte gardée. Lanceur muet ou lent (2 s) : la copie. La page chargée est celle que le lanceur sert maintenant, au premier chargement
 *  qui suit un correctif, sans « nouvelle version » à accepter (SOG-0168). Au-delà des 4 s la relecture continue seule et la page lit le lanceur
 *  (serve) : elle ne reçoit jamais un mélange d'anciennes et de nouvelles copies (SOG-0957, changement de branche, lanceur occupé). */
async function localCheck(c) {
  let stamp = null;
  try {
    const r = await fetch(`${self.location.origin}${ROOT}__setup/frame-stamp`, {
      cache: 'no-store',
      headers: {
        'X-SOG-Setup': '1'
      },
      signal: AbortSignal.timeout?.(2000)
    });
    if (r.ok) stamp = String((await r.json())?.stamp || '') || null;
  } catch {
    /* lanceur muet ou lent : la copie */
  }
  if (!stamp) return;
  const mine = await (await c.match(STAMP))?.text();
  if (mine === stamp) return;
  // SOG-0957 : la relecture est notée EN COURS (l'empreinte gardée est vide) tant qu'elle n'est pas finie, même si la page ne l'attend plus : les
  // demandes qui suivent vont au lanceur (serve), et la relecture finie garde l'empreinte, ce que la course des 4 s ne faisait pas. Une seule à la fois.
  syncing ||= (async () => {
    await c.put(STAMP, new Response(''));
    const ok = await syncLocal(c);
    if (ok) await c.put(STAMP, new Response(stamp));
    return ok;
  })().catch(() => false).finally(() => syncing = null);
  await Promise.race([syncing, new Promise(r => setTimeout(() => r(false), 4000))]);
}
/** La relecture des copies en cours (une seule à la fois), ou null. */
let syncing = null;
/** Les copies sont-elles à moitié relues (empreinte gardée vide : relecture commencée, pas finie) ? Notée dans le cache : elle survit à l'arrêt du service worker. */
const resyncing = async c => await (await c.match(STAMP))?.text() === '';
/** Les copies relues auprès du lanceur (conditionnel : ETag, 304 sans corps) ; celle qui a changé est remplacée sur place, celle que le lanceur
 *  ne sert plus est retirée ; un échec (lanceur occupé) laisse la copie et rend false (l'empreinte n'est pas gardée : nouvel essai à la navigation
 *  suivante). */
async function syncLocal(c) {
  await caches.delete(STAGE).catch(() => {}); // une version suivante à moitié relue n'a plus d'objet
  let ok = true;
  await Promise.all((await c.keys()).map(async req => {
    if (req.url === STAMP) return;
    try {
      const had = await c.match(req),
        tag = had?.headers.get('etag'),
        r = await fetch(req.url, {
          cache: 'no-cache',
          headers: tag ? {
            'If-None-Match': tag
          } : {}
        });
      if (r.status === 304) return;
      if (r.status === 404) return void await c.delete(req);
      if (r.ok && (await had.clone().text()) !== (await r.clone().text())) await c.put(req.url, r);
    } catch {
      ok = false; // lanceur occupé ou arrêté : la copie reste
    }
  }));
  return ok;
}
/** La version suivante est-elle complète (STAGE marqué READY) ? */
const stageReady = async () => !!(await (await caches.open(STAGE).catch(() => null))?.match(READY));
/** Un fichier a changé : toutes les copies relues dans STAGE (la nouvelle version entière, jamais dans le cache que les
 *  pages lisent) ; une relecture qui échoue jette STAGE (nouvelle tentative au prochain passage) ; complète, marquée READY,
 *  puis les pages prévenues (tell). Rend true si la version suivante est complète. */
async function refreshAll(c, tell = true) {
  await caches.delete(STAGE).catch(() => {});
  const s = await caches.open(STAGE).catch(() => null);
  if (!s) return false;
  for (const req of await c.keys()) {
    try {
      const r = await fetch(req.url, {
        cache: 'no-cache'
      });
      if (r.ok) await s.put(req.url, r); // un fichier retiré de la suite (404) n'est pas repris
    } catch {
      await caches.delete(STAGE).catch(() => {}); // réseau perdu en route : rien n'est mêlé, nouvelle tentative plus tard
      return false;
    }
  }
  await s.put(READY, new Response('1'));
  if (!tell) return true;
  for (const client of await self.clients.matchAll({
      type: 'window'
    })) client.postMessage({
    type: 'sog-frame-update'
  });
  return true;
}
/** La version suivante complète remplace l'ancienne d'un coup (chargement d'une page, « Recharger ») : chaque copie de STAGE
 *  écrite, celles qu'elle n'a plus retirées, puis STAGE effacé. */
async function swap(c) {
  const s = await caches.open(STAGE).catch(() => null);
  if (!s || !await s.match(READY)) return;
  const keep = new Set();
  for (const req of await s.keys()) {
    if (req.url === READY) continue;
    keep.add(req.url);
    const r = await s.match(req);
    if (r) await c.put(req.url, r);
  }
  for (const req of await c.keys())
    if (!keep.has(req.url)) await c.delete(req);
  await caches.delete(STAGE).catch(() => {});
}
