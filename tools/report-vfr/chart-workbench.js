'use strict';
window.ChartWorkbench = (() => {
  const li = Math.max(0, ['fr', 'en', 'de', 'es'].indexOf(new URLSearchParams(location.search).get('lang') || 'fr'));
  const words = {
    allAreas: ['Toutes les zones', 'All areas', 'Alle Bereiche', 'Todas las zonas'],
    chooseTask: ['Choisis une page dans la file et suis ses tâches.', 'Choose a page in the queue and follow its tasks.',
      'Seite in der Liste wählen und Aufgaben befolgen.', 'Elige una página en la lista y sigue sus tareas.'
    ],
    hasPlan: ['Plan présent', 'Plan present', 'Draufsicht vorhanden', 'Planta presente'],
    noPlan: ['Page sans plan · table ou légende', 'No plan · table or legend page', 'Keine Draufsicht · Tabelle oder Legende',
      'Sin planta · tabla o leyenda'
    ],
    title: ['Cartes aéronautiques · atelier de lecture', 'Aeronautical charts · reading workbench', 'Luftfahrtkarten · Leseatelier',
      'Cartas aeronáuticas · taller de lectura'
    ],
    IAC: ['Approches', 'Approaches', 'Anflüge', 'Aproximaciones'],
    SID: ['SID · départs', 'SID · departures', 'SID · Abflüge', 'SID · salidas'],
    STAR: ['STAR · arrivées', 'STAR · arrivals', 'STAR · Ankünfte', 'STAR · llegadas'],
    VAC: ['VAC', 'VAC', 'VAC', 'VAC'],
    VACH: ['VACH', 'VACH', 'VACH', 'VACH'],
    OTHER: ['Autres', 'Other', 'Sonstige', 'Otras'],
    all: ['Toutes les pages', 'All pages', 'Alle Seiten', 'Todas las páginas'],
    todo: ['Pages à faire', 'Pages to do', 'Offene Seiten', 'Páginas pendientes'],
    done: ['Revue terminée', 'Review finished', 'Prüfung beendet', 'Revisión terminada'],
    plan: ['Vue en plan · coordonnées géographiques', 'Plan view · geographic coordinates', 'Draufsicht · geografische Koordinaten',
      'Vista en planta · coordenadas geográficas'
    ],
    profile: ['Profil vertical · distance / altitude', 'Vertical profile · distance / altitude', 'Höhenprofil · Strecke / Höhe',
      'Perfil vertical · distancia / altitud'
    ],
    unassigned: ['Zone non attribuée', 'Unassigned area', 'Nicht zugeordneter Bereich', 'Zona sin asignar'],
    'plan-area': ['Délimiter le plan', 'Outline the plan', 'Draufsicht abgrenzen', 'Delimitar la planta'],
    'plan-calibration': ['Caler longitude / latitude', 'Calibrate longitude / latitude', 'Länge / Breite kalibrieren',
      'Calibrar longitud / latitud'
    ],
    'profile-presence': ['Indiquer si un profil vertical est présent', 'Say whether a vertical profile is present',
      'Vorhandenes Höhenprofil angeben', 'Indicar si hay perfil vertical'
    ],
    'profile-area': ['Délimiter le profil vertical', 'Outline the vertical profile', 'Höhenprofil abgrenzen',
      'Delimitar el perfil vertical'
    ],
    'profile-calibration': ['Caler distance / altitude du profil', 'Calibrate profile distance / altitude',
      'Strecke / Höhe des Profils kalibrieren', 'Calibrar distancia / altitud del perfil'
    ],
    'trace-review': ['Contrôler les tracés utiles', 'Review the relevant paths', 'Relevante Pfade prüfen',
      'Revisar los trazados útiles'
    ],
    next: ['Page suivante à faire', 'Next page to do', 'Nächste offene Seite', 'Siguiente página pendiente'],
    page: ['Page', 'Page', 'Seite', 'Página'],
    vectors: ['vecteurs PDF', 'PDF vectors', 'PDF-Vektoren', 'vectores PDF'],
    routes: ['tracés géographiques reconnus', 'recognised geographic paths', 'erkannte geografische Pfade',
      'trazados geográficos reconocidos'
    ],
    local: ['Périmètre chargé dans cet atelier : {ad} AD, {charts} cartes, {pages} pages. Ce n’est pas un bilan national.',
      'Loaded workbench scope: {ad} AD, {charts} charts, {pages} pages. This is not a national audit.',
      'Geladener Umfang: {ad} AD, {charts} Karten, {pages} Seiten. Keine landesweite Bestandsaufnahme.',
      'Ámbito cargado: {ad} AD, {charts} cartas, {pages} páginas. No es un balance nacional.'
    ],
    counts: ['{v} vecteurs PDF · {r} tracés géographiques reconnus', '{v} PDF vectors · {r} recognised geographic paths',
      '{v} PDF-Vektoren · {r} erkannte geografische Pfade', '{v} vectores PDF · {r} trazados geográficos reconocidos'
    ],
    noRoutes: ['Les vecteurs sont des traits du PDF, pas encore des trajectoires reconnues. Commence par délimiter la zone à lire.',
      'Vectors are PDF strokes, not yet recognised trajectories. Start by outlining the area to read.',
      'Vektoren sind PDF-Striche, noch keine erkannten Flugwege. Zuerst den Lesebereich abgrenzen.',
      'Los vectores son trazos del PDF, aún no trayectorias reconocidas. Delimita primero la zona que se debe leer.'
    ],
    objectiveIAC: ['À vérifier : initiale, finale, approche interrompue et attentes. Le profil vertical se cale séparément du plan.',
      'Review initial/final/missed approaches and holds. Calibrate the vertical profile separately from the plan.',
      'Anfangs-, End-, Fehlanflug und Warteschleifen prüfen. Höhenprofil getrennt von der Draufsicht kalibrieren.',
      'Revisar aproximación inicial, final, frustrada y esperas. Calibrar el perfil vertical por separado.'
    ],
    objectiveSID: ['À vérifier : trajectoires de départ et transitions. Séparer tout profil de montée.',
      'Review departure paths and transitions. Separate any climb profile.',
      'Abflugwege und Übergänge prüfen. Steigprofil getrennt behandeln.',
      'Revisar salidas y transiciones. Separar cualquier perfil de ascenso.'
    ],
    objectiveSTAR: ['À vérifier : trajectoires d’arrivée et transitions. Séparer tout profil de descente.',
      'Review arrival paths and transitions. Separate any descent profile.',
      'Anflugwege und Übergänge prüfen. Sinkprofil getrennt behandeln.',
      'Revisar llegadas y transiciones. Separar cualquier perfil de descenso.'
    ],
    objectiveVAC: ['À vérifier : circuits, entrées/sorties et points de report. Écarter légende, cartouche et pictogrammes.',
      'Review circuits, entry/exit paths and reporting points. Exclude legend, title block and pictograms.',
      'Platzrunden, Ein-/Ausflugwege und Meldepunkte prüfen. Legende, Kartenkopf und Symbole ausschließen.',
      'Revisar circuitos, entradas/salidas y puntos de notificación. Excluir leyenda, cajetín y pictogramas.'
    ],
    regionHelp: ['Clique deux coins opposés de la zone du PDF. Le plan et le profil ne doivent pas se recouvrir.',
      'Click two opposite corners of the PDF panel. Plan and profile must not overlap.',
      'Zwei gegenüberliegende Ecken im PDF anklicken. Draufsicht und Profil dürfen sich nicht überlappen.',
      'Marca dos esquinas opuestas del panel. Planta y perfil no deben solaparse.'
    ],
    planHelp: [
      'Clique deux repères de longitude puis deux de latitude sur la grille du plan. Saisis leurs valeurs publiées, pas celles du profil vertical.',
      'Click two longitude ticks, then two latitude ticks on the plan grid. Enter their published values, not profile values.',
      'Zwei Längen- und zwei Breitengradmarken der Draufsicht anklicken und veröffentlichte Werte eingeben; keine Profilwerte.',
      'Marca dos referencias de longitud y dos de latitud de la planta e introduce sus valores publicados, no los del perfil.'
    ],
    profileHelp: ['Clique deux repères de distance puis deux d’altitude. Précise le DME ou le seuil utilisé et distingue ALT de HGT.',
      'Click two distance ticks, then two altitude ticks. Identify the DME/threshold reference and distinguish ALT from HGT.',
      'Zwei Strecken- und zwei Höhenmarken anklicken. DME-/Schwellenbezug sowie ALT oder HGT angeben.',
      'Marca dos referencias de distancia y dos de altitud. Indica el DME/umbral y distingue ALT de HGT.'
    ],
    hasProfile: ['Profil présent', 'Profile present', 'Profil vorhanden', 'Perfil presente'],
    noProfile: ['Aucun profil sur cette page', 'No profile on this page', 'Kein Profil auf dieser Seite',
      'Sin perfil en esta página'
    ],
    lon1: ['Longitude 1', 'Longitude 1', 'Längengrad 1', 'Longitud 1'],
    lon2: ['Longitude 2', 'Longitude 2', 'Längengrad 2', 'Longitud 2'],
    lat1: ['Latitude 1', 'Latitude 1', 'Breitengrad 1', 'Latitud 1'],
    lat2: ['Latitude 2', 'Latitude 2', 'Breitengrad 2', 'Latitud 2'],
    distance1: ['Distance 1 · NM', 'Distance 1 · NM', 'Strecke 1 · NM', 'Distancia 1 · NM'],
    distance2: ['Distance 2 · NM', 'Distance 2 · NM', 'Strecke 2 · NM', 'Distancia 2 · NM'],
    altitude1: ['Altitude/hauteur 1 · ft', 'Altitude/height 1 · ft', 'Höhe 1 · ft', 'Altitud/altura 1 · ft'],
    altitude2: ['Altitude/hauteur 2 · ft', 'Altitude/height 2 · ft', 'Höhe 2 · ft', 'Altitud/altura 2 · ft'],
    pick: ['Repérer sur le PDF', 'Pick on the PDF', 'Im PDF markieren', 'Marcar en el PDF'],
    picked: ['Repère placé', 'Reference picked', 'Marke gesetzt', 'Referencia marcada'],
    reference: ['Référence de distance', 'Distance reference', 'Streckenbezug', 'Referencia de distancia'],
    datum: ['Référence verticale', 'Vertical reference', 'Höhenbezug', 'Referencia vertical'],
    station: ['Indicatif DME', 'DME identifier', 'DME-Kennung', 'Indicativo DME'],
    choose: ['À préciser', 'Specify', 'Angeben', 'Indicar'],
    DME: ['DME · station nommée', 'DME · named station', 'DME · benannte Station', 'DME · estación indicada'],
    THR: ['Distance au THR', 'Distance to THR', 'Entfernung zu THR', 'Distancia al THR'],
    DTHR: ['Distance au DTHR', 'Distance to DTHR', 'Entfernung zu DTHR', 'Distancia al DTHR'],
    PATH: ['Distance le long du trajet', 'Along-path distance', 'Strecke entlang des Pfads', 'Distancia recorrida'],
    AMSL: ['ALT · ft AMSL', 'ALT · ft AMSL', 'ALT · ft AMSL', 'ALT · ft AMSL'],
    HGT: ['HGT · ft (hauteur)', 'HGT · ft (height)', 'HGT · ft (Höhe)', 'HGT · ft (altura)'],
    cancel: ['Annuler le repérage', 'Cancel picking', 'Markierung abbrechen', 'Cancelar marcado'],
    invalid: ['Zone ou référence invalide : vérifie les limites et les deux repères distincts de chaque axe.',
      'Invalid area/reference: check bounds and two distinct ticks on each axis.',
      'Ungültiger Bereich/Bezug: Grenzen und zwei verschiedene Marken je Achse prüfen.',
      'Zona/referencia no válida: comprueba límites y dos marcas distintas por eje.'
    ],
    ready: ['Calage renseigné · à vérifier sur le PDF', 'Calibration entered · verify against the PDF',
      'Kalibrierung erfasst · am PDF prüfen', 'Calibración introducida · comprobar en el PDF'
    ],
    pending: ['Repères à compléter', 'References incomplete', 'Marken unvollständig', 'Referencias incompletas'],
    finish: ['Terminer la revue de cette page', 'Finish reviewing this page', 'Prüfung dieser Seite abschließen',
      'Terminar revisión de esta página'
    ],
    reopen: ['Rouvrir la revue', 'Reopen review', 'Prüfung erneut öffnen', 'Reabrir revisión'],
    unfinished: ['Complète d’abord les zones et les repères demandés.', 'Complete the required panels/references first.',
      'Zuerst die benötigten Bereiche und Marken ergänzen.', 'Completa primero los paneles y referencias requeridos.'
    ],
    empty: ['Aucune page de cette catégorie dans le lot chargé.', 'No page of this category in the loaded batch.',
      'Keine Seite dieser Kategorie im geladenen Satz.', 'No hay páginas de esta categoría en el lote cargado.'
    ],
    raw: ['Vecteurs bruts : aucun classement plan/profil supposé.', 'Raw vectors: no assumed plan/profile classification.',
      'Rohvektoren: keine angenommene Plan-/Profilzuordnung.', 'Vectores brutos: sin clasificación supuesta de planta/perfil.'
    ],
    purpose: ['Tracé concerné', 'Path being reviewed', 'Geprüfter Pfad', 'Trazado revisado'],
    initial: ['Approche initiale', 'Initial approach', 'Anfangsanflug', 'Aproximación inicial'],
    final: ['Finale', 'Final', 'Endanflug', 'Final'],
    missed: ['Approche interrompue', 'Missed approach', 'Fehlanflug', 'Aproximación frustrada'],
    hold: ['Attente', 'Hold', 'Warteschleife', 'Espera'],
    departure: ['Départ / transition', 'Departure / transition', 'Abflug / Übergang', 'Salida / transición'],
    arrival: ['Arrivée / transition', 'Arrival / transition', 'Ankunft / Übergang', 'Llegada / transición'],
    circuit: ['Circuit', 'Circuit', 'Platzrunde', 'Circuito'],
    entry: ['Entrée / sortie', 'Entry / exit', 'Einflug / Ausflug', 'Entrada / salida'],
    reporting: ['Point de report', 'Reporting point', 'Meldepunkt', 'Punto de notificación'],
    area: ['Zone affichée', 'Displayed area', 'Angezeigter Bereich', 'Zona mostrada'],
    stale: [
      'Le PDF ou le détecteur a changé. Exporte les constats précédents avant de reprendre la revue sur la nouvelle extraction.',
      'The PDF or detector changed. Export the previous findings before restarting review on the new extraction.',
      'PDF oder Detektor geändert. Frühere Befunde vor der neuen Prüfung exportieren.',
      'El PDF o el detector ha cambiado. Exporta las observaciones anteriores antes de revisar la nueva extracción.'
    ],
    legacyHelp: ['Points orange : extraction ; points rouges : correction. Clique un sommet pour le repérer sur la carte.',
      'Orange points: extraction; red points: correction. Select a vertex to locate it on the map.',
      'Orange Punkte: Extraktion; rote Punkte: Korrektur. Eckpunkt zur Kartenposition auswählen.',
      'Puntos naranjas: extracción; rojos: corrección. Selecciona un vértice para localizarlo en el mapa.'
    ],
    pageCounts: ['{v} vecteurs PDF sur cette page · {r} tracés géographiques reconnus · {o} vecteurs non exposés',
      '{v} PDF vectors on this page · {r} recognised geographic paths · {o} omitted vectors',
      '{v} PDF-Vektoren auf dieser Seite · {r} erkannte geografische Pfade · {o} nicht angezeigte Vektoren',
      '{v} vectores PDF en esta página · {r} trazados geográficos reconocidos · {o} vectores omitidos'
    ]
  };
  const t = (key, v = {}) => String(words[key]?.[li] || key).replace(/\{(\w+)\}/g, (_, k) => v[k] ?? '{' + k + '}');
  const el = (tag, text) => {
    const n = document.createElement(tag);
    if (text) n.textContent = text;
    return n;
  };
  const families = ['IAC', 'SID', 'STAR', 'VAC', 'VACH'];
  let session = null,
    view = null,
    mode = null,
    first = null,
    callbacks = {},
    shown = new Set(families),
    filter = 'todo',
    message = '';
  const family = (kind, c = {}) => c.family || c.source?.family || kind.split('-')[0];
  const ready = refs => Array.isArray(refs) && refs.length === 4 && refs.every(r => Array.isArray(r?.pdfXY) && r.pdfXY.length === 2 && r
    .pdfXY.every(Number.isFinite) && Number.isFinite(r.value)) && Math.abs(refs[0].pdfXY[0] - refs[1].pdfXY[0]) >= 5 && Math.abs(refs[
    2].pdfXY[1] - refs[3].pdfXY[1]) >= 5 && refs[0].value !== refs[1].value && refs[2].value !== refs[3].value;

  function record() {
    if (!session || !view) return null;
    const pages = session.feedback.pages ||= [];
    let r = pages.find(r => r.chartKind === view.kind && r.page === view.page.pdfPage);
    const source = session.ad.vac.charts[view.kind].source;
    if (r && (r.sourceSha256 !== source.sha256 || r.detectorSignature !== view.page.detectorSignature)) return null;
    if (!r) {
      r = {
        chartKind: view.kind,
        page: view.page.pdfPage,
        sourceSha256: source.sha256,
        detectorSignature: view.page.detectorSignature,
        plan: null,
        profile: null,
        reviewed: false
      };
      pages.push(r);
    }
    return r;
  }

  function needs(page, kind, r = {}) {
    const out = [],
      p = r.plan || {},
      v = r.profile || {};
    if (p.present !== false) {
      if (!p.boundsPdf && !page.calibration) out.push('plan-area');
      if (!ready(p.references) && !page.calibration) out.push('plan-calibration');
    }
    if (['IAC', 'SID', 'STAR'].includes(kind) && v.present == null) out.push('profile-presence');
    if (v.present) {
      if (!v.boundsPdf) out.push('profile-area');
      if (!ready(v.references) || !v.distanceReference || !v.verticalDatum || v.distanceReference === 'DME' && !v.station) out.push(
        'profile-calibration');
    }
    if (!r.reviewed) out.push('trace-review');
    return out;
  }

  function taskList(s = session) {
    if (!s) return [];
    return Object.entries(s.ad.vac.charts).flatMap(([kind, c]) => (c.pages || []).map(p => {
      let r = s.feedback?.pages?.find(r => r.chartKind === kind && r.page === p.pdfPage);
      if (r?.sourceSha256 !== c.source.sha256 || r?.detectorSignature !== p.detectorSignature) r = {};
      return {
        chartKind: kind,
        page: p.pdfPage,
        family: family(kind, c),
        title: c.source.title || c.source.name || kind,
        vectors: p.pixelCandidates?.length || 0,
        routes: p.features?.length || 0,
        omitted: p.omitted || 0,
        needs: needs(p, family(kind, c), r || {})
      };
    }));
  }

  function configure(cb) {
    callbacks = cb;
    document.title = t('title');
    document.getElementById('workbenchTitle').textContent = t('title');
    const bar = document.getElementById('familyFilters');
    bar.replaceChildren();
    for (const f of families) {
      const l = el('label'),
        input = el('input');
      input.type = 'checkbox';
      input.id = 'show' + f;
      input.checked = true;
      input.onchange = () => {
        input.checked ? shown.add(f) : shown.delete(f);
        callbacks.filterChanged?.();
      };
      const count = callbacks.entries().flatMap(entryTasks).filter(task => task.family === f).length;
      l.append(input, document.createTextNode(t(f) + ' (' + count + ')'));
      bar.append(l);
    }
    const select = document.getElementById('taskFilter');
    for (const k of ['todo', 'all', 'plan-calibration', 'profile-calibration', 'trace-review', 'done']) select.add(new Option(t(k), k));
    select.onchange = () => {
      filter = select.value;
      callbacks.inventoryChanged?.();
      callbacks.detailsChanged?.();
    };
    document.getElementById('nextWork').textContent = t('next');
    document.getElementById('nextWork').onclick = next;
  }

  function visible(kind, c) {
    return shown.has(family(kind, c));
  }

  function matching(tasks) {
    return tasks.filter(x => shown.has(x.family) && (filter === 'all' || filter === 'todo' && x.needs.length || filter === 'done' && !x
      .needs.length || x.needs.includes(filter)));
  }

  function entryTasks(entry) {
    return callbacks.session?.(entry.icao) ? taskList(callbacks.session(entry.icao)) : entry.work || [];
  }

  function summary(entry) {
    const list = entryTasks(entry),
      v = list.reduce((n, x) => n + x.vectors, 0),
      r = list.reduce((n, x) => n + x.routes, 0);
    return t('counts', {
      v,
      r
    });
  }

  function updateGlobal(entries) {
    const list = entries.flatMap(entryTasks);
    document.getElementById('globalStatus').textContent = t('local', {
      ad: entries.length,
      charts: entries.reduce((n, e) => n + Object.keys(e.sources || {}).length, 0),
      pages: list.length
    });
  }

  function mount(s) {
    session = s;
    s.feedback ||= {
      icao: s.ad.ad,
      findings: []
    };
    s.feedback.pages ||= [];
    mode = null;
    first = null;
    view = null;
  }

  function changed() {
    session.dirtyFeedback = true;
    const r = record();
    if (r) r.reviewed = false;
    callbacks.inventoryChanged?.();
    callbacks.detailsChanged?.();
    callbacks.calibrationChanged?.();
  }

  function begin(action) {
    mode = action;
    first = null;
    message = action.type === 'bounds' ? t('regionHelp') : t(action.panel === 'plan' ? 'planHelp' : 'profileHelp');
    render();
    view.redraw();
  }

  function parseCoordinate(text, axis) {
    text = String(text).trim().replace(',', '.').toUpperCase();
    if (!text) return null;
    let value;
    if (/^[+-]?\d+(?:\.\d+)?$/.test(text)) value = Number(text);
    else {
      const m = /^(\d{1,3})(?:°|\s)\s*(\d{1,2}(?:\.\d+)?)?\s*(?:['′]|\s)?\s*(\d{1,2}(?:\.\d+)?)?\s*(?:["″]|'')?\s*([NSEW])$/.exec(text);
      if (!m || Number(m[2] || 0) >= 60 || Number(m[3] || 0) >= 60 || !(axis === 'lon' ? 'EW' : 'NS').includes(m[4])) return null;
      value = (Number(m[1]) + Number(m[2] || 0) / 60 + Number(m[3] || 0) / 3600) * ('SW'.includes(m[4]) ? -1 : 1);
    }
    return Number.isFinite(value) && Math.abs(value) <= (axis === 'lon' ? 180 : 85) ? value : null;
  }

  function refsControls(panel, r, container) {
    const data = r[panel];
    if (!data?.boundsPdf) return;
    container.append(el('p', t(panel === 'plan' ? 'planHelp' : 'profileHelp')));
    if (panel === 'profile') {
      for (const [field, keys] of [
          ['distanceReference', ['', 'DME', 'THR', 'DTHR', 'PATH']],
          ['verticalDatum', ['', 'AMSL', 'HGT']]
        ]) {
        const l = el('label', t(field === 'distanceReference' ? 'reference' : 'datum')),
          s = el('select');
        s.dataset.calibrationField = field;
        for (const k of keys) s.add(new Option(t(k || 'choose'), k));
        s.value = data[field] || '';
        s.onchange = () => {
          data[field] = s.value || null;
          changed();
          render();
        };
        l.append(s);
        container.append(l);
      }
      if (data.distanceReference === 'DME') {
        const l = el('label', t('station')),
          i = el('input');
        i.value = data.station || '';
        i.maxLength = 8;
        i.dataset.calibrationField = 'station';
        i.onchange = () => {
          data.station = i.value.trim().toUpperCase();
          changed();
          render();
        };
        l.append(i);
        container.append(l);
      }
    }
    for (let n = 0; n < 4; n++) {
      const row = el('div');
      row.className = 'calibration-reference';
      const key = (panel === 'plan' ? ['lon1', 'lon2', 'lat1', 'lat2'] : ['distance1', 'distance2', 'altitude1', 'altitude2'])[n];
      const l = el('label', t(key)),
        i = el('input');
      i.type = 'text';
      i.inputMode = 'decimal';
      i.dataset.reference = panel + ':' + n;
      i.placeholder = panel === 'plan' ? (n < 2 ? '000°40′W' : '44°40′N') : (n < 2 ? '10.0' : '3000');
      i.value = data.references?.[n]?.value ?? '';
      i.onchange = () => {
        const value = panel === 'plan' ? parseCoordinate(i.value, n < 2 ? 'lon' : 'lat') : (i.value.trim() ? Number(i.value.replace(
          ',', '.')) : null);
        const limit = panel === 'plan' ? (n < 2 ? [-180, 180] : [-85, 85]) : (n < 2 ? [0, 2000] : [-1500, 66000]);
        if (i.value.trim() && (value === null || !Number.isFinite(value) || value < limit[0] || value > limit[1])) {
          i.setCustomValidity(t('invalid'));
          i.reportValidity();
          return;
        }
        i.setCustomValidity('');
        data.references ||= [null, null, null, null];
        data.references[n] = {
          ...(data.references[n] || {
            pdfXY: null
          }),
          value
        };
        changed();
        render();
      };
      const b = el('button', t(data.references?.[n]?.pdfXY ? 'picked' : 'pick'));
      b.dataset.pick = panel + ':' + n;
      b.onclick = () => begin({
        type: 'reference',
        panel,
        index: n
      });
      l.append(i);
      row.append(l, b);
      container.append(row);
    }
    container.append(el('p', t(ready(data.references) ? 'ready' : 'pending')));
  }

  function render() {
    if (!session || !view) return;
    const box = document.getElementById('workPanel');
    box.replaceChildren();
    const r = record();
    if (!r) {
      box.append(el('p', t('stale')));
      return;
    }
    const chart = session.ad.vac.charts[view.kind],
      kind = family(view.kind, chart),
      todo = needs(view.page, kind, r);
    box.append(el('h2', t(kind) + ' · ' + t('page') + ' ' + view.page.pdfPage), el('p', chart.source.title || chart.source.name), el(
      'p', t('pageCounts', {
        v: view.page.pixelCandidates?.length || 0,
        r: view.page.features?.length || 0,
        o: view.page.omitted || 0
      })), el('p', t(kind === 'VACH' ? 'objectiveVAC' : 'objective' + kind)));
    const steps = el('ol');
    steps.className = 'work-steps';
    for (const k of todo.length ? todo : ['done']) steps.append(el('li', t(k)));
    box.append(steps);
    for (const panel of ['plan', 'profile']) {
      const section = el('details');
      section.open = panel === 'plan' || !!r.profile?.present;
      section.dataset.panel = panel;
      section.append(el('summary', t(panel)));
      {
        const choices = el('div');
        for (const [label, value] of [
            [panel === 'plan' ? 'hasPlan' : 'hasProfile', true],
            [panel === 'plan' ? 'noPlan' : 'noProfile', false]
          ]) {
          const b = el('button', t(label));
          b.dataset[panel + 'Present'] = String(value);
          b.setAttribute('aria-pressed', String(r[panel]?.present === value));
          b.onclick = () => {
            mode = null;
            first = null;
            message = '';
            r[panel] = value ? {
              ...r[panel],
              present: true
            } : {
              present: false
            };
            changed();
            render();
            view.redraw();
          };
          choices.append(b);
        }
        section.append(choices);
      }
      if (panel === 'plan' && r.plan?.present !== false || panel === 'profile' && r.profile?.present) {
        const b = el('button', t(panel === 'plan' ? 'plan-area' : 'profile-area'));
        b.dataset.outline = panel;
        b.onclick = () => begin({
          type: 'bounds',
          panel
        });
        section.append(b);
        refsControls(panel, r, section);
      }
      box.append(section);
    }
    const status = el('p', message);
    status.id = 'calibrationStatus';
    status.setAttribute('role', 'status');
    box.append(status);
    const cancel = el('button', t('cancel'));
    cancel.hidden = !mode;
    cancel.onclick = () => {
      mode = null;
      first = null;
      message = '';
      render();
      view.redraw();
    };
    box.append(cancel);
    const done = el('button', t(r.reviewed ? 'reopen' : 'finish'));
    done.id = 'finishChart';
    done.disabled = !r.reviewed && todo.some(k => k !== 'trace-review');
    done.onclick = () => {
      const was = r.reviewed;
      changed();
      r.reviewed = !was;
      render();
      callbacks.inventoryChanged?.();
      callbacks.detailsChanged?.();
    };
    box.append(done);
  }

  function select(input) {
    const changedPage = !view || view.kind !== input.kind || view.page.pdfPage !== input.page.pdfPage;
    view = input;
    if (changedPage) {
      mode = null;
      first = null;
      message = '';
      render();
    }
  }

  function transform(refs) {
    if (!ready(refs)) return null;
    const [a, b, c, d] = refs;
    if (Math.abs(b.pdfXY[0] - a.pdfXY[0]) < 5 || Math.abs(d.pdfXY[1] - c.pdfXY[1]) < 5 || a.value === b.value || c.value === d.value)
      return null;
    return {
      longitude: [a.pdfXY[0], a.value, b.pdfXY[0], b.value],
      latitude: [c.pdfXY[1], c.value, d.pdfXY[1], d.value]
    };
  }

  function mapped(panel, point) {
    const cal = transform(panel?.references);
    if (!cal) return null;
    return [cal.longitude, cal.latitude].map((row, n) => row[1] + (point[n] - row[0]) * (row[3] - row[1]) / (row[2] - row[0]));
  }

  function calibration(kind, page) {
    const chart = session?.ad.vac.charts[kind],
      r = session?.feedback?.pages?.find(r => r.chartKind === kind && r.page === page);
    const sourcePage = chart?.pages?.find(p => p.pdfPage === page);
    if (!r || r.sourceSha256 !== chart?.source.sha256 || r.detectorSignature !== sourcePage?.detectorSignature) return null;
    const cal = transform(r.plan?.references);
    return cal ? {
      ...cal,
      boundsPdf: r.plan.boundsPdf
    } : null;
  }

  function inside(b, p) {
    return b && b[0] <= p[0] && p[0] <= b[2] && b[1] <= p[1] && p[1] <= b[3];
  }

  function click(point) {
    if (!mode) return false;
    const r = record(),
      panel = mode.panel;
    if (!r) {
      mode = null;
      return true;
    }
    if (mode.type === 'bounds') {
      if (!first) {
        first = point;
        view.redraw();
        return true;
      }
      const b = [Math.min(first[0], point[0]), Math.min(first[1], point[1]), Math.max(first[0], point[0]), Math.max(first[1], point[
          1])],
        other = r[panel === 'plan' ? 'profile' : 'plan']?.boundsPdf;
      if (Math.min(b[2] - b[0], b[3] - b[1]) < 10 || other && Math.min(b[2], other[2]) > Math.max(b[0], other[0]) && Math.min(b[3],
          other[3]) > Math.max(b[1], other[1])) {
        message = t('invalid');
        first = null;
        render();
        return true;
      }
      r[panel] = {
        ...(r[panel] || {}),
        boundsPdf: b,
        references: null
      };
      if (panel === 'profile') r.profile.present = true;
    } else {
      if (!inside(r[panel]?.boundsPdf, point)) {
        message = t('invalid');
        render();
        return true;
      }
      r[panel].references ||= [null, null, null, null];
      const old = r[panel].references[mode.index] || {
        value: null
      };
      r[panel].references[mode.index] = {
        ...old,
        pdfXY: point
      };
    }
    mode = null;
    first = null;
    message = '';
    changed();
    render();
    view.redraw();
    return true;
  }

  function scope(path) {
    const r = record();
    if (!r) return 'unassigned';
    for (const k of ['plan', 'profile'])
      if (path.pdfXY.every(p => inside(r[k]?.boundsPdf, p))) return k;
    return 'unassigned';
  }

  function overlay(svg) {
    if (!view) return;
    const r = record();
    for (const panel of ['plan', 'profile']) {
      const b = r?.[panel]?.boundsPdf;
      if (!b) continue;
      const rect = document.createElementNS(svg.namespaceURI, 'rect');
      for (const [k, v] of Object.entries({
          x: b[0],
          y: b[1],
          width: b[2] - b[0],
          height: b[3] - b[1],
          fill: 'none',
          stroke: panel === 'plan' ? '#176ce1' : '#8b3cc4',
          'stroke-width': 1.5
        })) rect.setAttribute(k, v);
      rect.style.pointerEvents = 'none';
      svg.append(rect);
      for (const [index, ref] of(r[panel].references || []).entries()) {
        if (!ref?.pdfXY) continue;
        const [x, y] = ref.pdfXY, color = panel === 'plan' ? '#176ce1' : '#8b3cc4';
        const circle = document.createElementNS(svg.namespaceURI, 'circle');
        for (const [k, v] of Object.entries({
            cx: x,
            cy: y,
            r: 3,
            fill: color,
            stroke: 'white',
            'stroke-width': 1
          })) circle.setAttribute(k, v);
        circle.style.pointerEvents = 'none';
        svg.append(circle);
        const label = document.createElementNS(svg.namespaceURI, 'text');
        label.textContent = (index + 1) + ' · ' + (ref.value ?? '?');
        for (const [k, v] of Object.entries({
            x: x + 5,
            y: y - 5,
            fill: color,
            'font-size': 9
          })) label.setAttribute(k, v);
        label.style.pointerEvents = 'none';
        svg.append(label);
      }
    }
    if (first) {
      const dot = document.createElementNS(svg.namespaceURI, 'circle');
      dot.setAttribute('cx', first[0]);
      dot.setAttribute('cy', first[1]);
      dot.setAttribute('r', 4);
      dot.setAttribute('fill', '#176ce1');
      dot.style.pointerEvents = 'none';
      svg.append(dot);
    }
    document.getElementById('sourceHelp').textContent = message || t('raw');
  }

  function sidebar(s) {
    const node = el('section'),
      list = taskList(s);
    node.append(el('p', t('counts', {
      v: list.reduce((n, x) => n + x.vectors, 0),
      r: list.reduce((n, x) => n + x.routes, 0)
    })), el('p', t('noRoutes')));
    for (const task of matching(list)) {
      const b = el('button');
      b.className = 'chart-task';
      b.dataset.task = task.chartKind + ':' + task.page;
      b.append(el('strong', t(task.family) + ' · ' + t('page') + ' ' + task.page), el('span', task.title), el('small', task.needs
        .length ? task.needs.map(k => t(k)).join(' · ') : t('done')));
      b.onclick = () => callbacks.selectPage(b.dataset.task);
      node.append(b);
    }
    return node;
  }
  async function next() {
    const tasks = callbacks.entries().flatMap(e => matching(entryTasks(e)).filter(t => t.needs.length).map(t => ({
      ...t,
      icao: e.icao
    })));
    if (!tasks.length) return;
    const index = tasks.findIndex(t => t.icao === session?.ad.ad && t.chartKind === view?.kind && t.page === view?.page.pdfPage),
      task = tasks[(index + 1) % tasks.length];
    await callbacks.loadAD(task.icao);
    callbacks.selectPage(task.chartKind + ':' + task.page);
  }

  function saved() {
    callbacks.inventoryChanged?.();
    callbacks.detailsChanged?.();
    render();
  }
  const base = document.querySelector('meta[name=vac-root]')?.content || '';
  const url = path => (base === '__VAC_ROOT__' ? '' : base) + path;
  return {
    url,
    t,
    family,
    configure,
    visible,
    matching,
    entryTasks,
    summary,
    updateGlobal,
    mount,
    select,
    overlay,
    click,
    scope,
    mapped,
    calibration,
    sidebar,
    taskList,
    needs,
    parseCoordinate,
    ready,
    transform,
    saved,
    touch: changed,
    busy: () => !!mode,
    record
  };
})();
