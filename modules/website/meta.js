// Meta du module website (SOG-0728) : ce que le cadre lit SANS ouvrir le module — niveau, vue fixe, titre, fichiers, droits de lecture et
// d'écriture, lanceur, hôtes. Des littéraux et des fonctions PURES : aucun import, aucun accès à window, document, au stockage ni au
// réseau. module.js l'importe et la ré-exporte (frame/DECISIONS.md, SOG-0728).

export const meta = {
  id: 'website',
  apps: ['pilot'],
  level: 2,
  reads: ['airline/', 'pilot/'],
  // le rangement par compagnie (ctx.airline.root) : settings.json et fleet.json sous airline/ (default), airline/<code>/ ou pilot/<TRI>/airline/perso/ ; le garde du cadre
  // n'a que des préfixes (frame_data.js adapter) : « airline/ » est le plus étroit qui couvre airline/<code>/ (le module n'y écrit que ces deux fichiers) ;
  // pilot/ : le dossier de « Personnel » et mon journal (pilot/<TRI>/site_log.json)
  writes: [{
    prefix: 'airline/',
    merge: 'record'
  }, {
    prefix: 'pilot/',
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
