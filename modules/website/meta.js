// Meta du module website (SOG-0728) : ce que le cadre lit SANS ouvrir le module — niveau, vue fixe, titre, fichiers, droits de lecture et
// d'écriture, lanceur, hôtes. Des littéraux et des fonctions PURES : aucun import, aucun accès à window, document, au stockage ni au
// réseau. module.js l'importe et la ré-exporte (frame/DECISIONS.md, SOG-0728).

export const meta = {
  id: 'website',
  apps: ['pilot'],
  level: 2,
  reads: ['airline/', 'pilot/'],
  // le moindre privilège (Sécurisation, 24 déc. 2026) : les seuls fichiers que le module écrit, jamais un dossier. Le rangement par compagnie (ctx.airline.root) met
  // settings.json et fleet.json sous airline/ (default : chemins exacts, l'étoile exige un segment), airline/<code>/ (l'étoile du cadre : UN segment, Frame 2d6ee1fea7) ou
  // pilot/<TRI>/airline/perso/ ; et mon journal (pilot/<TRI>/site_log.json). Tout autre chemin est refusé par le garde (K2995)
  writes: [{
    prefix: 'airline/settings.json',
    merge: 'record'
  }, {
    prefix: 'airline/fleet.json',
    merge: 'record'
  }, {
    prefix: 'airline/*/settings.json',
    merge: 'record'
  }, {
    prefix: 'airline/*/fleet.json',
    merge: 'record'
  }, {
    prefix: 'pilot/*/site_log.json',
    merge: 'record'
  }, {
    prefix: 'pilot/*/airline/perso/settings.json',
    merge: 'record'
  }, {
    prefix: 'pilot/*/airline/perso/fleet.json',
    merge: 'record'
  }],
  // BUGS n° 8 : le site de la compagnie s'écrit par le verbe du lanceur (tools/company_site.py), appelé par « Enregistrer la compagnie »
  // GET /__setup/sites?code= (public poste) : l'état « à confirmer » ; le module n'en lit que la ligne `company` (le client du cadre prend les routes GET dans `routes` ; `read` est
  // pour les fichiers de data/)
  launcher: {
    routes: ['company-site', 'sites'],
    read: []
  },
  files: ['meta.js', 'model.js', '../../frame/lib/clipboard.js', '../../frame/lib/time.js',
    '../../frame/lib/esc.js', // SOG-0927 : l'échappement HTML du cadre (I26)
    '../../frame/lib/fault_text.js' // BUGS n° 8 : faultWords, warningWords
  ]
};
