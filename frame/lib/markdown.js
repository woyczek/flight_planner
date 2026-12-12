// V3 frame/lib (propriétaire : help) — rendu Markdown de l'aide, recopié de la V2 le 23/10/2026 ; depuis le 12/12 (SOG-0927) la page d'aide V2 (apps/aide/aide.html) lit CE fichier : il n'y a plus de seconde copie ;
// écart du 25/10 : un titre peut porter son ancre explicite (<a id="x"></a> dans son texte). L'écran d'aide du cadre
// (frame/help/help.js) le charge avec le cadre, gardé hors ligne par frame/sw.js.
(() => {
  'use strict';
  // Markdown → HTML pour la page Aide (apps/aide/aide.html) : ce qu'emploient les documents de docs/ — titres (ancres
  // stables), paragraphes, listes imbriquées (puces, numéros), tableaux (GitHub), blocs de code (dont mermaid, montré
  // tel quel), citations, filets, gras, italique, code, liens, images ; HTML limité (br, kbd, sup, sub, details,
  // summary, a id) ; commentaires HTML gardés à part (<!-- page: … --> : chapitre d'une page de la suite).
  // API : window.DocMarkdown.render(texte, { link(href) → href, image(src) → src }) → { html, headings, pages }
  //   headings : [{ level, id, text }] ; pages : { 'apps/…html': id du titre qui précède le commentaire }.
  if (window.DocMarkdown) return;
  const esc = s => String(s).replace(/[&<>"]/g, c => ({
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;',
    '"': '&quot;'
  } [c]));
  /** Ancre d'un titre, comme GitHub et GitLab : minuscules, lettres accentuées gardées, ponctuation retirée, espaces →
   *  tirets (« Fiche équipage » → fiche-équipage, « Reporting d'une famille » → reporting-dune-famille). */
  const slug = text => String(text).toLowerCase().replace(/<[^>]+>/g, '').replace(/[^\p{L}\p{N}\s_-]/gu, '').trim().replace(/\s/g, '-');
  /** Une adresse d'image qui sort du dépôt : avec un schéma (https:, http:, data:, javascript:…) ou « // » (sans schéma, sur n'importe quel hôte) ;
   *  le navigateur ignore les caractères de commande et les blancs de tête, et lit « \ » comme « / ». Seules les adresses RELATIVES du dépôt font une <img>. */
  const external = src => {
    const u = String(src).replace(/[\u0000-\u0020\u007f]/g, '');
    return /^[a-z][a-z0-9+.-]*:/i.test(u) || /^[\\/]{2}/.test(u);
  };
  /** Une adresse de LIEN permise : https:, une ancre « # » ou une adresse RELATIVE du dépôt (même lecture que `external`) ; javascript:, data:, http:, mailto:, « // »… ne sont jamais un <a> : le texte seul
   *  (relevé à la relecture des `esc`, 12/12 : un lien `javascript:` est un script au clic, dans la page du pilote). Vaut aussi pour ce que `opt.link` rend. */
  const linkOk = href => {
    const u = String(href).replace(/[\u0000-\u0020\u007f]/g, '');
    return u.startsWith('#') || /^https:/i.test(u) || !external(u);
  };
  const ALLOWED = /^<\/?(br|kbd|sup|sub|details|summary)\s*\/?>$|^<a id="[\w-]+"><\/a>$/i;

  /** Éléments en ligne : code, images, liens, gras, italique, HTML autorisé. */
  function inline(text, opt) {
    const keep = [];
    const hold = h => `\u0000${keep.push(h) - 1}\u0000`;
    let s = String(text)
      .replace(/`([^`]+)`/g, (_, c) => hold(`<code>${esc(c)}</code>`))
      .replace(/<a id="[\w-]+"><\/a>|<\/?[a-z]+\s*\/?>/gi, m => ALLOWED.test(m) ? hold(m) : m)
      .replace(/!\[([^\]]*)\]\(([^)\s]+)(?:\s+"[^"]*")?\)/g, (_, alt, src) => hold(external(src) ?
        // un texte ne fait JAMAIS charger une image d'ailleurs : l'adresse absolue est montrée en TEXTE (le texte de remplacement, puis l'adresse, non cliquable)
        `<span class="f-md-noimg" data-noimg>${alt ? `${esc(alt)} ` : ''}<code>${esc(src)}</code></span>` :
        `<img src="${esc(opt.image ? opt.image(src) : src)}" alt="${esc(alt)}" loading="lazy">`))
      .replace(/\[([^\]]+)\]\(([^)\s]+)(?:\s+"[^"]*")?\)/g, (_, label, href) => {
        const h = opt.link ? opt.link(href) : href;
        if (!linkOk(h)) return hold(`<span class="f-md-nolink" data-nolink>${inline(label, opt)} <code>${esc(h)}</code></span>`); // pas un lien : le texte, puis l'adresse telle quelle
        const ext = /^https:/i.test(h);
        return hold(`<a href="${esc(h)}"${ext ? ' target="_blank" rel="noopener"' : ''}>${inline(label, opt)}</a>`);
      })
      .replace(/<(https:\/\/[^>\s]+)>/gi, (_, u) => hold(`<a href="${esc(u)}" target="_blank" rel="noopener">${esc(u)}</a>`));
    s = esc(s)
      .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
      .replace(/(^|[^\w*])\*([^*\s][^*]*)\*(?!\w)/g, '$1<em>$2</em>')
      .replace(/(^|[^\w])_([^_\s][^_]*)_(?!\w)/g, '$1<em>$2</em>');
    return s.replace(/\u0000(\d+)\u0000/g, (_, i) => keep[+i]);
  }

  /** Cellules d'une ligne de tableau (barres échappées « \| » gardées). */
  const cells = line => line.trim().replace(/^\||\|$/g, '').split(/(?<!\\)\|/).map(c => c.trim().replace(/\\\|/g, '|'));

  function render(md, opt = {}) {
    const lines = String(md).replace(/\r\n?/g, '\n').split('\n');
    const out = [],
      headings = [],
      pages = {},
      used = new Map();
    let i = 0,
      lastId = '';
    const para = [];
    const flush = () => {
      if (para.length) out.push(`<p>${inline(para.join(' '), opt)}</p>`);
      para.length = 0;
    };
    /** Liste à partir de la ligne i (indentation de base ind) ; rend le HTML et avance i. */
    const list = ind => {
      const ordered = /^\s*\d+[.)]\s/.test(lines[i]);
      const items = [];
      while (i < lines.length) {
        const m = /^(\s*)([-*+]|\d+[.)])\s+(.*)$/.exec(lines[i]);
        if (!m || m[1].length < ind) break;
        if (m[1].length > ind) { // sous-liste du dernier élément
          if (items.length) items[items.length - 1] += list(m[1].length);
          else i++;
          continue;
        }
        let text = m[3];
        i++;
        // suite de l'élément : lignes indentées sans puce
        while (i < lines.length && lines[i].trim() && !/^\s*([-*+]|\d+[.)])\s/.test(lines[i]) && /^\s+/.test(lines[i])) text += ' ' +
          lines[i++].trim();
        items.push(inline(text, opt));
        if (i < lines.length && !lines[i].trim() && /^\s*([-*+]|\d+[.)])\s/.test(lines[i + 1] || '') && (/^(\s*)/.exec(lines[i + 1])[1]
            .length >= ind)) i++; // ligne vide entre éléments
      }
      const tag = ordered ? 'ol' : 'ul';
      return `<${tag}>${items.map(x => `<li>${x}</li>`).join('')}</${tag}>`;
    };
    while (i < lines.length) {
      const line = lines[i];
      // commentaire HTML (une ou plusieurs lignes) : page de la suite rattachée au dernier titre
      if (/^\s*<!--/.test(line)) {
        flush();
        let c = line;
        while (!/-->/.test(c) && i + 1 < lines.length) c += '\n' + lines[++i];
        for (const m of c.matchAll(/page:\s*([\w./-]+\.html)/g)) pages[m[1]] = lastId;
        i++;
        continue;
      }
      // bloc de code
      const fence = /^\s*(```|~~~)\s*([\w-]*)/.exec(line);
      if (fence) {
        flush();
        const body = [];
        i++;
        while (i < lines.length && !lines[i].trim().startsWith(fence[1])) body.push(lines[i++]);
        i++;
        out.push(`<pre class="doc-code${fence[2] ? ` lang-${esc(fence[2])}` : ''}"><code>${esc(body.join('\n'))}</code></pre>`);
        continue;
      }
      // titre
      const h = /^(#{1,6})\s+(.*?)\s*#*\s*$/.exec(line);
      if (h) {
        flush();
        const level = h[1].length;
        // ancre explicite d'un titre : <a id="x"></a> dans son texte (retirée du texte), son id remplace celui du titre
        const own = /<a id="([\w-]+)"><\/a>/.exec(h[2]),
          text = h[2].replace(/\s*<a id="[\w-]+"><\/a>/g, '');
        let id = own ? own[1] : slug(text) || 'section';
        const n = used.get(id) || 0;
        used.set(id, n + 1);
        if (n) id += `-${n}`;
        lastId = id;
        headings.push({
          level,
          id,
          text: text.replace(/`/g, '')
        });
        out.push(`<h${level} id="${esc(id)}">${inline(text, opt)}<a class="doc-anchor" href="#${esc(id)}" aria-hidden="true">#</a></h${level}>`);
        i++;
        continue;
      }
      // filet
      if (/^\s*([-*_])(\s*\1){2,}\s*$/.test(line)) {
        flush();
        out.push('<hr>');
        i++;
        continue;
      }
      // tableau : ligne d'en-tête puis ligne de séparation
      if (line.includes('|') && /^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$/.test(lines[i + 1] || '')) {
        flush();
        const head = cells(line),
          align = cells(lines[i + 1]).map(c => c.startsWith(':') && c.endsWith(':') ? 'center' : c.endsWith(':') ? 'right' : '');
        i += 2;
        const rows = [];
        while (i < lines.length && lines[i].includes('|') && lines[i].trim()) rows.push(cells(lines[i++]));
        const td = (tag, c, k) => `<${tag}${align[k] ? ` style="text-align:${align[k]}"` : ''}>${inline(c, opt)}</${tag}>`;
        out.push(`<div class="doc-table"><table><thead><tr>${head.map((c, k) => td('th', c, k)).join('')}</tr></thead><tbody>${rows.map(r => `<tr>${r.map((c, k) => td('td', c, k)).join('')}</tr>`).join('')}</tbody></table></div>`);
        continue;
      }
      // citation
      if (/^\s*>/.test(line)) {
        flush();
        const body = [];
        while (i < lines.length && /^\s*>/.test(lines[i])) body.push(lines[i++].replace(/^\s*>\s?/, ''));
        out.push(`<blockquote>${render(body.join('\n'), opt).html}</blockquote>`);
        continue;
      }
      // liste
      if (/^(\s*)([-*+]|\d+[.)])\s+/.test(line)) {
        flush();
        out.push(list(/^(\s*)/.exec(line)[1].length));
        continue;
      }
      if (!line.trim()) {
        flush();
        i++;
        continue;
      }
      para.push(line.trim().replace(/\s{2,}$/, '<br>'));
      i++;
    }
    flush();
    return {
      html: out.join('\n'),
      headings,
      pages
    };
  }
  window.DocMarkdown = {
    render,
    slug
  };
})();
