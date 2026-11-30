'use strict';
window.ChartReview = (() => {
  const lang = new URLSearchParams(location.search).get('lang') || document.documentElement.lang || 'fr',
    li = Math.max(0, ['fr', 'en', 'de', 'es'].indexOf(lang));
  const words = {
    title: ['Écarts visuels · PDF', 'Visual differences · PDF', 'Sichtbare Abweichungen · PDF', 'Diferencias visuales · PDF'],
    filtered: ['Voir aussi les vecteurs hors filtre français', 'Also show paths outside the French filter',
      'Pfade außerhalb des französischen Filters zeigen', 'Ver también trazados fuera del filtro francés'
    ],
    choose: ['Choisir un vecteur sur le PDF', 'Select a path on the PDF', 'Pfad im PDF auswählen',
      'Seleccionar un trazado en el PDF'
    ],
    accepted: ['Tracé correct', 'Correct path', 'Korrekter Pfad', 'Trazado correcto'],
    aircraft_symbol: ['Pictogramme d’avion', 'Aircraft pictogram', 'Flugzeugsymbol', 'Pictograma de avión'],
    false_path: ['Faux tracé', 'False path', 'Falscher Pfad', 'Trazado falso'],
    missing_path: ['Portion manquante · cliquer ses sommets', 'Missing section · click its vertices',
      'Fehlender Abschnitt · Eckpunkte anklicken', 'Tramo ausente · marcar sus vértices'
    ],
    displaced_path: ['Tracé décalé · cliquer le tracé attendu', 'Displaced path · click the expected path',
      'Versetzter Pfad · Sollpfad anklicken', 'Trazado desplazado · marcar el esperado'
    ],
    note: ['Observation', 'Observation', 'Anmerkung', 'Observación'],
    add: ['Ajouter le constat', 'Add finding', 'Befund hinzufügen', 'Añadir observación'],
    clear: ['Effacer les sommets saisis', 'Clear drawn vertices', 'Eingegebene Eckpunkte löschen', 'Borrar vértices marcados'],
    undo: ['Retirer le dernier constat', 'Remove last finding', 'Letzten Befund entfernen', 'Eliminar última observación'],
    save: ['Enregistrer calages et constats', 'Save calibrations and findings', 'Kalibrierungen und Befunde speichern',
      'Guardar calibraciones y observaciones'
    ],
    export: ['Exporter les écarts JSON', 'Export differences JSON', 'Abweichungen als JSON exportieren', 'Exportar diferencias JSON'],
    help: [
      'Délimite le plan et le profil avant de qualifier les traits. Bleu : plan ; violet : profil vertical ; gris : zone non attribuée ; rouge : référence attendue. Pour un tracé manquant, choisis sa zone puis clique au moins deux sommets.',
      'Outline the plan and profile before classifying strokes. Blue: plan; purple: vertical profile; grey: unassigned; red: expected reference. For a missing path, choose its area and click at least two vertices.',
      'Vor der Einstufung Draufsicht und Profil abgrenzen. Blau: Draufsicht; violett: Höhenprofil; grau: nicht zugeordnet; rot: Sollpfad. Für fehlende Pfade Bereich wählen und mindestens zwei Punkte anklicken.',
      'Delimita planta y perfil antes de clasificar trazos. Azul: planta; violeta: perfil; gris: sin asignar; rojo: referencia esperada. Para un trazado ausente, elige su zona y marca al menos dos vértices.'
    ],
    invalid: ['Choisir un vecteur ou saisir au moins deux sommets selon le constat.',
      'Select a path or draw at least two vertices for this finding.', 'Pfad auswählen oder mindestens zwei Sollpunkte eingeben.',
      'Selecciona un trazado o marca al menos dos vértices.'
    ],
    pending: ['Constat ajouté · à enregistrer', 'Finding added · save pending', 'Befund hinzugefügt · noch nicht gespeichert',
      'Observación añadida · pendiente de guardar'
    ],
    saved: ['Écarts enregistrés ; unités : points PDF.', 'Differences saved; units: PDF points.',
      'Abweichungen gespeichert; Einheit: PDF-Punkte.', 'Diferencias guardadas; unidades: puntos PDF.'
    ],
    omitted: ['Vecteurs non exposés par les limites :', 'Paths omitted by limits:', 'Durch Grenzen ausgelassene Pfade:',
      'Vectores omitidos por los límites:'
    ],
    draft: ['Constats / sommets saisis :', 'Findings / drawn vertices:', 'Befunde / eingegebene Eckpunkte:',
      'Observaciones / vértices marcados:'
    ]
  };
  const t = key => words[key]?.[li] || key,
    el = (tag, text) => {
      const n = document.createElement(tag);
      if (text) n.textContent = text;
      return n;
    };
  let panel, view, selected = null,
    expected = [],
    active = null,
    controls = {};
  const feedback = () => active.feedback || (active.feedback = {
    icao: active.ad.ad,
    findings: []
  });

  function mount(session) {
    active = session;
    window.ChartWorkbench.mount(session);
    selected = null;
    expected = [];
    if (!panel) {
      panel = el('section');
      panel.id = 'chartReview';
      panel.className = 'chart-review';
      const saveBar = el('div');
      saveBar.className = 'review-buttons';
      for (const [key, fn] of [
          ['save', save],
          ['export', download]
        ]) {
        const b = el('button', t(key));
        b.dataset.action = key;
        b.onclick = fn;
        saveBar.append(b);
      }
      saveBar.id = 'reviewSave';
      document.getElementById('reviewControls').prepend(saveBar);
      panel.append(el('strong', t('title')));
      const area = el('label', window.ChartWorkbench.t('area'));
      controls.scope = el('select');
      controls.scope.id = 'reviewScope';
      for (const key of ['all', 'plan', 'profile', 'unassigned']) controls.scope.add(new Option(window.ChartWorkbench.t(key === 'all' ?
        'allAreas' : key), key));
      controls.scope.onchange = () => {
        selected = null;
        expected = [];
        redraw();
      };
      area.append(controls.scope);
      panel.append(area);
      const purpose = el('label', window.ChartWorkbench.t('purpose'));
      controls.purpose = el('select');
      controls.purpose.id = 'reviewPurpose';
      purpose.append(controls.purpose);
      panel.append(purpose);
      const label = el('label');
      controls.filtered = el('input');
      controls.filtered.type = 'checkbox';
      controls.filtered.checked = true;
      label.append(controls.filtered, document.createTextNode(t('filtered')));
      panel.append(label);
      controls.path = el('select');
      controls.path.setAttribute('aria-label', t('choose'));
      panel.append(controls.path);
      controls.kind = el('select');
      for (const key of ['accepted', 'aircraft_symbol', 'false_path', 'missing_path', 'displaced_path']) controls.kind.add(new Option(t(
        key), key));
      panel.append(controls.kind);
      controls.note = el('input');
      controls.note.maxLength = 1000;
      controls.note.placeholder = t('note');
      controls.note.setAttribute('aria-label', t('note'));
      panel.append(controls.note);
      const buttons = el('div');
      buttons.className = 'review-buttons';
      for (const [key, fn] of [
          ['add', add],
          ['clear', () => {
            expected = [];
            redraw();
          }],
          ['undo', () => {
            feedback().findings.pop();
            active.dirtyFeedback = true;
            window.ChartWorkbench.touch();
            info();
          }],

        ]) {
        const b = el('button', t(key));
        b.onclick = fn;
        buttons.append(b);
      }
      panel.append(buttons, el('p', t('help')));
      controls.status = el('p');
      controls.status.setAttribute('role', 'status');
      panel.append(controls.status);
      document.getElementById('reviewControls').append(panel);
      controls.filtered.onchange = () => redraw();
      controls.kind.onchange = () => {
        expected = [];
        redraw();
      };
      controls.path.onchange = () => {
        selected = controls.path.value || null;
        redraw();
      };
    }
    panel.hidden = !Object.values(session.ad.vac.charts).some(c => (c.pages || []).some(p => p.pixelReview));
    info();
  }

  function info(message) {
    if (controls.status) controls.status.textContent = message || `${t('draft')} ${feedback().findings.length} / ${expected.length}${view?.page.omitted?' · '+t('omitted')+' '+view.page.omitted:''}`;
  }

  function redraw() {
    view?.redraw();
    info();
  }

  function draw(input) {
    view = input;
    if (!active || !input.page.pixelReview) return;
    const {
      page,
      kind,
      svg
    } = input;
    window.ChartWorkbench.select(input);
    panel.hidden = false;
    const key = kind + ':' + page.pdfPage;
    if (controls.path.dataset.page !== key) {
      selected = null;
      expected = [];
      controls.scope.value = 'all';
      controls.path.dataset.page = key;
      controls.purpose.replaceChildren();
      const family = window.ChartWorkbench.family(kind, active.ad.vac.charts[kind]);
      const purposes = family === 'IAC' ? ['initial', 'final', 'missed', 'hold'] : family === 'SID' ? ['departure', 'hold'] : family ===
        'STAR' ? ['arrival', 'hold'] : ['circuit', 'entry', 'reporting'];
      for (const purpose of ['unassigned', ...purposes, 'profile']) controls.purpose.add(new Option(window.ChartWorkbench.t(purpose),
        purpose));
    }
    controls.path.replaceChildren(new Option(t('choose'), ''));
    const paths = page.pixelCandidates || [];
    for (const [index, path] of paths.entries()) {
      const scope = window.ChartWorkbench.scope(path);
      if (controls.scope.value !== 'all' && controls.scope.value !== scope) continue;
      if (!path.detected && !controls.filtered.checked) continue;
      controls.path.add(new Option(`${index+1} · ${window.ChartWorkbench.t(scope)}`, path.id));
      const line = document.createElementNS('http://www.w3.org/2000/svg', 'polyline');
      line.setAttribute('points', path.pdfXY.map(p => p.join(',')).join(' '));
      line.setAttribute('fill', 'none');
      line.setAttribute('stroke', path.id === selected ? '#d52d36' : scope === 'plan' ? '#176ce1' : scope === 'profile' ? '#8b3cc4' :
        '#687785');
      line.setAttribute('stroke-width', path.id === selected ? '2.8' : '1.3');
      line.style.pointerEvents = 'stroke';
      const title = document.createElementNS(svg.namespaceURI, 'title');
      title.textContent = path.id + ' · ' + path.selection;
      line.append(title);
      line.onclick = event => {
        if (window.ChartWorkbench.busy()) return;
        if (['missing_path', 'displaced_path'].includes(controls.kind.value)) return;
        event.stopPropagation();
        selected = path.id;
        redraw();
      };
      svg.append(line);
    }
    controls.path.value = selected || '';
    const reference = document.createElementNS(svg.namespaceURI, 'polyline');
    reference.setAttribute('points', expected.map(p => p.join(',')).join(' '));
    reference.setAttribute('fill', 'none');
    reference.setAttribute('stroke', '#d52d36');
    reference.setAttribute('stroke-width', '2');
    reference.style.pointerEvents = 'none';
    svg.append(reference);
    for (const p of expected) {
      const dot = document.createElementNS(svg.namespaceURI, 'circle');
      dot.setAttribute('cx', p[0]);
      dot.setAttribute('cy', p[1]);
      dot.setAttribute('r', '2.5');
      dot.setAttribute('fill', '#d52d36');
      dot.style.pointerEvents = 'none';
      svg.append(dot);
    }
    svg.onclick = event => {
      const point = svg.createSVGPoint();
      point.x = event.clientX;
      point.y = event.clientY;
      const xy = point.matrixTransform(svg.getScreenCTM().inverse());
      if (xy.x < 0 || xy.y < 0 || xy.x > page.widthPt || xy.y > page.heightPt) return;
      if (window.ChartWorkbench.click([xy.x, xy.y])) return;
      if (!['missing_path', 'displaced_path'].includes(controls.kind.value) || expected.length >= 200) return;
      expected.push([Math.round(xy.x * 1000) / 1000, Math.round(xy.y * 1000) / 1000]);
      redraw();
    };
    window.ChartWorkbench.overlay(svg);
    info();
  }

  function add() {
    if (!view) return;
    const kind = controls.kind.value;
    if ((kind !== 'missing_path' && !selected) || (['missing_path', 'displaced_path'].includes(kind) && expected.length < 2)) {
      info(t('invalid'));
      return;
    }
    const path = view.page.pixelCandidates.find(p => p.id === selected);
    const scope = kind === 'missing_path' ? controls.scope.value : window.ChartWorkbench.scope(path);
    if (!['plan', 'profile', 'unassigned'].includes(scope) || controls.purpose.value === 'profile' && scope !== 'profile' || scope ===
      'profile' && !['profile', 'unassigned'].includes(controls.purpose.value) || !['profile', 'unassigned'].includes(controls.purpose
        .value) && scope !== 'plan') {
      info(t('invalid'));
      return;
    }
    feedback().findings.push({
      chartKind: view.kind,
      page: view.page.pdfPage,
      sourceSha256: active.ad.vac.charts[view.kind].source.sha256,
      detectorSignature: view.page.detectorSignature,
      candidate: kind === 'missing_path' ? null : selected,
      kind,
      scope,
      purpose: controls.purpose.value,
      expectedPdfXY: expected.map(p => p.slice()),
      note: controls.note.value
    });
    active.dirtyFeedback = true;
    window.ChartWorkbench.touch();
    expected = [];
    controls.note.value = '';
    redraw();
    info(t('pending'));
  }
  async function save() {
    const session = active,
      sent = JSON.stringify(feedback());
    try {
      const response = await fetch(window.ChartWorkbench.url('/api/feedback/' + session.ad.ad), {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-SOG-Setup': '1',
          'X-VAC-Token': document.querySelector('meta[name="vac-token"]').content
        },
        body: JSON.stringify({
          feedback: JSON.parse(sent),
          expectedRevision: session.feedbackRevision ?? null
        })
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error);
      session.feedbackRevision = result.revision;
      if (JSON.stringify(session.feedback) === sent) {
        session.feedback = result.feedback;
        session.dirtyFeedback = false;
      }
      if (active === session) {
        window.ChartWorkbench.saved();
        info(t('saved'));
      }
    } catch (error) {
      if (active === session) info(error.message);
    }
  }

  function download() {
    const url = URL.createObjectURL(new Blob([JSON.stringify(feedback(), null, 2)], {
      type: 'application/json'
    }));
    const link = el('a');
    link.href = url;
    link.download = active.ad.ad + '-visual-findings.json';
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  return {
    mount,
    draw
  };
})();
