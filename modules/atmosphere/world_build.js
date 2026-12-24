// V3 atmosphere — la ligne « Synoptique monde » (SOG-0138) : sans publication du synoptique monde, ou avec une publication de plus de 12 h,
// une ligne sur la carte le dit et offre « Construire » — le travail weather/world { action: 'build' } du lanceur de ce poste (tools/regen/
// weather.py, GFS 1° par NOMADS, environ 2 min), suivi pas à pas ; la couche arrive sur la carte quand il est fini. Sans lanceur, la ligne
// dit où le faire. Jamais d'appel hors du lanceur ; aucune écriture : le lanceur publie sous data/weather/world/ (jamais synchronisé).

import {
  esc
} from './fmt.js';

/** Au-delà, la publication est dite ancienne (un run GFS toutes les six heures : deux runs manqués). */
export const STALE_MS = 12 * 3600e3;
/** Les raisons d'un échec du travail, en mots du pilote (le code du lanceur, reason). */
const WHY = {
  'no-run': 'wbWhyNoRun',
  invalid: 'wbWhyInvalid',
  timeout: 'wbWhyTimeout',
  cancelled: 'wbWhyCancelled',
  'too-soon': 'wbWhySoon',
  failed: 'wbWhyFailed'
};

/** La ligne : box (l'élément), ctx (weather.world, launcher, notify), F (textes et dates), reload (relit la couche de la carte). */
export function createWorldBuild({
  box,
  ctx,
  F,
  reload,
  hold = null, // ctx.placeholder : la place de la bande tant que l'index n'est pas lu
  alive = () => true,
  followMs =
  10e3 // le pas de la lecture de l'index après une lecture que le lanceur vient de démarrer (la valeur d'essai est plus courte)
}) {
  const T = F.T;
  const S = {
    index: undefined, // undefined : pas encore lu ; null : aucune publication ; { built, run } sinon
    phase: 'idle', // idle | building | failed
    n: 0,
    total: 0,
    why: '',
    wait: 0,
    since: 0 // le début de la construction (ms) : la durée écoulée est dite tant que le lanceur ne donne pas de vraies étapes
  };
  let html = '',
    tick = 0;
  /** « 45 s », « 1 min 12 s » : la durée écoulée de la construction. */
  const lapse = ms => {
    const s = Math.max(0, Math.floor(ms / 1000));
    return s < 60 ? `${s} s` : `${Math.floor(s / 60)} ${T('wbMin')} ${s % 60} s`;
  };
  /** Réécrit la ligne seulement si son texte change. */
  function paint() {
    const old = S.index === null || (S.index && Date.now() - S.index.built * 1000 > STALE_MS),
      show = S.phase !== 'idle' || old; // pas de ligne tant que l'index n'est pas lu, ni pour une publication fraîche
    let h = '';
    if (show) {
      const can = !!ctx.launcher;
      // les étapes du lanceur (n/25) quand il en donne, une seule étape n'en est pas une ; la durée écoulée dans tous les cas
      if (S.phase === 'soon') h = `<span>${esc(T('wbSoon'))}</span> ${can ? `<button type="button" class="f-btn at-wb-go" data-at="wbReread">${esc(T('wbReread'))}</button>` : ''}`; // jamais un compte à rebours (SOG-0138)
      else if (S.phase === 'building') h = `<span role="status">${esc(T('wbBuilding'))}${S.total > 1 ? ` ${S.n}/${S.total}` : ''} · ${esc(lapse(Date.now() - S.since))}</span>`;
      else {
        const what = S.phase === 'failed' ? `${esc(T('wbFailed', {
          why: T(WHY[S.why] || 'wbWhyFailed', {
            n: S.wait
          })
        }))}` : S.index ? esc(T('wbOld', {
          at: F.fmtWhen(S.index.built)
        })) : esc(T('wbNone'));
        h = `<span${S.phase === 'failed' ? ' role="alert"' : ''}>${what}</span> ${can ? `<button type="button" class="f-btn at-wb-go" data-at="wbBuild">${esc(T(S.phase === 'failed' ? 'wbRetry' : 'wbBuild'))}</button>` : `<span class="at-wb-no">${esc(T('wbNoLauncher'))}</span>`}`;
      }
    }
    if (h !== html) {
      html = h;
      box.innerHTML = h;
    }
    if (!holding && box.hidden !== !h) box.hidden = !h;
  }
  let holding = !!hold;
  /** L'index lu : la bande garde sa hauteur si elle a quelque chose à dire, sinon la réserve s'en va (une fois). */
  function release() {
    if (!holding) return;
    holding = false;
    hold(!!html);
    paint();
  }
  /** L'index de la publication, tel que le cadre le garde. */
  function read() {
    return Promise.resolve(ctx.weather?.world?.()).then(w => {
      if (!alive()) return;
      S.index = w && Number.isFinite(+w.built) ? {
        built: +w.built
      } : null;
      paint();
      release();
    }, () => {
      if (!alive()) return;
      S.index = null;
      paint();
      release();
    });
  }
  /** Lance la construction (une à la fois) et la suit ; la couche de la carte est relue à la fin. */
  async function build() {
    if (S.phase === 'building' || !ctx.launcher) return;
    Object.assign(S, {
      phase: 'building',
      n: 0,
      total: 0,
      why: '',
      wait: 0,
      since: Date.now()
    });
    paint();
    // une horloge, pas un rattrapage : la durée écoulée avance chaque seconde (paint n'écrit que si le texte change), arrêtée à la fin
    clearInterval(tick);
    tick = setInterval(() => alive() && S.phase === 'building' ? paint() : clearInterval(tick), 1000);
    let r = null;
    try {
      r = await ctx.launcher.job('regen/job', {
        set: 'weather',
        verb: 'world',
        args: {
          action: 'build'
        }
      }, {
        onProgress: p => {
          if (p?.state === 'waiting')
            return; // la construction est cédée à un geste et remise en file (une vue sans compte : n = 0, total = 0) : la jauge garde sa dernière valeur, elle n'est ni remise à zéro ni repeinte
          if (!alive() || S.phase !== 'building') return;
          const n = Number.isFinite(+p?.done) ? +p.done : 0,
            total = Number.isFinite(+p?.total) ? +p.total : 0;
          if (n !== S.n || total !== S.total) {
            S.n = n;
            S.total = total;
            paint();
          }
        }
      });
    } catch {
      r = null;
    }
    clearInterval(tick);
    if (!alive()) return;
    const res = r?.result;
    if (r && r.ok !== false && !['error', 'cancelled', 'interrupted'].includes(r.state) && res?.ok !== false) {
      S.phase = 'idle';
      await reload(); // la couche : l'index relu sans attendre, ses échéances à leur tour
      await read();
      ctx.notify?.(T('wbDone'), 'info');
      return;
    }
    if (String(res?.reason || r?.reason || '') ===
      'too-soon') { // une construction vient d'avoir lieu : ce n'est pas un échec, la couche est relue tout de suite, « Relire » reste
      S.phase = 'soon';
      paint();
      reload();
      return;
    }
    S.phase = 'failed';
    S.why = r?.offline ? 'failed' : String(res?.reason || r?.reason || 'failed');
    S.wait = Number.isFinite(+r?.wait) ? Math.ceil(+r.wait) : 0;
    paint();
  }
  /** La météo du monde À LA DEMANDE (l'utilisateur, 24 déc. 2026 : « au plus toutes les 6 h ») : l'écran dit seulement « j'en ai besoin » à l'AFFICHAGE, au premier plan ; le lanceur décide et borne seul. Une fois par affichage : un
   *  écran qui reste ouvert ne redemande pas ; aucun mot à montrer, quelle que soit la réponse (la copie gardée et son âge restent à l'écran). */
  let asked = false;
  async function demand() {
    if (asked || !alive() || document.visibilityState !== 'visible' || typeof ctx.aerodb?.demandWorld !== 'function') return;
    asked = true;
    const r = await Promise.resolve(ctx.aerodb.demandWorld()).catch(() => null);
    if (alive() && r?.state === 'started') follow();
  }
  const builtOf = () => Promise.resolve(ctx.weather?.world?.()).then(w => w && Number.isFinite(+w.built) ? +w.built : null, () => null);
  /** Une lecture démarrée par le lanceur n'a pas de poignée côté page : la fin se lit à l'index publié, qui change (une lecture d'index par pas, six minutes au plus, arrêtée avec l'écran) ; la couche est relue à ce moment. */
  async function follow() {
    const was = await builtOf();
    for (let i = 0; i < 36 && alive(); i++) {
      await new Promise(r => setTimeout(r, followMs));
      if (!alive() || S.phase === 'building') return; // un « Construire » de la page suit déjà son travail
      if (await builtOf() !== was) {
        await reload();
        await read();
        return;
      }
    }
  }

  function demandOnShow() {
    if (document.visibilityState === 'visible') return demand();
    const onVisible = () => {
      if (!alive()) document.removeEventListener('visibilitychange', onVisible);
      else if (document.visibilityState === 'visible') {
        document.removeEventListener('visibilitychange', onVisible);
        demand();
      }
    };
    document.addEventListener('visibilitychange', onVisible); // l'onglet caché ne demande rien : la demande part quand il revient
  }
  box.addEventListener('click', e => {
    if (e.target.closest('[data-at="wbBuild"]')) build();
    else if (e.target.closest('[data-at="wbReread"]')) Promise.resolve(reload()).then(() =>
      read()); // relire la publication sans rien construire
  });
  paint();
  read();
  demandOnShow();
  return {
    state: S,
    build,
    demand,
    refresh: read,
    paint
  };
}
