"""Format commun des fichiers de données JS du dépôt (flotte, indicatifs…), identique à celui
écrit par la page Paramétrage › Bases de données (shared/data_admin.js, fonction render) :

    (() => {
      'use strict';
      // commentaire
      const META = {"updatedAt":"…"};
      let data = { "clé": [ une ligne JSON par élément ], … };
      // modifications locales plus récentes (page Paramétrage) : prioritaires dans ce navigateur
      try { … localStorage[overrideKey] … } catch { … }
      export_js      (ex. window.DEFA_FLEET = data.rows;)
    })();
"""
import datetime as dt
import json
import re


def dumps(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'))


def stamp_args(argv):
    """(compagnie, hôte) des arguments `--company=` et `--host=` que le lanceur passe quand il lit le site d'une compagnie ((None, None) sans eux : un usage à la main, pas de garde)."""
    got = {a.split('=', 1)[0]: a.split('=', 1)[1] for a in argv if a.startswith(('--company=', '--host='))}
    return (got.get('--company', ''), got.get('--host', '')) if '--company' in got else (None, None)


def read_stamp(text):
    """(compagnie, hôte) que dit le META d'un fichier écrit par `render` ('', '' pour un ancien fichier qui n'en dit aucun) : la même lecture que `owner` de tools/company_site.py."""
    m = re.search(r'const META = (\{[^\n]*\});', text or '')
    try:
        meta = json.loads(m.group(1)) if m else {}
    except ValueError:
        meta = {}
    return (str(meta.get('company') or ''), str(meta.get('host') or '')) if isinstance(meta, dict) else ('', '')


def mine(text, company, host):
    """Vrai quand on peut bâtir sur le fichier (ses lignes fusionnées aux nouvelles) : aucune compagnie demandée (un usage à la main), ou le fichier dit qu'il a été lu pour cette compagnie à cet hôte. Le fichier d'une autre
    compagnie, ou un ancien qui n'en dit aucune, n'est pas dans ce cas : ses lignes ne sont pas attribuées à cette compagnie (le lanceur l'a mis de côté, `.kept`)."""
    return company is None or (bool(host) and read_stamp(text) == (company, host))


def stamp(company, host, old_text=''):
    """La marque à écrire dans le META : la compagnie et l'hôte de cette lecture ; sans compagnie demandée (un usage à la main), la marque que le fichier avait déjà (rien n'est ajouté à un fichier qui n'en disait pas)."""
    if company is None:
        company, host = read_stamp(old_text)
    return {'company': company, 'host': host} if company else {}


def render(comment_lines, data, override_key, export_js, updated_at=None, stamp=None):
    updated_at = updated_at or dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.000Z')
    parts = []
    for key, value in data.items():
        if isinstance(value, list):
            inner = ',\n'.join('    ' + dumps(item) for item in value)
            parts.append(f'  {dumps(key)}: [\n{inner}\n  ]' if value else f'  {dumps(key)}: []')
        else:
            parts.append(f'  {dumps(key)}: {dumps(value)}')
    body = '{\n' + ',\n'.join(parts) + '\n}'
    comments = '\n'.join(f'  // {line}' for line in comment_lines)
    return f"""(() => {{
  'use strict';
{comments}
  // Édition : menu ☰ › Paramétrage › Bases de données (ou à la main : JSON, une ligne par élément).
  const META = {dumps({'updatedAt': updated_at, **(stamp or {})})};
  let data = {body};
  const fileData = data; // contenu du fichier (page Paramétrage : retour au fichier)
  // Modifications locales plus récentes que ce fichier (page Paramétrage, pas encore
  // enregistrées dans le dépôt) : prioritaires dans ce navigateur.
  try {{ const o = JSON.parse(localStorage.getItem('{override_key}') || 'null'); if (o && o.updatedAt > META.updatedAt) data = o.data; }} catch {{ /* stockage indisponible */ }}
  {export_js}
}})();
"""
