// V3 frame/lib — les fichiers à garder dès l'installation pour tous les modules d'une application, sortis de frame/app.js sans changement de comportement (commit :recycle: du 10 décembre 2026 :
// app.js dépassait son plafond de lignes, tests/v3/cases/repo.py I65). Le cadre l'appelle au message « precache » du service worker : moduleFiles(APP, APPS, ROOT) → les adresses.

/** Fichiers de tous les modules de l'application, à garder dès l'installation : module.js (adresse, sans l'importer), meta.js et
 *  ce que meta.files déclare ; meta.lazy (lourd, gardé au premier usage) jamais ; meta illisible : le point d'entrée seul. */
export async function moduleFiles(APP, APPS, ROOT) {
  const urls = [];
  for (const m of APP.modules) {
    const entry = new URL(`modules/${m.id}/module.js`, ROOT).href,
      metaUrl = new URL(`modules/${m.id}/meta.js`, ROOT).href;
    urls.push(entry, metaUrl);
    try {
      const meta = (await import(metaUrl)).meta || {},
        lazy = new Set((meta.lazy || []).map(f => new URL(f, entry).href));
      for (const f of meta.files || []) {
        const u = new URL(f, entry).href;
        if (!lazy.has(u)) urls.push(u);
      }
    } catch {
      /* module en échec : il le dira à son ouverture */
    }
  }
  // SOG-0630 : le fichier de chaque veilleur déclaré dans la table des applis (il tourne dans TOUTES les applis, donc hors ligne aussi) ; ses imports lourds, dynamiques, se gardent à leur premier usage
  for (const app of Object.values(APPS))
    for (const m of app.modules || [])
      if (typeof m.watch === 'string') urls.push(new URL(`modules/${m.id}/${m.watch}`, ROOT).href);
  return [...new Set(urls)];
}
