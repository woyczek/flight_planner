// Maquette SOG-0664 (04/12/2026) : le SQUELETTE, première étape facultative de « Créer une mission » (décision de l'ergonome du 26/11).
// Les pages sog0664_*.html sont l'écran RÉEL de la suite figé le 04/12 (registre et mission inventés) ; ce script pose les ajouts de la
// conception selon ?s= — rien n'est écrit, aucun fichier n'est lu. Pages :
//   sog0664_creer_{390,1280}.html  — « Créer une mission » : ?s= (rien) l'écran d'aujourd'hui ; ?s=sq le squelette ouvert, réglages
//     d'origine ; ?s=sqr réglé (2 h 15, 2 équipes, rendez-vous, ravitaillement) ; ?s=sqn sans durée (rendez-vous seul : heure à donner).
//     Les réglages se manipulent : la ligne « Ce qui sera posé » suit.
//   sog0664_pose_{390,1280}.html   — l'atelier RÉEL ouvert sur la mission que « Poser le squelette » écrirait pour ?s=sqr : le déroulé
//     (Chronologie et cartes) ; ?s=pose ajoute la note du cadre.
//   sog0664_lieux_{390,1280}.html  — la même mission, l'itinéraire : les lieux « à placer ».
(() => {
  const S = new URLSearchParams(location.search).get('s') || '';
  const NN = ' ';
  /** La typographie française : espace fine avant : ; ! ? » et après «. */
  const fr = s => s.replace(/ ([:;!?»])/g, NN + '$1').replace(/« /g, '«' + NN);
  const esc = s => String(s).replace(/[&<>"]/g, c => ({
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;',
    '"': '&quot;'
  })[c]);
  const ED = '[data-module="missions"] [data-pane=editor]';

  // ---- la note du cadre (frame/app.js : .f-note dans #fNotes), posée à la main
  function note(text, kind = 'ok') {
    const box = document.getElementById('fNotes');
    if (!box) return;
    const n = document.createElement('div');
    n.className = 'f-note';
    n.dataset.kind = kind;
    n.innerHTML = `<span>${esc(fr(text))}</span><button type="button" data-x aria-label="Fermer">✕</button>`;
    box.append(n);
  }

  // le décor : une toile figée vide (le profil sans route) n'est pas une image cassée
  document.querySelectorAll('img[src=""]').forEach(i => {
    i.style.visibility = 'hidden'
  });

  if (/sog0664_pose_/.test(location.pathname)) {
    if (S === 'pose') note('Squelette posé : 4 lignes au déroulé, 3 lieux à placer.');
    return;
  }
  if (!/sog0664_creer_/.test(location.pathname) || !S) return;

  // ---- les règles du squelette (ce que le code fera, écrit ici pour la lecture de l'ergonome)
  // durées : celles de la V2 (XS à XL, le milieu de chaque fourchette), dites en heures
  const DURATIONS = [
    ['', 'Sans'],
    ['40', '40 min'],
    ['70', '1 h 10'],
    ['135', '2 h 15'],
    ['240', '4 h'],
    ['390', '6 h 30']
  ];
  const r5 = n => Math.max(5, Math.round(n / 5) * 5);
  /** Les lignes du déroulé posées : [titre, heure dite] ; l'heure « H+n » comme le déroulé l'écrit, « heure à donner » sans durée. */
  function lines(d, rdv, aar) {
    const at = f => d ? `à H+${r5(d * f)}` : '',
      out = [];
    if (rdv) out.push(['le rendez-vous', at(0.25)]);
    if (aar) out.push(['l\'entrée du ravitaillement', at(0.45)], ['le contact avec le ravitailleur', d ? `à H+${r5(d * 0.45) + 10}` :
      '10 min après l\'entrée'
    ]);
    if (d) out.push(['l\'arrivée prévue', `à H+${d}`]);
    return out;
  }

  function says(d, n, rdv, aar) {
    const ls = lines(d, rdv, aar),
      places = (rdv ? 1 : 0) + (aar ? 2 : 0),
      what = [rdv && 'le rendez-vous', aar && 'l\'entrée et le contact du ravitaillement'].filter(Boolean).join(', '),
      teams = Array.from({
        length: n
      }, (_, i) => `Équipe ${'ABCDEF'[i]}`);
    const li = [`<li>${n} équipe${n > 1 ? 's' : ''} : ${esc(teams.join(', '))}</li>`];
    if (ls.length) li.push(`<li>${ls.length} ligne${ls.length > 1 ? 's' : ''} au déroulé${d ? '' : `, heure${ls.length > 1 ? 's' : ''} à donner`} : ${esc(ls.map(([t, h]) => [t, h].filter(Boolean).join(' ')).join(', '))}</li>`);
    if (places) li.push(`<li>${places} lieu${places > 1 ? 'x' : ''} à placer : ${esc(what)}</li>`);
    return fr(`<p class="ms-skelhead">Ce qui sera posé :</p><ul class="ms-skellist">${li.join('')}</ul>`);
  }

  const INIT = {
    sq: {
      d: '',
      n: 1,
      rdv: false,
      aar: false
    },
    sqr: {
      d: '135',
      n: 2,
      rdv: true,
      aar: true
    },
    sqn: {
      d: '',
      n: 1,
      rdv: true,
      aar: false
    }
  } [S] || {
    d: '',
    n: 1,
    rdv: false,
    aar: false
  };

  const radio = (k, on) => `<span class="ms-skelradios" role="radiogroup">${[[0, 'Sans'], [1, 'Avec']].map(([v, l]) =>
    `<label class="fl-inline"><input type="radio" name="skel${k}" data-skel="${k}" value="${v}"${!!v === on ? ' checked' : ''}><span>${l}</span></label>`).join('')}</span>`;
  const group = `<div class="ms-atgrp" data-grp="skel" data-open="1"><button type="button" class="ms-atsum" data-step="skel" aria-expanded="true" aria-current="step">` +
    `<span class="ms-stepmark" aria-hidden="true" style="visibility:hidden"></span><b>Squelette</b><span class="ms-atline f-muted">${esc(fr('Facultatif : les premières lignes du déroulé'))}</span></button>` +
    `<div class="ms-atbody ms-skel" data-skelbody>` +
    `<p class="f-muted">${esc(fr('Pose en une fois les équipes, les lignes du déroulé et leurs lieux à placer. Tout se retouche ensuite.'))}</p>` +
    `<label class="f-field"><span>Durée du vol</span><select data-skel="d">${DURATIONS.map(([v, l]) => `<option value="${v}"${v === INIT.d ? ' selected' : ''}>${esc(l)}</option>`).join('')}</select></label>` +
    `<label class="f-field"><span>Équipes</span><select data-skel="n">${[1, 2, 3, 4, 5, 6].map(v => `<option${v === INIT.n ? ' selected' : ''}>${v}</option>`).join('')}</select></label>` +
    `<div class="f-field ms-skelrow"><span>Rendez-vous</span>${radio('rdv', INIT.rdv)}</div>` +
    `<div class="f-field ms-skelrow"><span>Ravitaillement en vol</span>${radio('aar', INIT.aar)}</div>` +
    `<div class="ms-skelsays" data-skelsays aria-live="polite"></div>` +
    `<div class="f-row ms-skelbtns"><button type="button" class="primary" data-skelpose>Poser le squelette</button><button type="button" data-skelpass>Passer</button></div>` +
    `</div></div>`;
  const css = `<style>
    ${ED} .ms-skel{display:flex;flex-direction:column;gap:10px}
    ${ED} .ms-skel>p{margin:0}
    ${ED} .ms-skelrow{display:flex;flex-direction:column;gap:4px}
    ${ED} .ms-skelradios{display:flex;gap:18px}
    ${ED} .ms-skelradios>label{display:inline-flex;align-items:center;gap:6px;margin:0}
    ${ED} .ms-skelsays{border-left:3px solid var(--sog-accent,#1a73e8);padding:2px 0 2px 10px}
    ${ED} .ms-skelhead{margin:0 0 2px;font-weight:600}
    ${ED} .ms-skellist{margin:0;padding-left:18px}
    ${ED} .ms-skelbtns{gap:8px;flex-wrap:wrap}
  </style>`;

  const steps = document.querySelector(`${ED} [data-steps]`);
  if (!steps) return;
  // le Cadre replié : le squelette est l'étape ouverte d'une mission neuve
  const cadre = steps.querySelector('[data-grp="cadre"]');
  if (cadre) {
    cadre.dataset.open = '';
    cadre.querySelector('.ms-atbody')?.remove();
    const sum = cadre.querySelector('.ms-atsum');
    sum?.setAttribute('aria-expanded', 'false');
    sum?.removeAttribute('aria-current');
  }
  steps.insertAdjacentHTML('afterbegin', css + group);
  const body = steps.querySelector('[data-skelbody]');
  const read = () => ({
    d: +body.querySelector('select[data-skel=d]').value || 0,
    n: +body.querySelector('select[data-skel=n]').value || 1,
    rdv: body.querySelector('input[data-skel=rdv]:checked')?.value === '1',
    aar: body.querySelector('input[data-skel=aar]:checked')?.value === '1'
  });
  const paint = () => {
    const v = read();
    body.querySelector('[data-skelsays]').innerHTML = says(v.d, v.n, v.rdv, v.aar);
  };
  body.addEventListener('change', paint);
  // les deux boutons, dans la maquette : « Poser » mène à la page de la mission posée, « Passer » à l'écran d'aujourd'hui
  body.querySelector('[data-skelpose]').onclick = () => {
    location.href = location.pathname.replace('creer', 'pose') + '?s=pose'
  };
  body.querySelector('[data-skelpass]').onclick = () => {
    location.href = location.pathname
  };
  paint();
})();
