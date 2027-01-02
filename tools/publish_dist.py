"""Archive de livraison d'une version publiée : dist/xplane-web-suite-<version>.zip, son empreinte SHA-256 et sa mention
dans le CHANGELOG.

L'archive contient ce qu'un pilote exécute, et rien d'autre : les fichiers suivis par git au tag de la version (v<version>)
que nomme la liste blanche ALLOW / TOOLS, sous le dossier xplane-web-suite-<version>/ ; check_package() relit le résultat et
n'écrit rien sur un refus. La liste des fichiers et le poids sont écrits à côté (<zip>.files.txt). Les vraies images : les fichiers gérés par Git LFS
(images, polices…) sont pris dans le magasin LFS local (.git/lfs/objects), et non laissés en pointeurs de quelques
octets. Objet LFS absent localement : « git lfs fetch origin v<version> » est lancé une fois, puis l'archive est
refaite ; s'il manque encore, rien n'est écrit.

Les archives ne sont pas versionnées (dist/ est ignoré par git). L'empreinte est écrite à côté
(xplane-web-suite-<version>.zip.sha256, format de sha256sum) et, sauf --sans-changelog, inscrite dans docs/CHANGELOG.md :
rubrique « ### Livraison » en fin de la section « ## [<version>] » (remplacée si l'archive est refaite) ; à commiter.

Paquets de modules (sauf --sans-modules) : pour chaque module de MODULES présent au tag, dist/<nom>-module-<version>.zip
(dossier <nom>-module-<version>/) — ses scripts, sa page d'exemple (scripts chargés à côté d'elle, sans empreinte),
ses prompts de spécification et d'intégration, un README et la licence du code (MPL 2.0) et celle des documents
(CC BY-SA 4.0) ; empreinte à côté, ligne de plus sous « ### Livraison » du CHANGELOG et sous « ### Delivery » de
docs/VERSION.md. Module absent au tag (version plus ancienne) : sauté, avec un message.

Usage (à la racine du dépôt, après la publication de la version : tag v<version> poussé, MANUEL_EXPLOITATION §6) :
    python tools/publish_dist.py                       # version publiée (config/repository_tree › release.version)
    python tools/publish_dist.py 4.8.0                 # une version donnée (tag v4.8.0)
    python tools/publish_dist.py 4.8.0 --dist E:/DEFA/dist   # autre dossier de sortie (défaut : dist/ du dépôt)
    python tools/publish_dist.py 4.8.0 --sans-changelog      # archive et empreinte seulement
    python tools/publish_dist.py 4.8.0 --force               # refaire une archive existante
    python tools/publish_dist.py 4.8.0 --sans-modules        # sans les paquets de modules
    python tools/publish_dist.py --modules-seulement --ref HEAD --sans-changelog --dist <dossier>   # essai d'un paquet
    python tools/publish_dist.py 6.0.0-alpha.6 --ref HEAD --sans-modules --dist <dossier hors dépôt>   # essai de l'archive
Lanceurs : tools/publish_dist.sh (bash) et tools/publish_dist.cmd (Windows), mêmes arguments.
"""
import argparse, ast, fnmatch, hashlib, io, json, os, posixpath, re, shutil, subprocess, sys, time, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # tools/version_stamps.py
import trial_modules  # noqa: E402

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
PREFIX = 'xplane-web-suite'
LFS_HEAD = b'version https://git-lfs.github.com/spec/v1'
# ---- le contenu de l'archive : une liste BLANCHE fermée (14 déc. 2026, les règles de l'ergonome avant les bêta-testeurs). Rien n'entre qui n'y est pas ;
# check_package() relit le zip fini et n'écrit rien s'il trouve un chemin hors liste, un chemin interdit, un secret ou le chemin d'un poste, ou un fichier
# qu'un autre appelle et qui manque. Dans un motif, « * » ne passe pas « / » : un sous-dossier neuf (test/, maquette/…) n'entre donc jamais tout seul.
ALLOW = (
    'index.html manifest.webmanifest sw.js repository_tree lancer.cmd lancer.sh lancer.command installer_bibliotheques.cmd installer_bibliotheques.sh installer_bibliotheques.command '
    'LICENSE.md README.md LICENSES/*.txt config/repository_tree assets/*.svg '
    'docs/INSTALL.md docs/VERSION.md docs/tutorial/installation.*.md docs/tutorial/installation.*.html docs/tutorial/img/*.png docs/tutorial/img/*.svg version.json '
    'docs/MANUEL_UTILISATEUR.md docs/MANUEL_PLANIFICATEUR.md docs/MANUEL_ADMINISTRATEUR.md docs/*/MANUEL_UTILISATEUR.md docs/*/MANUEL_PLANIFICATEUR.md '
    'docs/*/MANUEL_ADMINISTRATEUR.md docs/images/*.png docs/tutorial/first_report.*.md docs/tutorial/fuel_profile.*.md docs/tutorial/update.*.md docs/tutorial/update.*.html '
    'tools/report-vfr/interpretations/*.json '  # les lectures à la main que la compilation VFR applique (relues par Sécurisation)
    'docs/technique/PROMPT_GENERATEUR_MISSIONS.md '  # lu par la page de maintenance (le prompt des missions est-il à jour ?)
    'AircraftDB/aircraft_icons.js AircraftDB/aircraft_types.txt AircraftDB/datafile.py AircraftDB/update_aircraft_db.py AircraftDB/update_fleet.py '
    'FuelDashboard/index.html '
    'apps/*/*.html apps/*/*.js apps/*/*.css apps/cr/*/*.html apps/outils/pelicandromes/*.html apps/cpco/jspdf.LICENSE apps/cpco/jspdf.SOURCE.txt '
    'frame/*.js frame/*.css frame/*.html frame/*.webmanifest frame/lib/*.js frame/store/*.js frame/settings/*.js frame/settings/help/*.md frame/satview/*.js frame/satview/*.css '
    'frame/help/*.js frame/help/*.json frame/help/*.fr.md frame/help/*.en.md frame/help/*.de.md frame/help/*.es.md '
    'frame/help/tutorial/*.fr.md frame/help/tutorial/*.en.md frame/help/tutorial/*.de.md frame/help/tutorial/*.es.md frame/help/tutorial/img/*.png frame/help/manual/img/*.png '  # les images du manuel (Frame f2f35508c8) : shots.json et capture.py restent hors du paquet
    'frame/design/*.css '  # les images d'un design ne sont PAS nommées ici : design_images() livre celles que sa feuille cite
    'frame/aerodb/*.js frame/aerodb/*.css frame/aerodb/*.json frame/aerodb/sources/*.json frame/aerodb/build/headless.html frame/aerodb/build/headless.js '
    'modules/*/*.js modules/*/*.yaml modules/*/families/*.js modules/*/lib/*.js modules/*/lib/*.css modules/*/help/*.md '
    'shared/*.js shared/*.css shared/carto/*.js shared/carto/*.css shared/carto/villes_geonames.csv '
    'shared/deco/*/*.webp shared/deco/*/*/*.webp shared/deco/*/*/*/*.webp '  # les planches sources (PNG) n'y sont pas : aucune page ne les lit
    'shared/fonts/*.woff2 shared/fonts/*.txt shared/icons/*.js shared/icons/*/*.webp shared/icons/skeuo/*/*.webp '
    'shared/mission_core/*.js shared/mission_core/*.css shared/mission_core/families/*.js shared/mission_core/vendor/* '
    'shared/textures/*.webp shared/textures/CREDITS.md shared/vendor/pdfjs/* '
    'simulators/xplane/flywithlua/FuelPhaseMonitor.lua simulators/xplane/flywithlua/FuelPhaseMonitor.provenance.json '  # le script que le verbe stats/monitor pose chez le pilote (empreinte épinglée dans tools/regen/stats.py)
    'tools/data_template/*.md tools/data_template/*/*.json tools/data_template/*/*.js tools/data_template/*/*.yaml tools/data_template/*/.gitkeep '
).split()
# tools/ : la liste NOMINATIVE de ce que lancent le lanceur, ses verbes (tools/regen/, chargés par dossier) et les installateurs.
# Un module ajouté s'ajoute ici : sans lui, check_package() refuse le paquet (import, verbe ou script appelé absent).
TOOLS = (
    'aero_chart_local.py aero_chart_native.py aero_charts.py aero_charts_plan.py aero_cycles.py aero_eaip_html.py aero_eaip_html_child.py aero_fetch.py aero_index.py aero_traces.py aim_be_enr.py aip_capture.py aip_directions.py '
    'chart_flight.py chart_points.py chart_reference_facts.py iac_graticule.py pdf_adc_child.py pdf_iac_child.py plan_fit.py satview_page.py vac_plan_facts.py vac_vertical_control.py '
    'aip_fact_budget.py aip_fact_encoding.py aip_ground_names.py aip_html_limits.py aip_html_mea.py aip_html_navaid_join.py aip_html_series.py '
    'aip_pdf_directions.py airnav_capture.py airnav_eaip.py avians_eaip.py avians_site.py base_gains.py base_upload.py basulm_child.py bhansa_ad.py bhansa_facts.py '
    'atomic_gestures.py build_world_weather.py chart_cache.py chart_catalogue.py chart_commit.py chart_keep.py chart_lock.py chart_original.py charts_delivery.py charts_queue.py charts_tracks.py charts_verdict.py check_binaries.py code_stamp.py company_site.py console_log.py csp_policy.py '

    'data_carry.py data_guard.py data_inventory.py data_root.py data_sync.py defa_reference.py device_access.py device_forget.py dfs_proc.py ead_probe.py eaip_annexe15.py eaip_fr_package.py edition_gate.py '
    'enav_enr.py faa_nasr.py find_python.sh fpl_text.py grib2_lite.py ground_geo.py ground_pdf.py helistations.py host_gate.py install_libs.py instance_mark.py iso9660.py '
    'job_cause.py jobs_view.py launch.py launcher_sites.py launch_lnm.py lfv_eaip.py lock_watch.py low_priority.py navcan_dah.py naviair_enr.py net_guard.py net_hosts.py net_relay.py network_reads.py nosim_dirs.py optional_libs.py outbound.py pair_texts.py '
    'pdf_charboxes_child.py pdf_child.py pdf_geo_child.py pdf_guard.py pdf_ocr_words_child.py pdf_pool.py pdf_preview_child.py pdf_rows_child.py pdf_vac_child.py '
    'pdf_vfr_glyphs_child.py pdf_vfr_vectors_child.py pdf_words_child.py personal_use.py pkg_build.py pkg_fetch.py pkg_lock.py pkg_plan.py pkg_wheel.py publish_guard.py proc_appendix_positions.py proc_arc.py proc_cifp.py proc_ead.py '
    'proc_fr_iac.py proc_geometry.py proc_html_cells.py proc_iac_levels.py proc_iac_positions.py proc_ie_iac.py proc_ie_public.py proc_ils_rnav_segments.py '
    'proc_ils_segments_annex.py proc_inline_tab.py proc_it_es.py proc_layouts.py proc_local_corpus.py proc_manual.py proc_named_rnp.py '
    'proc_named_rnp_annex.py proc_national.py proc_native_grid.py proc_ocr.py proc_pdf.py proc_pdf_titles.py proc_point_table.py proc_reader_contract.py proc_readers.py '
    'proc_records.py proc_replay.py proc_rnp_metric_rows.py proc_rnp_star_rows.py proc_waypoint_html.py proc_rowspan_html.py proc_description_html.py proc_stream_html.py proc_se.py proc_serial_coding.py proc_serial_positions.py '
    'proc_serial_read.py proc_inline_native_grid.py proc_tabular_coding_grid.py proc_sia.py proc_uk_iac.py proc_uk_sid.py python_floor.py fra_archive.py rad_archive.py rad_archive_book.py rad_archive_child.py read_join.py refusals.py regen_answer.py regen_auto.py regen_fast.py regen_pair.py regen_policy.py regen_jobs.py registry_fr.py registry_models.py report_bridge.py '
    'requirements-optional.txt safe_json.py scope_rows.py scope_table.py newer_asked.py sia_enr17.py sia_enr51.py sim_position.py skyguide_enr.py state_home.py state_roots.py suite_update.py '
    'suite_stop.py suite_stop_jobs.py suite_stop_wait.py sync_unsent.py tree_memo.py uk_package.py ukmil_aip.py ukmil_child.py ukmil_isolated.py upload_cleanup.py vac_index.py vatspy.py version_stamps.py vfr_circuit_vectors.py vfr_circuits.py vfr_glyph_holds.py '
    'vfr_import.py weather_keep.py xplane_choose.py xplane_deduce.py xplane_net.py xplane_view.py zip_guard.py zone_publish.py '
).split()
TOOLS_IN = {
    'aip': (
        '__init__.py notice_text.py presentation_attrs.py indexed_inline.py direct_route_rows.py banded_route_rows.py indsub_sections.py collection.py common.py compact_designator_cells.py ead_run.py ead_take.py history_annex.py html_tables.py native_columns.py package.py '
        'package_fetch.py package_run.py numbered_annex.py paired_cover.py pdf_tables.py publication_identity.py published_columns.py point_amendments.py point_context.py reader_table.py reading_json.py schema.py scoped_annex.py sets.py site_cache.py '
        'site_collection.py site_fetch.py sites.py sources.py spaced_point_cells.py '
    ),
    'aip/readers': (
        '__init__.py annex_package.py compact_designators.py compact_point_notes.py compact_rnav.py detached_package.py fra_points.py '
        'guarded_rnav_sections.py indexed_point_sections.py indsub_package.py interleaved_rnav.py marked_rnav.py marked_sections.py model.py '
        'model_package.py restricted_grid.py rnav_point_sections.py rowtype_package.py spaced_designators.py spaced_rnav.py split_rnav.py '
        'symbol_rnav.py table_sections.py '
    ),
    'regen': (
        'aircraft.py airline.py base.py base_charts.py base_collect.py base_cycle.py base_ead.py base_package.py base_publish.py base_sources.py '
        'base_state.py basulm.py chartcache.py coverage.py dfsproc.py engine.py ground.py helistations.py lnm.py pdf.py pelican.py proc.py rad.py recette.py '
        'registry.py registry_import.py roadmap.py route.py scoop.py scope.py signalement.py slices.py stats.py vatspy.py vfr.py weather.py xplane.py '
    ),
    'report-vfr': (
        'chart-review-ui.js chart-workbench.js pdf-overlay.css vac-app.css vac-app.js vac_arrow_path_turns.py vac_return_loops.py vac_stroke_hand_evidence.py '
        'enr_vfr_chart.py chart_feedback.py chart_work.py requirements-vac.txt requirements-vfr.txt vac-workbench.html vac_aircraft_glyphs.py vac_auto.py vac_caption_mask_turns.py vac_circuit_text.py '
        'vac_circuit_indications.py vac_drawing_conventions.py vac_endpoint_turns.py vac_family_directions.py vac_font_labels.py vac_forward_categories.py vac_glider_glyphs.py vac_heading_overprints.py vac_map_observations.py '
        'vac_parser.py vac_pictogram_paths.py vac_published_turns.py vac_reviewed.py vac_route_legends.py vac_runway_axes.py '
        'vac_runway_table.py vac_server.py vac_source_contract.py vac_source_frames.py vac_trace_geometry.py vac_trace_roles.py vfr_core.py '
        'vac_drawn_tracks.py vac_trace_capture.py vac_track_geometry.py vac_track_metadata.py vac_track_words.py vac_cartographic_symbols.py vac_embedded_panels.py vac_named_references.py vac_reference_pair.py vac_graticule_labels.py vac_auxiliary_entries.py '
    ),
    'route_engine': (
        '__init__.py airway_permissions.py base_stamp.py below_airways.py clock.py collector.py dct_limits.py designation.py directions.py engine.py findings.py flight_profile.py fra.py '
        'fra_floor.py fra_recovery.py free_route.py geo.py graph_build.py import_books.py layered.py leg_alerts.py level_rule.py nat_layer.py nat_refresh.py '
        'nav_data.py official.py plan.py planning.py procedures.py rad_diagnostics.py rad_flight.py rad_geometry.py rad_via.py rust_core.py rust_core_child.py recovery.py '
        'results_cache.py rules_reading.py sections.py space_compose.py space_dct.py spaces.py view.py xlsx.py xplane_fill.py '
    ),
}
# Jamais dedans, quoi que dise la liste : dossiers (à toute profondeur), dossiers de tête, extensions (cartes, bases de simulateur, clés, archives)
NEVER_DIR = ('tests', 'test', 'demo', 'rad', '.claude', 'organisation', 'lab', 'secrets', '_archives', 'maquette', 'captures')
NEVER_TOP = ('data/', 'examples/', 'mobile/', 'dist/')
NEVER_EXT = ('.pdf', '.tif', '.tiff', '.jp2', '.mbtiles', '.dat', '.arinc', '.fms', '.sqlite', '.db', '.zip', '.pem', '.key', '.pfx', '.env')
SECRET = re.compile(rb'gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|glpat-[A-Za-z0-9_-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----')
# le chemin d'un poste (un dossier d'utilisateur, le nuage d'un auteur) : un fichier qui en porte un est la configuration d'une machine
OWN_PATH = re.compile(rb'[A-Za-z]:(?:\\\\|\\|/)+Users(?:\\\\|\\|/)+(?!<|%|\.\.|x\b|X\b)[A-Za-z0-9_.-]{2,}|SynologyDrive')
# une valeur de code qui nomme un lecteur (« X = r'E:\…' ») : le défaut du poste de l'auteur, faux chez un autre
HARD_DRIVE = re.compile(rb'(?m)^[ \t]*[A-Za-z_][A-Za-z0-9_]*[ \t]*=[ \t]*r?[\x22\x27][A-Za-z]:[\\\\/]')


# les lanceurs de l'archive : ce qu'un pilote lit ou lance en premier. Un script de tools/ qu'ils nomment (en commande ou en commentaire, comme remède) doit être dans l'archive :
# « un remède affiché existe, ou il n'est pas affiché » (l'ergonome, 25/12). Seule exception : publish_dist.py, cité par lancer.command pour dire d'où vient le bit exécutable.
LAUNCHERS = 'lancer.cmd lancer.sh lancer.command installer_bibliotheques.cmd installer_bibliotheques.sh installer_bibliotheques.command'.split()
NAMED_TOOL = re.compile(r'tools[\\/][A-Za-z0-9_./\\-]*[A-Za-z0-9_]\.(?:cmd|sh|py)')
NAMED_OK = {'tools/publish_dist.py'}


def matches(path, pattern):
    a, b = path.split('/'), pattern.split('/')
    return len(a) == len(b) and all(fnmatch.fnmatchcase(x, y) for x, y in zip(a, b))


def named_tools():
    return {f'tools/{n}' for n in TOOLS} | {f'tools/{d}/{n}' for d, names in TOOLS_IN.items() for n in names.split()}


def is_lfs_pointer(data):
    """Vrai pour un pointeur Git LFS (quelques octets) laissé à la place du fichier : build() le remplace par l'objet du magasin local, check_package() le refuse s'il en reste un."""
    return data.startswith(LFS_HEAD) and len(data) < 1024


def listed(path, named, extra=()):
    """extra : les chemins que livre une règle et non un motif (design_images) ; ils passent par le même contrôle que le reste."""
    return path not in ABSENT_FILES and (path in named or path in extra or any(matches(path, x) for x in ALLOW))


INSTALLED_MARK = 'installed.txt'      # the marker an installer lays beside the launcher (tools/state_roots.py): the zip never carries it, the zip form is the one without it


def forbidden(path):
    parts = path.split('/')
    return (path == INSTALLED_MARK or path.startswith(NEVER_TOP) or any(x in NEVER_DIR for x in parts[:-1]) or path.lower().endswith(NEVER_EXT) or trial_modules.is_trial(path)  # les modules d'essai : tools/trial_modules.py
            or parts[-1] in ('config.json', '.env') and not path.startswith('tools/data_template/'))


# ---- les images d'un design : celles que sa feuille de style cite, sous frame/design/<design>/ (23 déc. 2026, l'ergonome : une règle, pas une seconde liste de noms)
DESIGN_DIR, DESIGN_IMAGE_EXT, DESIGN_IMAGE_MAX = 'frame/design/', ('.webp', '.png'), 2 * 1024 * 1024  # jamais .svg ni .html (ils peuvent porter un script) ; 2 Mio l'image (un panneau fait ~60 Kio)
CSS_COMMENT = re.compile(r'/\*.*?\*/', re.S)
CSS_IMPORT = re.compile(r'@import\b[^;{}]*;?', re.I)  # une feuille importée ne partirait pas : ses règles se perdraient en silence
CSS_FONT_FACE = re.compile(r'@font-face\s*\{[^}]*\}', re.I)  # les polices (shared/fonts) sont déjà dans ALLOW : hors du périmètre de la règle
CSS_URL = re.compile(r"""url\(\s*(?:"([^"]*)"|'([^']*)'|([^)\s"']*))\s*\)""", re.I)
CSS_STRING = re.compile(r"""\"((?:[^"\\\n]|\\.)*)\"|'((?:[^'\\\n]|\\.)*)'""")  # une chaîne de la feuille : hors url(), une image qui s'y cache ne partirait pas
IMAGE_ENDING = re.compile(r'\.(?:webp|png|jpe?g|gif|svg|avif)(?:[?#][^\s]*)?$', re.I)
DESIGN_MAGIC = {'.png': lambda d: d.startswith(b'\x89PNG\r\n\x1a\n'), '.webp': lambda d: d[:4] == b'RIFF' and d[8:12] == b'WEBP'}  # une extension n'est pas un contenu
DESIGN_ADDRESS = re.compile(r'[A-Za-z0-9_./-]+')  # ni schéma, ni « : », ni « \\ », ni « % », ni espace : une adresse relative simple


def declared_size(data):
    """La taille de l'image : celle que déclare un pointeur Git LFS (objet absent du magasin local), sinon les octets."""
    m = is_lfs_pointer(data) and re.search(rb'(?m)^size (\d+)$', data)
    return int(m.group(1)) if m else len(data)


def design_images(entries, read):
    """Ce que livre un design : les images que sa feuille frame/design/<nom>.css cite (hors commentaires et @font-face), et frame/design/<nom>/CREDITS.md s'il existe.
    entries : { chemin : mode git } des fichiers de l'arbre à livrer ('120000' : un lien) ; read(chemin) : ses octets. Rend (chemins livrés, refus). Un refus (adresse non
    relative simple, hors du dossier du design, extension autre que .webp / .png, image absente, lien, dossier, trop grosse) arrête la construction : rien n'est livré en silence.
    Une feuille sans dossier du même nom, ou sans url(), ne livre rien ; un dossier sans feuille non plus ; « url(#x) » ne cite aucun fichier. Une chaîne qui se termine par une extension
    d'image hors de tout url() (image-set("a.webp"), content, cursor, et aussi un sélecteur [href$=".png"]) est refusée : l'image ne partirait pas. Tout @import est refusé. Les premiers octets doivent être ceux d'un
    PNG ou d'un WebP ; un pointeur Git LFS garde son traitement (check_package le refuse s'il reste)."""
    out, refused = set(), []
    for sheet in sorted(p for p in entries if re.fullmatch(re.escape(DESIGN_DIR) + r'[^/]+\.css', p)):
        folder = f'{DESIGN_DIR}{sheet[len(DESIGN_DIR):-4]}/'
        text = CSS_FONT_FACE.sub('', CSS_COMMENT.sub('', read(sheet).decode('utf-8', 'replace')))
        for m in CSS_IMPORT.finditer(text):
            refused.append(f'{sheet} : @import non livré : la feuille importée ne partirait pas : {m.group(0).strip()[:80]}')
        text = CSS_IMPORT.sub(lambda u: ' ' * len(u.group(0)), text)  # l'adresse d'un @import ne se compte pas une seconde fois
        for m in CSS_STRING.finditer(CSS_URL.sub(lambda u: ' ' * len(u.group(0)), text)):
            if IMAGE_ENDING.search(m.group(1) if m.group(1) is not None else m.group(2)):
                refused.append(f'{sheet} : image citée hors url() : {m.group(0)[:80]}')
        for m in CSS_URL.finditer(text):
            ref = next(g for g in m.groups() if g is not None).strip()
            if ref.startswith('#'):
                continue
            ref = re.split(r'[?#]', ref, 1)[0]
            path = posixpath.normpath(posixpath.join(DESIGN_DIR, ref)) if ref else ''
            if not DESIGN_ADDRESS.fullmatch(ref) or ref.startswith('/') or '//' in ref:
                why = 'adresse non permise'
            elif '..' in ref.split('/') or not path.startswith(folder):
                why = 'image citée hors du dossier du design'
            elif not path.lower().endswith(DESIGN_IMAGE_EXT):
                why = 'extension non livrée (.webp et .png seulement)'
            elif path not in entries:
                why = 'dossier, pas une image' if any(e.startswith(path + '/') for e in entries) else 'image absente du dépôt'
            elif entries[path] not in ('100644', '100755'):
                why = 'lien, pas un fichier ordinaire'
            elif declared_size(data := read(path)) > DESIGN_IMAGE_MAX:
                why = f'image trop grosse (plus de {DESIGN_IMAGE_MAX} octets)'
            elif not is_lfs_pointer(data) and not DESIGN_MAGIC[posixpath.splitext(path.lower())[1]](data):
                why = "contenu qui n'est pas une image"
            else:
                out.add(path)
                continue
            refused.append(f'{sheet} : image citée refusée, {why} : {ref or "(vide)"}')
        credits = folder + 'CREDITS.md'  # les attributions voyagent avec les images (comme shared/textures/CREDITS.md)
        if credits in entries:
            if entries[credits] in ('100644', '100755'):
                out.add(credits)
            else:
                refused.append(f'{credits} : lien, pas un fichier ordinaire')
    return out, sorted(set(refused))


BUNDLE, BUNDLE_HEAD = 'apps/aide/docs_bundle.js', 'window.DOC_BUNDLE = '
# écrans du projet, absents de l'archive (l'ergonome, 14 déc.) : la feuille de route et la recette sont des outils de pilotage. La page le dit (meta sog-absent, lue par le
# cadre : ni bouton, ni lien, ni adresse) et le service worker ne les demande pas.
ABSENT = {'roadmap': ('help/roadmap.js', 'help/roadmap.json'), 'recette': ('help/recette.js', 'help/recette.json')}
ABSENT_FILES = {f'frame/{f}' for names in ABSENT.values() for f in names}
# le jeu d'essai n'est pas livré (l'ergonome, 14 déc.) : la page de premier lancement V2 ne le propose pas
ABSENT_META = f'<meta name="sog-absent" content="{" ".join([*ABSENT, "jeu_essai"])}">'.encode('ascii')
SAYS_ABSENT = ('frame/index.html', 'apps/settings/premier_lancement.html')


def trimmed(path, data):
    """Les octets d'un fichier tels que l'archive les porte : les écrans absents dits à la page et ôtés de la liste du service worker. Un repère introuvable arrête tout."""
    if path in SAYS_ABSENT:
        edits = [(b'<meta charset="utf-8">', b'<meta charset="utf-8">' + ABSENT_META)]
    elif path == 'frame/sw.js':
        edits = [(f"'{f}', ".encode('ascii'), b'') for names in ABSENT.values() for f in names]
    else:
        return data
    for before, after in edits:
        if data.count(before) != 1:
            raise SystemExit(f'{path} : repère {before.decode()} introuvable ou répété, l’archive ne sait pas en retirer les écrans absents')
        data = data.replace(before, after)
    return data


def docs_bundle(docs):
    """Le paquet de l'Aide (ouverture en fichier local) refait des SEULS documents livrés : celui du dépôt embarque toute docs/ (audits de sécurité,
    spécifications, CHANGELOG). docs : { chemin du paquet : octets }."""
    texts = {p[5:]: d.decode('utf-8').replace('\r\n', '\n') for p, d in docs.items() if p.startswith('docs/') and p.endswith('.md')}
    return ('// GÉNÉRÉ par tools/publish_dist.py des documents de cette archive.\n' + BUNDLE_HEAD
            + json.dumps(dict(sorted(texts.items())), ensure_ascii=False, separators=(',', ':')) + ';\n').encode('utf-8')


def check_package(files, tracked):
    """files : { chemin : octets } du paquet ; tracked : les chemins suivis au ref. Rend la liste des refus (vide : le paquet s'écrit)."""
    named = named_tools()
    images, refused = design_images({p: '100644' for p in files}, files.__getitem__)  # la règle relue sur l'archive finie : ce qu'elle livre passe, le reste est hors liste
    out = list(refused) + [f'hors liste : {p}' for p in files if not listed(p, named, images)]
    out += [f'interdit : {p}' for p in files if forbidden(p)]
    out += [f'pointeur LFS dans le paquet (l’image réelle manque) : {p}' for p in files if is_lfs_pointer(files[p])]
    out += [f'écran que l’archive ne porte pas : {p}' for p in files if p in ABSENT_FILES]
    out += [f'{p} : ce que l’archive ne porte pas n’est pas dit à la page' for p in SAYS_ABSENT if p in files and ABSENT_META not in files[p]]
    out += [f'frame/sw.js : {f} encore demandé' for f in sorted(ABSENT_FILES) if f"'{f[6:]}'".encode('ascii') in files.get('frame/sw.js', b'')]
    out += [f'nommé dans la liste, absent du ref : {p}' for p in sorted(named - tracked)]
    if BUNDLE in files:
        text = files[BUNDLE].decode('utf-8')
        inside = json.loads(text[text.index(BUNDLE_HEAD) + len(BUNDLE_HEAD):].rstrip().rstrip(';'))
        out += [f'document embarqué dans l’Aide, hors du paquet : docs/{k}' for k in inside if f'docs/{k}' not in files]
    for p, data in files.items():
        if p.endswith('.py') and HARD_DRIVE.search(data):
            out.append(f'chemin absolu d’un poste en dur : {p} ({HARD_DRIVE.search(data).group(0)[:60].decode("utf-8", "replace").strip()})')
        if SECRET.search(data):
            out.append(f'secret probable : {p}')
        if OWN_PATH.search(data):
            out.append(f'chemin d’un poste : {p} ({OWN_PATH.search(data).group(0)[:60].decode("utf-8", "replace")})')
    for launcher in LAUNCHERS:
        for m in sorted({m.replace('\\', '/') for m in NAMED_TOOL.findall(files.get(launcher, b'').decode('utf-8', 'replace'))}):
            if m not in files and m not in NAMED_OK:
                out.append(f'{launcher} nomme {m}, que l’archive ne porte pas')
    # les verbes du lanceur sont chargés par dossier : tous, ou le paquet en perd un sans le dire
    out += [f'verbe du lanceur absent : {p}' for p in sorted(tracked) if re.fullmatch(r'tools/regen/[^/_][^/]*\.py', p) and p not in files]
    # les imports d'un module du paquet vers un module de tools/ du ref : présents
    modules = {}
    for p in tracked:
        if p.startswith('tools/') and p.endswith('.py'):
            modules[p[6:-3].replace('/', '.').removesuffix('.__init__')] = p
    for p, data in files.items():
        if not p.endswith('.py') or not p.startswith('tools/'):
            continue
        here = p[6:].split('/')[:-1]
        for node in ast.walk(ast.parse(data)):
            wanted = []
            if isinstance(node, ast.Import):
                wanted = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                base = '.'.join(here[:len(here) - node.level + 1] + ([node.module] if node.module else [])) if node.level else node.module or ''
                wanted = [base] + [f'{base}.{a.name}'.strip('.') for a in node.names]
            elif isinstance(node, ast.Call) and node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                # un import dit par son NOM (importlib.import_module('regen.slices'), __import__('xplane_view')) : le nom écrit en toutes lettres se suit
                # comme un import ; un nom calculé, non (aucun contrôle ne le lit)
                fn = node.func
                if (isinstance(fn, ast.Attribute) and fn.attr == 'import_module') or (isinstance(fn, ast.Name) and fn.id in ('__import__', 'import_module')):
                    wanted = [node.args[0].value]
            for w in wanted:
                for name in (w, '.'.join(here + [w])):
                    target = modules.get(name)
                    if target and target not in files:
                        out.append(f'import absent : {p} → {target}')
    # les fichiers qu'une page, une feuille de modules ou le service worker nomment (sans empreinte)
    for p, data in files.items():
        refs = []
        if p.endswith('.html'):
            refs = re.findall(rb'<(?:script|link)\b[^>]*?(?:src|href)="([^"#?:]+\.(?:js|css))(?:\?[^"]*)?"', data)
        elif re.fullmatch(r'modules/[^/]+/meta\.js', p):
            refs = re.findall(rb"'((?:\.\./\.\./)?[\w./-]+\.(?:js|css|yaml))(?:\?v=[^']*)?'", data)
        for r in refs:
            target = posixpath.normpath(posixpath.join(posixpath.dirname(p), r.decode('utf-8', 'replace')))
            if target in tracked and target not in files:
                out.append(f'fichier appelé absent : {p} → {target}')
    return sorted(set(out))


def listing(out_zip, files):
    """La liste des fichiers du zip et son poids, à côté de l'archive (<nom>.files.txt)."""
    by = {}
    for p, data in files.items():
        k = p.split('/')[0] if '/' in p else '(racine)'
        n, size = by.get(k, (0, 0))
        by[k] = (n + 1, size + len(data))
    total = sum(len(d) for d in files.values())
    lines = [f'{os.path.basename(out_zip)} : {len(files)} fichiers, {total / 1e6:.1f} Mo décompressés, {os.path.getsize(out_zip) / 1e6:.1f} Mo en zip', '']
    lines += [f'  {k:<14} {n:>5} fichiers  {size / 1e6:>6.1f} Mo' for k, (n, size) in sorted(by.items())]
    lines += [''] + [f'{len(files[p]):>10}  {p}' for p in sorted(files)]
    io.open(out_zip + '.files.txt', 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
# modules livrés à part : chemin dans le paquet → chemin dans le dépôt ; example : page d'exemple dont les scripts du
# dépôt (../shared/x.js?v=0) sont chargés à côté d'elle (x.js)
MODULES = {
    'dispos': {
        'files': {
            'dispos_timeline.js': 'shared/dispos_timeline.js',
            'dispos_formats.js': 'shared/dispos_formats.js',
            'example.html': '_archives/2026-11-11_labs/dispos_timeline.html',
            'DISPOS_TIMELINE_SPEC.md': 'docs/technique/DISPOS_TIMELINE_SPEC.md',
            'DISPOS_TIMELINE_INTEGRATION.md': 'docs/technique/DISPOS_TIMELINE_INTEGRATION.md',
            'LICENSE': 'LICENSES/MPL-2.0.txt',
            'LICENSE-docs-CC-BY-SA-4.0.txt': 'LICENSES/CC-BY-SA-4.0.txt',
        },
        'example': 'example.html',
        'readme': '''# Availability timeline module (dispos) — {version}

A self-contained component (no dependency, no build step, plain `<script>` files) to enter a person's availability
for one ISO week on a continuous time axis, in UTC: background bands for the nature of the unavailability,
availability rectangles on top, one state per minute.

- `dispos_timeline.js` — the component (`window.DisposTimeline.mount(host, options)`); English texts by default, any
  other language through the `labels` or `t` option.
- `dispos_formats.js` — readers and writers (`window.DisposFormats`): the native format (schema 3) and the X-Plane Web
  Suite weekly declaration (schema 2); register your own. Load it after the component.
- `example.html` — a working page (French labels, data in this browser's localStorage); open it from this folder.
- `DISPOS_TIMELINE_INTEGRATION.md` — how to put the component into another single-page HTML application: the prompt
  to give an LLM, or the guide to follow by hand. Start here.
- `DISPOS_TIMELINE_SPEC.md` — the complete description of the component (data, rules, gestures, API), enough to
  regenerate it without the code.

From X-Plane Web Suite (SOG Virtual), edited by ASR, <https://framagit.org/asr/flight_planner>. Code: Mozilla Public
License 2.0 (`LICENSE`). Documents: CC BY-SA 4.0 (`LICENSE-docs-CC-BY-SA-4.0.txt`), © Gaétan Ryckeboer (RBR) and
contributors.
''',
    },
}


def git(*args, binary=False):
    r = subprocess.run(['git', *args], cwd=ROOT, capture_output=True)
    if r.returncode:
        raise SystemExit(f"git {' '.join(args)} : {r.stderr.decode('utf-8', 'replace').strip()}")
    return r.stdout if binary else r.stdout.decode('utf-8')


def released_version():
    """Version publiée d'après config/repository_tree (bloc release)."""
    tree = io.open(os.path.join(ROOT, 'config', 'repository_tree'), encoding='utf-8').read()
    block = re.search(r'release\s*:\s*\{([^}]*)\}', tree)
    m = block and re.search(r'version\s*:\s*"([^"]+)"', block.group(1))
    if not m:
        raise SystemExit('version publiée introuvable (config/repository_tree › release.version)')
    return m.group(1)


def lfs_store():
    common = git('rev-parse', '--git-common-dir').strip()
    return os.path.join(common if os.path.isabs(common) else os.path.join(ROOT, common), 'lfs', 'objects')


def lfs_object(pointer, store):
    """Contenu réel d'un pointeur LFS (None si l'objet n'est pas dans le magasin local)."""
    m = re.search(rb'oid sha256:([0-9a-f]{64})', pointer)
    if not m:
        return None
    oid = m.group(1).decode()
    p = os.path.join(store, oid[:2], oid[2:4], oid)
    if not os.path.isfile(p):
        return None
    data = open(p, 'rb').read()
    return data if hashlib.sha256(data).hexdigest() == oid else None


def entries(tag):
    """(chemin, mode, sha du blob) de tous les fichiers suivis au tag (sous-modules exclus)."""
    out = []
    for line in git('ls-tree', '-r', '-z', '--full-tree', tag).split('\0'):
        if not line:
            continue
        meta, path = line.split('\t', 1)
        mode, kind, sha = meta.split()
        if kind == 'blob':
            out.append((path, mode, sha))
    return out


def selection(every, images=()):
    """Le plan de l'archive : parmi les (chemin, mode, sha) d'un ref, ceux que la liste blanche emporte, et `images` : les images que livre la règle des designs (design_images)."""
    named = named_tools()
    return [(p, m, h) for p, m, h in every if listed(p, named, images) and not forbidden(p)]


# la clé `route_core` de version.json (Sécurisation, 25 déc. 2026, A1-A3) : { nom de système : sha256 du module compilé }, calculée par le job de version à partir des octets construits
# DANS LE MÊME RUN, jamais recopiée d'un manifeste. Liste fermée ; macOS n'y entre pas tant que son module n'est pas construit, chargé et rejoué sur un vrai Mac (« Python jusque-là »).
ROUTE_SYSTEMS = ('windows-x86_64', 'linux-x86_64')
ROUTE_HEX = re.compile(r'[0-9a-f]{64}')


def route_core_table(items):
    """La table de la clé `route_core` : `items` est une liste de « système=sha256 » (l'option --route-core) ; vide : None (version.json reste celui d'avant, à l'octet). Un nom hors de
    ROUTE_SYSTEMS, un nom répété, une empreinte qui n'est pas 64 hexadécimaux minuscules, une forme sans « = » : SystemExit, rien n'est écrit."""
    table = {}
    for item in items or ():
        name, sep, digest = str(item).partition('=')
        if not sep or name not in ROUTE_SYSTEMS or name in table or not ROUTE_HEX.fullmatch(digest):
            raise SystemExit(f'--route-core : « système=sha256 » attendu, système parmi {", ".join(ROUTE_SYSTEMS)}, une fois chacun, 64 hexadécimaux minuscules')
        table[name] = digest
    return dict(sorted(table.items())) or None


def version_json(version, sha, when, route_core=None):
    """Les octets de version.json de l'archive : version et date ; la clé `route_core` seulement quand la table n'est pas vide."""
    doc = {'version': f'{version}-g{sha}', 'date': '%04d-%02d-%02d' % tuple(when[:3])}
    if route_core:
        doc['route_core'] = dict(route_core)
    return json.dumps(doc).encode('ascii') + b'\n'


def build(version, tag, out_zip, route_core=None):
    """Écrit l'archive (liste blanche, puis check_package) et sa liste ; retourne (nombre de fichiers, objets LFS manquants). Rien n'est écrit s'il en
    manque, ni si le contrôle refuse (SystemExit)."""
    store = lfs_store()
    every = entries(tag)
    tracked = {path for path, _, _ in every}
    shas = {path: sha for path, _, sha in every}

    def read(path):  # l'objet réel d'un pointeur LFS s'il est dans le magasin local, sinon le pointeur (sa taille déclarée suffit à la règle)
        data = git('cat-file', 'blob', shas[path], binary=True)
        return (is_lfs_pointer(data) and lfs_object(data, store)) or data
    images, refused = design_images({path: mode for path, mode, _ in every}, read)
    if refused:
        raise SystemExit(f'archive non écrite : {len(refused)} refus\n  ' + '\n  '.join(refused[:60]))
    files = selection(every, images)
    when = time.localtime(int(git('log', '-1', '--format=%ct', tag).strip()))[:6]  # date du commit tagué
    missing, buf = [], io.BytesIO()
    # les fichiers du tag sont d'abord extraits dans un dossier temporaire : les empreintes de livraison (?v=…) se
    # calculent d'un fichier à l'autre (une page dépend de ses scripts, un script de ses images), comme le lanceur les
    # pose en servant (tools/version_stamps.py) — le dépôt, lui, reste à « ?v=0 »
    import tempfile
    import version_stamps as vs
    tmp = tempfile.mkdtemp(prefix='sog-dist-')
    kept = []
    for path, mode, sha in files:
        data = git('cat-file', 'blob', sha, binary=True)
        if is_lfs_pointer(data):
            real = lfs_object(data, store)
            if real is None:
                missing.append(path)
                continue
            data = real
        full = os.path.join(tmp, *path.split('/'))
        os.makedirs(os.path.dirname(full), exist_ok=True)
        open(full, 'wb').write(data)
        kept.append((path, mode, full))
    vs.ROOT, vs.SHARED = tmp, os.path.join(tmp, 'shared')
    vs._memo.clear()
    packed = {}
    shipped = {path: trimmed(path, open(full, 'rb').read()) for path, _, full in kept if path.startswith('docs/')}
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for path, mode, full in kept:
            data = packed[path] = docs_bundle(shipped) if path == BUNDLE else trimmed(path, vs.serve(full)[0] if vs.stamped(full) else open(full, 'rb').read())
            info = zipfile.ZipInfo(f'{PREFIX}-{version}/{path}', date_time=when)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (0o100755 if mode == '100755' else 0o100644) << 16
            z.writestr(info, data)
        # sans git sur le poste, la suite ne saurait pas dire sa version : l'archive la porte, et la page la lit à la racine (comme le site sans lanceur)
        sha = git('rev-parse', '--short=10', tag + '^{commit}').strip()
        packed['version.json'] = version_json(version, sha, when, route_core)
        info = zipfile.ZipInfo(f'{PREFIX}-{version}/version.json', date_time=when)
        info.compress_type = zipfile.ZIP_DEFLATED
        info.external_attr = 0o100644 << 16
        z.writestr(info, packed['version.json'])
    shutil.rmtree(tmp, ignore_errors=True)
    if not missing:
        refused = check_package(packed, tracked)
        if refused:
            raise SystemExit(f'archive non écrite : {len(refused)} refus\n  ' + '\n  '.join(refused[:60]))
        os.makedirs(os.path.dirname(out_zip), exist_ok=True)
        open(out_zip, 'wb').write(buf.getvalue())
        listing(out_zip, packed)
    return len(files), missing


def build_module(name, version, ref, out_dir):
    """Paquet d'un module (fichiers lus au ref, horodatage de son commit) : chemin du zip, ou None si le module n'existe
    pas au ref."""
    mod = MODULES[name]
    present = set(git('ls-tree', '-r', '--name-only', '--full-tree', ref).splitlines())
    absent = [p for p in mod['files'].values() if p not in present]
    if absent:
        print(f'module {name} : absent de {ref} ({absent[0]}…), paquet sauté.')
        return None
    when = time.localtime(int(git('log', '-1', '--format=%ct', ref).strip()))[:6]
    base = f'{name}-module-{version}'
    out_zip = os.path.join(out_dir, f'{base}.zip')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:

        def put(path, data):
            info = zipfile.ZipInfo(f'{base}/{path}', date_time=when)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            z.writestr(info, data)

        for path, src in mod['files'].items():
            data = git('show', f'{ref}:{src}', binary=True)
            if path == mod.get('example'):  # scripts du dépôt chargés à côté de la page, sans empreinte
                data = re.sub(rb'src="(?:\.\./)+shared/([\w.-]+\.js)(?:\?v=[^"]*)?"', rb'src="\1"', data)
            put(path, data)
        put('README.md', mod['readme'].format(version=version).encode('utf-8'))
    os.makedirs(out_dir, exist_ok=True)
    open(out_zip, 'wb').write(buf.getvalue())
    return out_zip


def version_md(version, lines):
    """Sous-rubrique « ### Delivery » en fin de la section de la version dans docs/VERSION.md (remplacée)."""
    p = os.path.join(ROOT, 'docs', 'VERSION.md')
    s = io.open(p, encoding='utf-8', newline='').read()
    nl = '\r\n' if '\r\n' in s else '\n'
    head = re.search(r'^## ' + re.escape(version) + r'\b[^\n]*\n', s, re.M)
    if not head:
        print(f'VERSION.md : section « ## {version} » introuvable, rien ajouté.')
        return
    nxt = re.search(r'^## ', s[head.end():], re.M)
    end = head.end() + (nxt.start() if nxt else len(s) - head.end())
    body = s[head.end():end]
    d = re.search(r'^### Delivery\s*$', body, re.M)
    if d:  # rubrique précédente retirée (jusqu'à la rubrique suivante)
        after = re.search(r'^### ', body[d.end():], re.M)
        body = body[:d.start()] + (body[d.end() + after.start():] if after else '')
    section = body.strip('\r\n')
    out = s[:head.end()] + nl + section + nl + nl + '### Delivery' + nl + nl + nl.join(lines) + nl + nl + s[end:]
    io.open(p, 'w', encoding='utf-8', newline='').write(out)
    print(f'VERSION.md : rubrique « Delivery » de la section {version} écrite (à commiter).')


def changelog(version, name, digest, modules=()):
    """Sous-rubrique « ### Livraison » en fin de la section de la version : ligne de l'archive (remplacée si déjà là)."""
    p = os.path.join(ROOT, 'docs', 'CHANGELOG.md')
    s = io.open(p, encoding='utf-8', newline='').read()
    nl = '\r\n' if '\r\n' in s else '\n'
    head = re.search(r'^## \[' + re.escape(version) + r'\][^\n]*\n', s, re.M)
    if not head:
        print(f'CHANGELOG : section « ## [{version}] » introuvable, rien ajouté.')
        return
    nxt = re.search(r'^## \[', s[head.end():], re.M)
    end = head.end() + (nxt.start() if nxt else len(s) - head.end())
    # rubrique et ligne d'une archive précédente retirées (archive refaite : une seule ligne)
    lines = [x for x in s[head.end():end].splitlines() if x.strip() != '### Livraison' and not x.startswith(('- Archive de livraison : ', '- Module package: '))]
    section = nl.join(lines).strip('\r\n')
    line = nl.join([f'- Archive de livraison : `{name}` — SHA-256 `{digest}` (code seul, hors dépôt : dossier `dist/`).', *module_lines(modules)])
    out = s[:head.end()] + nl + section + nl + nl + '### Livraison' + nl + nl + line + nl + nl + s[end:]
    io.open(p, 'w', encoding='utf-8', newline='').write(out)
    print(f'CHANGELOG : rubrique « Livraison » de la section {version} écrite (à commiter).')


def module_lines(modules):
    """Lignes « Livraison » / « Delivery » des paquets de modules : [(nom du zip, empreinte)]."""
    return [f'- Module package: `{n}` — SHA-256 `{d}` (outside the repository: `dist/` folder).' for n, d in modules]


def sha_file(path):
    """Empreinte SHA-256 d'un fichier, écrite à côté (format de sha256sum)."""
    digest = hashlib.sha256(open(path, 'rb').read()).hexdigest()
    io.open(path + '.sha256', 'w', encoding='utf-8', newline='\n').write(f'{digest}  {os.path.basename(path)}\n')
    return digest


def main():
    ap = argparse.ArgumentParser(description='Archive de livraison d’une version publiée (dist/).')
    ap.add_argument('version', nargs='?', help='version (x.y.z) ; défaut : version publiée de config/repository_tree')
    ap.add_argument('--dist', default=os.path.join(ROOT, 'dist'), help='dossier de sortie (défaut : dist/ du dépôt)')
    ap.add_argument('--sans-changelog', action='store_true', help='ne pas écrire la ligne dans docs/CHANGELOG.md')
    ap.add_argument('--force', action='store_true', help='refaire une archive existante')
    ap.add_argument('--route-core', action='append', default=[], metavar='SYSTÈME=SHA256', help='la clé route_core de version.json : le sha256 du module compilé d’un système, construit dans le même run (windows-x86_64, linux-x86_64)')
    ap.add_argument('--sans-modules', action='store_true', help='sans les paquets de modules (MODULES)')
    ap.add_argument('--modules-seulement', action='store_true', help='les paquets de modules seuls, sans l’archive')
    ap.add_argument('--ref', help='essai sans étiquette : archive (et paquets de modules) lus à cette révision ; --dist hors du dépôt, ni CHANGELOG ni VERSION.md')
    o = ap.parse_args()
    route_core = route_core_table(o.route_core)
    version = (o.version or released_version()).lstrip('v')
    tag = f'v{version}'
    dist = os.path.abspath(o.dist)
    if o.modules_seulement:
        for mname in MODULES:
            z = build_module(mname, version, o.ref or tag, dist)
            if z:
                print(f'{z} : SHA-256 {sha_file(z)}')
        return
    if o.ref:  # un essai (paquet à faire installer avant de publier) : jamais dans le dépôt ni dans son dist/
        main_tree = os.path.dirname(os.path.abspath(os.path.join(ROOT, git('rev-parse', '--git-common-dir').strip())))
        for tree in (ROOT, main_tree):
            if os.path.normcase(dist + os.sep).startswith(os.path.normcase(tree + os.sep)):
                raise SystemExit(f'--ref : --dist doit être hors du dépôt ({tree})')
        tag, o.sans_changelog = o.ref, True
        print(f'essai sur {o.ref} ({git("rev-parse", "--short", o.ref).strip()}) : ni étiquette, ni CHANGELOG, ni VERSION.md ; la dette de documentation '
              '(tools/debt.py) n’est pas contrôlée, elle bloque la version publiée')
    else:
        import debt
        debt.gate()      # SOG-0920 : une dette de traduction, de documentation ou de tutoriel non nulle bloque la version publiée
        if subprocess.run(['git', 'rev-parse', '-q', '--verify', f'refs/tags/{tag}'], cwd=ROOT, capture_output=True).returncode:
            raise SystemExit(f'tag {tag} introuvable : publier la version d’abord (MANUEL_EXPLOITATION §6), ou git fetch --tags')
    name = f'{PREFIX}-{version}.zip'
    out_zip = os.path.join(dist, name)
    if os.path.exists(out_zip) and not o.force:
        raise SystemExit(f'{out_zip} existe déjà (--force pour le refaire)')
    n, missing = build(version, tag, out_zip, route_core)
    if missing:
        print(f'{len(missing)} objet(s) LFS absent(s) localement : git lfs fetch origin {tag}…')
        subprocess.run(['git', 'lfs', 'fetch', 'origin', tag], cwd=ROOT)
        n, missing = build(version, tag, out_zip, route_core)
    if missing:
        raise SystemExit(f'archive non écrite : {len(missing)} objet(s) LFS introuvable(s), ex. {missing[0]}')
    digest = sha_file(out_zip)
    print(f'{out_zip} : {n} fichiers, {os.path.getsize(out_zip) / 1e6:.1f} Mo')
    print(f'SHA-256 {digest}')
    modules = []
    for mname in ([] if o.sans_modules else MODULES):
        z = build_module(mname, version, o.ref or tag, dist)
        if z:
            modules.append((os.path.basename(z), sha_file(z)))
            print(f'{z} : SHA-256 {modules[-1][1]}')
    if not o.sans_changelog:
        changelog(version, name, digest, modules)
        version_md(version, [f'- Delivery archive: `{name}` — SHA-256 `{digest}` (code only, outside the repository: `dist/` folder).', *module_lines(modules)])


if __name__ == '__main__':
    main()
