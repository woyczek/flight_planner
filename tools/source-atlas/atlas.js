'use strict';
const words = {
  title: ['Sources et cartes lues', 'Read sources and charts', 'Gelesene Quellen und Karten', 'Fuentes y cartas leídas'],
  language: ['Langue', 'Language', 'Sprache', 'Idioma'],
  intro: ['Les originaux conservés et les données qui leur sont reliées. Une référence par pays, puis tous les documents consultables.', 'Retained originals and their linked data. One reference per State, then all available documents.', 'Aufbewahrte Originale und verknüpfte Daten. Eine Referenz je Staat, danach alle verfügbaren Dokumente.', 'Originales conservados y sus datos vinculados. Una referencia por Estado y todos los documentos disponibles.'],
  countries: ['Une référence par pays', 'One reference per State', 'Eine Referenz je Staat', 'Una referencia por Estado'],
  referenceNote: ['ENR 3.2 en priorité ; sinon la rubrique effectivement conservée. La présence d’un document ne garantit pas sa lecture complète.', 'ENR 3.2 first; otherwise the section actually retained. A stored document does not establish complete interpretation.', 'ENR 3.2 bevorzugt; sonst der tatsächlich gespeicherte Abschnitt. Speicherung bedeutet keine vollständige Auswertung.', 'ENR 3.2 prioritario; si no, la sección conservada. Un documento almacenado no implica lectura completa.'],
  documents: ['Tous les documents', 'All documents', 'Alle Dokumente', 'Todos los documentos'],
  country: ['Pays', 'State', 'Staat', 'Estado'], family: ['Rubrique', 'Section', 'Abschnitt', 'Sección'], all: ['Toutes', 'All', 'Alle', 'Todas'],
  search: ['Rechercher un terrain ou un document', 'Find an aerodrome or document', 'Flugplatz oder Dokument suchen', 'Buscar aeródromo o documento'],
  withData: ['Avec données reliées', 'With linked data', 'Mit verknüpften Daten', 'Con datos vinculados'],
  more: ['Afficher les suivants', 'Show more', 'Weitere anzeigen', 'Mostrar más'], choose: ['Choisis un document', 'Choose a document', 'Dokument wählen', 'Elige un documento'],
  visual: ['Carte ou page source', 'Chart or source page', 'Karte oder Quellseite', 'Carta o página fuente'],
  numbers: ['Données chiffrées et liens des cartes', 'Numeric data and chart links', 'Zahlenwerte und Kartenlinks', 'Datos numéricos y enlaces de cartas'],
  result: ['Résultat', 'Result', 'Ergebnis', 'Resultado'], open: ['Ouvrir l’original', 'Open original', 'Original öffnen', 'Abrir original'],
  publisher: ['Référence éditeur', 'Publisher reference', 'Herausgeberreferenz', 'Referencia del editor'],
  json: ['Ouvrir le JSON avec les liens', 'Open JSON with links', 'JSON mit Links öffnen', 'Abrir JSON con enlaces'],
  noData: ['Aucun résultat chiffré relié sans ambiguïté à cet original. Le document est conservé ; sa présence ne prouve pas une lecture réussie.', 'No numeric result is unambiguously linked to this original. Storage does not prove successful interpretation.', 'Kein Zahlenresultat ist eindeutig mit diesem Original verknüpft. Speicherung beweist keine erfolgreiche Auswertung.', 'Ningún resultado numérico está vinculado inequívocamente al original. Almacenarlo no demuestra lectura correcta.'],
  linked: ['résultat(s) relié(s)', 'linked result(s)', 'verknüpfte Ergebnisse', 'resultado(s) vinculado(s)'],
  stored: ['Conservé, sans résultat relié', 'Stored, no linked result', 'Gespeichert, ohne verknüpftes Ergebnis', 'Conservado, sin resultado vinculado'],
  evidence: ['Pages signalées lues', 'Pages reported read', 'Als gelesen gemeldete Seiten', 'Páginas declaradas leídas'],
  responseNote: ['Ce JSON contient chartLinks ; les faits numériques sont conservés. Les liens ne remplacent pas une validation des tracés.', 'This JSON contains chartLinks and preserves numeric facts. Links do not validate geometry.', 'Dieses JSON enthält chartLinks und unveränderte Zahlenwerte. Links validieren keine Geometrie.', 'Este JSON contiene chartLinks y conserva los datos numéricos. Los enlaces no validan los trazados.'],
  truncated: ['Aperçu limité : ouvre le JSON pour tout lire.', 'Preview limited: open the JSON for the full result.', 'Vorschau begrenzt: vollständiges JSON öffnen.', 'Vista previa limitada: abre el JSON completo.'],
  failure: ['Lecture impossible', 'Cannot read', 'Lesen nicht möglich', 'No se puede leer'],
  page: ['Page', 'Page', 'Seite', 'Página'],
  loading: ['Préparation de l’aperçu…', 'Preparing preview…', 'Vorschau wird erstellt…', 'Preparando vista previa…'],
  noPreview: ['Aperçu indisponible : ouvre le PDF original avec le lien ci-dessus.', 'Preview unavailable: open the original PDF above.', 'Vorschau nicht verfügbar: Original-PDF oben öffnen.', 'Vista previa no disponible: abre el PDF original.'],
  countryData: ['Voir les données et leurs cartes', 'View data and their charts', 'Daten und zugehörige Karten', 'Ver datos y sus cartas'],
  stateCount: ['pays', 'States', 'Staaten', 'Estados'], docCount: ['originaux', 'originals', 'Originale', 'originales'], dataCount: ['JSON reliés', 'linked JSON documents', 'verknüpfte JSON-Dokumente', 'documentos JSON vinculados']
};
let language = 0, catalogue, selected, maximum = 100, request = 0;
let previewRequest = 0;
const byId = new Map(), dataById = new Map();
const el = id => document.getElementById(id);
const t = key => words[key][language];
const node = (tag, text, cls) => { const out = document.createElement(tag); out.textContent = text; if (cls) out.className = cls; return out; };
const nameOf = row => row.countryNames[language] || row.countryNames[0];
function link(text, href) {
  const out = node('a', text); out.href = href; out.target = '_blank'; out.rel = 'noopener noreferrer'; return out;
}
function translate() {
  document.documentElement.lang = ['fr', 'en', 'de', 'es'][language]; document.title = t('title');
  document.querySelectorAll('[data-t]').forEach(item => { item.textContent = t(item.dataset.t); });
  if (!catalogue) return;
  el('summary').textContent = `${catalogue.countries.length} ${t('stateCount')} · ${catalogue.originals.length} ${t('docCount')} · ${catalogue.data.length} ${t('dataCount')}`;
  const prior = el('country').value; el('country').replaceChildren(new Option(t('all'), 'all'));
  catalogue.countries.forEach(row => el('country').add(new Option(row.names[language], row.id)));
  el('country').value = prior || 'all';
  el('countries').replaceChildren();
  [...catalogue.countries].sort((a, b) => a.names[language].localeCompare(b.names[language])).forEach(row => {
    const ref = byId.get(row.reference), card = node('article', '', 'country-card');
    card.append(node('strong', row.names[language]), node('small', `${row.documents} ${t('docCount')} · ${row.withData} ${t('withData').toLowerCase()}`));
    const reference = node('button', ref.section + ' · ' + t('open')); reference.type = 'button';
    const selectCountry = (document, withData) => { el('country').value = row.id; el('family').value = 'all'; el('search').value = ''; el('with-data').checked = withData; maximum = 100; render(); choose(document.id); el('viewer').scrollIntoView({block: 'start', behavior: 'smooth'}); };
    reference.addEventListener('click', () => selectCountry(ref, false)); card.append(reference);
    if (row.withData) {
      const data = node('button', t('countryData')); data.type = 'button';
      data.addEventListener('click', () => selectCountry(catalogue.originals.find(item => item.country === row.id && item.data.length), true)); card.append(data);
    }
    el('countries').append(card);
  });
  render(); if (selected) choose(selected);
}
function render() {
  if (!catalogue) return;
  const query = el('search').value.toLocaleLowerCase(), country = el('country').value, family = el('family').value;
  const rows = catalogue.originals.filter(row => (country === 'all' || row.country === country) && (family === 'all' || row.section.startsWith(family)) && (!el('with-data').checked || row.data.length) && `${row.name} ${row.airport || ''} ${row.section} ${nameOf(row)}`.toLocaleLowerCase().includes(query));
  el('list-count').textContent = `${Math.min(rows.length, maximum)} / ${rows.length} ${t('docCount')}`; el('list').replaceChildren();
  rows.slice(0, maximum).forEach(row => {
    const button = node('button', '', 'document' + (row.id === selected ? ' selected' : '')); button.type = 'button'; button.dataset.id = row.id;
    button.append(node('small', `${nameOf(row)} · ${row.section}`), node('strong', row.name), node('span', row.data.length ? `${row.data.length} ${t('linked')}` : t('stored'), row.data.length ? 'badge' : 'muted'));
    button.addEventListener('click', () => choose(row.id)); el('list').append(button);
  });
  el('more').hidden = rows.length <= maximum;
}
async function showData() {
  const ticket = ++request, doc = dataById.get(el('data-choice').value);
  el('json').textContent = ''; el('data-note').textContent = doc ? t('responseNote') : t('noData');
  const prior = el('links').querySelector('[data-json-link]'); if (prior) prior.remove();
  if (!doc) return;
  const jsonLink = link(t('json'), doc.url); jsonLink.dataset.jsonLink = 'true'; el('links').append(jsonLink);
  try {
    const response = await fetch(doc.url); if (!response.ok) throw new Error(t('failure'));
    const value = await response.json(); if (ticket !== request) return;
    // Keep the numeric facts first; the complete JSON also carries chartLinks.
    const {chartLinks, ...facts} = value;
    const displayed = {...facts, chartLinks};
    const text = JSON.stringify(displayed, null, 2); el('json').textContent = text.slice(0, 180000);
    if (text.length > 180000) el('data-note').textContent += ' ' + t('truncated');
  } catch (error) { if (ticket === request) el('json').textContent = t('failure'); }
}
function choose(id) {
  const row = byId.get(id); if (!row) return; selected = id;
  el('selected-title').textContent = row.name;
  el('selected-meta').textContent = `${nameOf(row)} · ${row.section} · ${Math.round(row.bytes / 1024)} KiB${row.pagesRead.length ? ' · ' + t('evidence') + ' : ' + row.pagesRead.join(', ') : ''}${row.sha256 ? ' · SHA256 ' + row.sha256 : ''}`;
  const pdf = row.format === 'pdf' || row.name.toLowerCase().endsWith('.pdf');
  el('original').hidden = pdf; el('preview-scroll').hidden = !pdf; el('page-controls').hidden = !pdf; el('preview-status').hidden = !pdf;
  el('original').src = pdf ? 'about:blank' : row.url; el('original').title = row.name;
  if (pdf) { el('page-number').value = '1'; el('page-number').max = '2000'; showPreview(); }
  el('links').replaceChildren(link(t('open'), row.url)); if (row.publisherUrl) el('links').append(link(t('publisher'), row.publisherUrl));
  el('data-choice').replaceChildren();
  row.data.forEach(key => { const doc = dataById.get(key); el('data-choice').add(new Option(doc.name, key)); });
  el('data-choice').disabled = !row.data.length; showData(); render();
}
async function showPreview() {
  const row = byId.get(selected), number = Number(el('page-number').value), ticket = ++previewRequest;
  if (!row || !Number.isInteger(number) || number < 1 || number > 2000) return;
  el('preview-status').textContent = t('loading'); el('preview').removeAttribute('src');
  try {
    const response = await fetch('/preview/' + row.id + '/' + number); if (!response.ok) throw new Error('preview');
    const value = await response.json(); if (ticket !== previewRequest || selected !== row.id) return;
    el('preview').src = 'data:image/png;base64,' + value.png; el('preview').alt = row.name + ' · ' + t('page') + ' ' + number;
    el('page-number').max = String(value.pages); el('page-total').textContent = '/ ' + value.pages;
    el('preview-status').textContent = ''; el('previous-page').disabled = number === 1; el('next-page').disabled = number === value.pages;
  } catch (error) { if (ticket === previewRequest) el('preview-status').textContent = t('noPreview'); }
}
el('page-number').addEventListener('change', showPreview);
el('previous-page').addEventListener('click', () => { el('page-number').stepDown(); showPreview(); });
el('next-page').addEventListener('click', () => { el('page-number').stepUp(); showPreview(); });
['country', 'family', 'search', 'with-data'].forEach(id => el(id).addEventListener('input', () => { maximum = 100; render(); }));
el('more').addEventListener('click', () => { maximum += 100; render(); });
el('data-choice').addEventListener('change', showData);
el('language').addEventListener('change', () => { language = Number(el('language').value); translate(); });
fetch('/catalogue.json').then(response => { if (!response.ok) throw new Error('catalogue'); return response.json(); }).then(value => {
  catalogue = value; value.originals.forEach(row => byId.set(row.id, row)); value.data.forEach(row => dataById.set(row.id, row)); translate();
  const requested = new URLSearchParams(location.search).get('document');
  const initial = requested && byId.has(requested) ? byId.get(requested) : value.originals.find(row => row.section === 'ENR 3.2' && row.data.length);
  if (initial) choose(initial.id);
}).catch(() => { el('summary').textContent = t('failure'); });
