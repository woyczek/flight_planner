"""Adherence map (PLAN.md section M): which cases run for which changed path.

A selector is an area letter (`'B'`: every case of area B) or a case id (`'A12'`).  Rules are tried in order and the
first glob that matches a path decides for that path; the answer for a set of paths is the union of their selectors.
A path that matches nothing runs `FALLBACK` (the smoke case and the static rules).

Globs: `*` stays inside one directory level, `**` crosses directories.
"""
import re
import subprocess

FRAME_ALL = list('ABCDEFGHI')
SHEET = ['B', 'C', 'D', 'E', 'I']
HELP = ['I', 'A11', 'A17', 'A18', 'K2070', 'K2072', 'K2073', 'K2074', 'K2076']
TITLED = ['A2', 'A17', 'A18']          # non-fixed modules: title in the phone header, "?" at the right paragraph, how-to card
BASE_DEFAULT = 'origin/v3'

# (glob, selectors, why) -- order matters: specific before general
RULES = [
    ('shared/carto/vertical_profile.js', ['D358', 'D362', 'I'], 'the vertical profile of the studio (the V2 screens): which spaces the cut holds'),
    ('tests/v3/cases/studio_profile.py', ['D358', 'D362'], 'the case of the profile of the studio'),
    ('tests/v3/cases/gain_proofs.py', ['K1282', 'K1283', 'K1284', 'K1285', 'K1286', 'K1287', 'K1288', 'K1289', 'K1290', 'K1291', 'K1292', 'K1305', 'K1306', 'K1307', 'K1308', 'K1309', 'K1320', 'K1321', 'K1325'], 'A line of gain is proved on invented data'),
    ('tools/base_gains.py', ['I', 'K522', 'K523', 'K1111', 'K1302', 'K1312', 'K1282', 'K1283', 'K1284', 'K1285', 'K1286', 'K1287', 'K1288', 'K1289', 'K1290', 'K1291', 'K1292', 'K1305', 'K1306', 'K1307', 'K1308', 'K1309', 'K1320', 'K1321', 'K1325', 'K1391', 'K1392'], 'A line of gain is proved: the table and its proofs move together'),
    ('tests/v3/cases/proc_done.py', ['K1280'], 'A State said done reads its procedures through detection'),
    ('tests/v3/cases/proc_bounds.py', ['K1278', 'K1279', 'K1353', 'K1354', 'K1355', 'K1356'], 'Bounds of the readers of procedure pages against a hostile page, and what their caller does'),
    ('tools/proc_rnp_star_rows.py', ['K'], 'The non-serial RNP STAR rows (its range check is in the import chain of the branched Italian forms; the STAR rows themselves are not branched)'),
    ('tests/test_proc_rnp_star_rows_unread.py', ['K1268'], 'Author tests of the unread cells of the non-serial RNP STAR rows'),
    ('tests/test_proc_rnp_star_rows.py', ['K1270'], 'Author tests of the non-serial RNP STAR rows'),
    ('tests/fixtures/procedure_authors/**', ['K1268', 'K1270', 'K1335', 'K1336', 'K1337', 'K1338', 'K1339', 'K1340', 'K1341', 'K1342', 'K1343', 'K1344', 'K1345', 'K1346', 'K1348', 'K1349', 'K1351', 'K1352', 'K1375', 'K1378'], 'Invented pages of the readers that nothing registers yet'),
    ('tools/proc_appendix_positions.py', ['K', 'I'], 'Same-page DMS appendix helper (branched with the Italian approach forms)'),
    ('tools/proc_departure_constraints.py', ['I', 'K1334', 'K1350', 'K1351', 'K1352', 'K1401'], 'Departure prose constraints (taken in, nothing registers it)'),
    ('tools/proc_ils_rnav_segments.py', ['K', 'I'], 'Serial RNAV/ILS segments (branched through the form with an appendix; the form without is not)'),
    ('tools/proc_ils_segments_annex.py', ['K', 'I'], 'RNAV/ILS segments with an appendix (branched for Italy)'),
    ('tools/proc_named_rnp.py', ['K', 'I'], 'Named serial RNP coding (branched through the form with an appendix; the form without is not)'),
    ('tools/proc_named_rnp_annex.py', ['K', 'I'], 'Named RNP coding with its appendix (branched for Italy)'),
    ('tools/proc_reader_contract.py', ['K', 'I'], 'JSON budget and refused names of the readers of the author (in the import chain of the branched Italian forms)'),
    ('tools/proc_rnp_metric_rows.py', ['K', 'I'], 'Inline-course RNP coding with metric TCH (branched for Italy)'),
    ('tools/proc_serial_coding.py', ['K', 'I'], 'Serial coding helpers (in the import chain of the branched Italian forms)'),
    ('tools/proc_significant_star.py', ['I', 'K1333', 'K1349', 'K1352'], 'Significant-point STAR rows (taken in, nothing registers it)'),
    ('tests/test_proc_significant_star_limits.py', ['K1333'], 'Author tests, as written'),
    ('tests/test_proc_departure_limits.py', ['K1334', 'K1401'], 'Author tests, as written'),
    ('tests/test_proc_named_rnp.py', ['K1335'], 'Author tests, as written'),
    ('tests/test_proc_named_rnp_annex.py', ['K1336'], 'Author tests, as written'),
    ('tests/test_proc_named_rnp_annex_review.py', ['K1337'], 'Author tests, as written'),
    ('tests/test_proc_named_rnp_review.py', ['K1338'], 'Author tests, as written'),
    ('tests/test_proc_ils_rnav_segments.py', ['K1339'], 'Author tests, as written'),
    ('tests/test_proc_ils_rnav_segments_review.py', ['K1340'], 'Author tests, as written'),
    ('tests/test_proc_ils_segments_annex.py', ['K1341'], 'Author tests, as written'),
    ('tests/test_proc_ils_segments_annex_review.py', ['K1342'], 'Author tests, as written'),
    ('tests/test_proc_rnp_metric_rows.py', ['K1343'], 'Author tests, as written'),
    ('tests/test_proc_rnp_metric_review.py', ['K1344'], 'Author tests, as written'),
    ('tests/test_proc_rnp_star_structured.py', ['K1345'], 'Author tests, as written'),
    ('tests/test_proc_serial_coding.py', ['K1346'], 'Author tests, as written'),
    ('tests/test_proc_appendix_datum.py', ['K1347'], 'Author tests, as written'),
    ('tests/test_proc_star_datum.py', ['K1348'], 'Author tests, as written'),
    ('tests/test_proc_significant_star.py', ['K1349'], 'Author tests, as written'),
    ('tests/test_proc_departure_constraints.py', ['K1350'], 'Author tests, as written'),
    ('tests/test_proc_departure_review.py', ['K1351'], 'Author tests, as written'),
    ('tests/test_procedure_delivery_contract.py', ['K1352'], 'Author tests, as written'),
    ('tools/vfr_source_traces.py', ['K1315'], 'The source vector traces of a VFR chart (taken in, nothing registers it)'),
    ('tests/test_vfr_source_traces.py', ['K1315'], 'Author tests of the source vector traces'),
    ('tests/fixtures/vfr_source_traces/**', ['K1315'], 'Invented geometry of the source vector traces'),
    ('tests/test_hungarocontrol_profile.py', ['K1327'], 'Author tests of the Hungarian profile'),
    ('tests/fixtures/aip_hungarocontrol/**', ['K1327'], 'Invented pages of the Hungarian profile'),
    ('tools/aip/readers/indsub_package.py', ['K691', 'K692', 'K693', 'K694', 'K1580', 'K1624'], 'The Netherlands package: one table per route, the tables selected by their class (the pages wrap each in a table of its own)'),
    ('tools/aip/readers/marked_sections.py', ['K739', 'K1328', 'K1367', 'K1388', 'K1390'], 'RNAV pages with explicit NIL sections (in the table, no profile names it)'),
    ('tests/test_marked_sections.py', ['K1328'], 'Author tests of the RNAV pages with NIL sections'),
    ('tests/fixtures/aip_marked_sections/**', ['K1328'], 'Invented pages of the RNAV pages with NIL sections'),
    ('tools/aip/spaced_point_cells.py', ['K1329', 'K1369', 'K1387', 'K1388'], 'Raw cells of the points of an ENR 4.4 (taken in, nothing registers it)'),
    ('tests/test_spaced_point_cells.py', ['K1329'], 'Author tests of the point cells'),
    ('tests/fixtures/aip_spaced_point_cells/**', ['K1329'], 'Invented pages of the point cells'),
    ('tools/aip/readers/table_sections.py', ['K739', 'K1330', 'K1368', 'K1388', 'K1390', 'K1420'], 'Compact, symbol and spaced tables with NIL sections (in the table, no profile names it)'),
    ('tests/test_table_sections.py', ['K1330'], 'Author tests of the tables with NIL sections'),
    ('tests/fixtures/aip_table_sections/**', ['K1330'], 'Invented pages of the tables with NIL sections'),
    ('tests/test_airnav_directions.py', ['K1271'], 'Author tests taken as they are'),
    ('tests/test_proc_inline_tab.py', ['K1272'], 'Author tests taken as they are'),
    ('tests/test_proc_point_table.py', ['K1273'], 'Author tests taken as they are'),
    ('tests/test_vfr_report_labels.py', ['K1274'], 'Author tests taken as they are'),
    ('tests/test_proc_narrative_star.py', ['K1275'], 'Author tests taken as they are'),
    ('tests/test_vfr_circuit_vectors.py', ['K1276'], 'Author tests taken as they are'),
    ('tests/test_vfr_glyph_holds.py', ['K1277'], 'Author tests taken as they are'),
    ('tools/aip/reading_json.py', ['K1328', 'K1330', 'K1367', 'K1368', 'K1387', 'K1388', 'K1389', 'K1390', 'K1420'], 'The size of a read leg as the common writer notes it (UNL)'),
    ('tests/test_marked_sections_unlimited.py', ['K1367'], 'Author tests taken as they are'),
    ('tests/test_table_sections_unlimited.py', ['K1368'], 'Author tests taken as they are'),
    ('tests/test_spaced_point_datum_conflict.py', ['K1369'], 'Author tests taken as they are'),
    ('tests/test_proc_narrative_context_bound.py', ['K1370'], 'Author tests taken as they are'),
    ('tests/test_pdf_ocr_pixels.py', ['K1371'], 'Author tests taken as they are'),
    ('tests/test_pdf_vfr_glyphs_child.py', ['K1372'], 'Author tests taken as they are'),
    ('tests/fixtures/vfr_glyph_child/**', ['K1372'], 'The invented PDF of the embedded-symbol child (Git LFS)'),
    ('tools/aip_html_navaid_join.py', ['K70', 'K71', 'K733', 'K1373', 'K1391', 'K1392', 'K1405'], 'The join of the Irish route references to the navaids of the ENR 4.1'),
    ('tools/aip_html_navaid_records.py', ['K1426'], 'The source records of the ENR 4.1 tables in seven, eight and ten columns (not registered, nothing calls it)'),
    ('tests/test_airnav_navaid_join.py', ['K1373'], 'Author tests taken as they are'),
    ('tests/test_aip_html_navaid_records.py', ['K1426'], 'Author tests taken as they are'),
    ('tests/test_airnav_required_distance.py', ['K1374'], 'Author tests taken as they are'),
    ('tests/fixtures/enr_navaid_join/**', ['K1373'], 'Invented pages of the navaid join'),
    ('tests/html_navaid_records_fixtures.py', ['K1426'], 'Invented ENR 4.1 tables built by the author'),
    ('tests/fixtures/html_navaid_records/**', ['K1426'], 'Invented ENR 4.1 pages in seven, eight and ten columns'),
    ('tools/aip_control_volumes.py', ['K1427'], 'The control cells and sectors of an AIXM 4.5 snapshot (not registered, nothing calls it)'),
    ('tools/aip_control_xml.py', ['K1427', 'K1428'], 'The bounded scan of the control snapshot (not registered, nothing calls it)'),
    ('tools/aip45_source.py', ['K1427', 'K1428'], 'The retained-source budget of the AIXM 4.5 readers (not registered, nothing calls it)'),
    ('tests/test_aip_control_volumes.py', ['K1427'], 'Author tests taken as they are'),
    ('tests/test_aip_control_volumes_parts.py', ['K1427'], 'Author tests taken as they are'),
    ('tests/control_volume_fixtures.py', ['K1427'], 'Invented AIXM 4.5 control snapshots built by the author'),
    ('tests/fixtures/control_volumes/**', ['K1427'], 'Invented control snapshots with their references'),
    ('tools/aip45_routes.py', ['K1428'], 'The route legs of an AIXM 4.5 snapshot (not registered, nothing calls it)'),
    ('tests/test_aip45_routes.py', ['K1428'], 'Author tests taken as they are'),
    ('tests/aip45_route_fixtures.py', ['K1428'], 'Invented AIXM 4.5 route legs built by the author'),
    ('tests/fixtures/aip45_routes/**', ['K1428'], 'Invented route snapshots with their references'),
    ('tools/aip45_frontier_paths.py', ['K1439'], 'The exact-anchor FNT source paths of an AIXM 4.5 snapshot (not registered, nothing calls it)'),
    ('tests/test_aip45_frontier_paths.py', ['K1439'], 'Author tests taken as they are'),
    ('tests/frontier_path_fixtures.py', ['K1439'], 'Invented AIXM 4.5 borders and FNT boundaries built by the author'),
    ('tests/fixtures/frontier_paths/**', ['K1439'], 'Invented frontier snapshots with their references'),
    ('tests/test_collection_staging.py', ['K1465'], 'Author tests taken as they are'),
    ('tools/aip/package.py', ['K', 'K1430'], 'The common part of the package readers: the page readers and the bounded feed of the HTML parser (SOG-0831)'),
    ('tools/aip/html_tables.py', ['K', 'K1430'], 'The tables of an eAIP page, shared by the readers of the packages and of the author (SOG-0831: fed in blocks)'),
    ('tools/uk_package.py', ['K', 'K1430'], 'The package of the United Kingdom (SOG-0831: the runway section is fed in blocks)'),
    ('tools/avians_eaip.py', ['K', 'K1430'], 'The tables of the page of Iceland saved by hand (SOG-0831: fed in blocks)'),
    ('tests/v3/cases/aip_package.py', ['K742', 'K743', 'K764', 'K1430'], 'The cases of the family PACKAGE, the local inventory and the endless tag'),
    ('tests/test_aip_html_valueless.py', ['K1405'], 'Author tests taken as they are'),
    ('tests/test_airnav_source_guards.py', ['K1406', 'K1408'], 'Author tests taken as they are'),
    ('tests/test_airnav_value_redirect_guards.py', ['K1408'], 'Author tests taken as they are'),
    ('tests/test_airnav_remark_bounds.py', ['K1408'], 'Author tests taken as they are'),
    ('tools/proc_grid_cells.py', ['K1376', 'K1377', 'K1379'], 'The bounded physical cells of the two grid readers (nothing registers them)'),
    ('tools/proc_star_route_grid.py', ['K1376', 'K1377', 'K1379'], 'The physical STAR route-description grid (nothing registers it)'),
    ('tests/test_proc_star_route_grid.py', ['K1376'], 'Author tests taken as they are'),
    ('tests/test_proc_star_grid_units.py', ['K1377'], 'Author tests taken as they are'),
    ('tools/proc_common_coding_grid.py', ['K1386', 'K1375', 'K1378'], 'The common SID and STAR coding grid (nothing registers it)'),
    ('tests/test_proc_star_extracted_grid.py', ['K1379'], 'Author tests taken as they are'),
    ('tools/pdf_grid_child.py', ['K1379', 'K1380'], 'The bounded grid child (nothing calls it from the suite)'),
    ('tools/proc_native_grid.py', ['K1381', 'K1386', 'K1389', 'K1390'], 'The closed physical grid pages (nothing registers a reader of them)'),
    ('tools/proc_transition_grid.py', ['K1381', 'K1386'], 'The RNAV transition grids (not registered)'),
    ('tools/aip_html_note_inventory.py', ['K1382', 'K1383'], 'The development inventory of the ENR notes'),
    ('tools/vfr_coordinate_blocks.py', ['K1384', 'K1385'], 'The OCR coordinate-label blocks (not wired)'),
    ('tools/debt.py', ['I90', 'I91'], 'The register of debt (SOG-0920): translation, documentation and tutorial written in French only, one line each in docs/debt.txt; the gate of the published version'),
    ('tools/net_relay.py', ['I89', 'K169'], 'The body of a relayed answer (/__setup/net): the 12 MiB cap counted on the bytes read and decompressed, 413 toobig without body, gzip by pieces, the console line'),
    ('tools/safe_json.py', ['K469', 'K1490', 'I', 'K1583'], 'The one bounded reader of the untrusted JSON files (read, load, loads) and its strict reader loads_strict (one reason per refusal)'),
    ('tools/eaip_grid_replay.py', ['K1352', 'K1386', 'K1407', 'K469'], 'The offline replay of the grid readers (a development tool, never a base)'),
    ('tests/test_pdf_grid_limits.py', ['K1380'], 'Author tests taken as they are'),
    ('tests/test_proc_transition_grid.py', ['K1381', 'K1386'], 'Author tests taken as they are'),
    ('tests/test_aip_html_note_inventory.py', ['K1382'], 'Author tests taken as they are'),
    ('tests/test_aip_html_note_limits.py', ['K1383'], 'Author tests taken as they are'),
    ('tests/test_vfr_coordinate_blocks.py', ['K1384', 'K1385'], 'Author tests taken as they are'),
    ('tests/test_vfr_coordinate_limits.py', ['K1385'], 'Author tests taken as they are'),
    ('tests/test_eaip_grid_replay.py', ['K1386'], 'Author tests taken as they are'),
    ('tools/aip/point_context.py', ['K739', 'K1387', 'K1388', 'K1419', 'K1420', 'K1421'], 'The declared datum facts of the point families'),
    ('tools/aip/readers/compact_point_notes.py', ['K739', 'K1387', 'K1388'], 'Compact designated points (in the table, no profile names it)'),
    ('tools/aip/readers/spaced_designators.py', ['K739', 'K1387', 'K1388'], 'Spaced designated points (in the table, no profile names it)'),
    ('tools/aip/readers/rnav_point_sections.py', ['K739', 'K1388', 'K1390', 'K1404', 'K1420'], 'Routes, NIL sections and points together (in the table, no profile names it)'),
    ('tools/aip/compact_designator_cells.py', ['K1419', 'K1420', 'K1421'], 'Raw occurrences of a compact ENR 4.4 (used by the two readers below)'),
    ('tools/aip/readers/compact_designators.py', ['K739', 'K1419', 'K1420', 'K1421'], 'Compact designated points under an explicit datum (in the table, no profile names it)'),
    ('tools/aip/readers/indexed_point_sections.py', ['K739', 'K1419', 'K1420', 'K1421'], 'Routes and compact points read together (in the table, no profile names it)'),
    ('tools/aip/readers/restricted_grid.py', ['K739', 'K1389', 'K1390', 'K1403'], 'Restricted-route grids (in the table, no profile names it)'),
    ('tools/aip/readers/guarded_rnav_sections.py', ['K739', 'K1390', 'K1404'], 'Ordinary and restricted routes collated (in the table, no profile names it)'),
    ('tests/test_point_completion.py', ['K1387'], 'Author tests taken as they are'),
    ('tests/test_rnav_point_sections.py', ['K1388'], 'Author tests taken as they are'),
    ('tests/test_restricted_grid.py', ['K1389'], 'Author tests taken as they are'),
    ('tests/test_guarded_rnav_sections.py', ['K1390'], 'Author tests taken as they are'),
    ('tests/restricted_grid_fixtures.py', ['K1389', 'K1390', 'K1403'], 'Invented pages built by the author for the restricted grids'),
    ('tests/fixtures/aip_point_completion/**', ['K1387'], 'Invented pages of the point families'),
    ('tests/fixtures/aip_rnav_points/**', ['K1388'], 'Invented pages of routes and points'),
    ('tests/fixtures/aip_restricted_grid/**', ['K1389', 'K1390'], 'Invented pages of the restricted grids'),
    ('tools/aip_aixm_snapshot.py', ['K1393', 'K1394', 'K1395', 'K1396', 'K1398', 'K1399', 'K1423', 'K1424', 'K1425'], 'The shared bounded scan of the AIXM fact components (nothing calls them from the suite)'),
    ('tools/aip_aixm_points.py', ['K1393', 'K1395', 'K1396', 'K1398', 'K1399', 'K1423'], 'The AIXM point and navaid snapshots (not registered)'),
    ('tools/aip_aixm_cells.py', ['K1395', 'K1396', 'K1423', 'K1424', 'K1425'], 'The AIXM source cells and links shared by the fact readers'),
    ('tools/aip_aixm_indications.py', ['K1395'], 'The AIXM distance and bearing indications (not registered)'),
    ('tools/aip_aixm_route_facts.py', ['K1396'], 'The AIXM route availability and cruising levels (not registered)'),
    ('tools/aip_aixm_descriptions.py', ['K1423'], 'The AIXM route identities and point descriptions (not registered, nothing calls it)'),
    ('tools/aip_aixm_navaid_components.py', ['K1424', 'K1425'], 'The AIXM navaid systems and equipment (not registered, nothing calls it)'),
    ('tools/aip_aixm_navaid_status.py', ['K1425'], 'The AIXM navaid states, schedules and notes (not registered, nothing calls it)'),
    ('tools/aip_aixm_status_rules.py', ['K1425'], 'The closed rules and the shared source helpers of the AIXM navaid states (not registered, nothing calls it)'),
    ('tools/aip_fact_encoding.py', ['K1396', 'K1397', 'K1400', 'K1407', 'K1409', 'K1410', 'K1411', 'K1412', 'K1413', 'K1414', 'K1415', 'K1416', 'K1417', 'K1418', 'K1419', 'K1420', 'K1421', 'K1423', 'K1424', 'K1425', 'K1426', 'K1427', 'K1428'], 'The finite JSON encoding of the facts of the author'),
    ('tools/aip_fact_budget.py', ['K1396', 'K1397', 'K1400', 'K1410', 'K1411', 'K1413', 'K1414', 'K1415', 'K1416', 'K1417', 'K1418', 'K1419', 'K1421', 'K1423', 'K1424', 'K1425'], 'The cumulative budget of retained facts'),
    ('tests/aixm_snapshot_fixtures.py', ['K1393', 'K1394', 'K1395', 'K1396', 'K1398', 'K1399', 'K1423'], 'Invented AIXM snapshots built by the author'),
    ('tests/aixm_description_fixtures.py', ['K1423', 'K1424', 'K1425'], 'Invented AIXM descriptions built by the author'),
    ('tests/aixm_navaid_component_fixtures.py', ['K1424', 'K1425'], 'Invented AIXM navaid systems and equipment built by the author'),
    ('tests/aixm_navaid_status_fixtures.py', ['K1425'], 'Invented AIXM navaid states and schedules built by the author'),
    ('tests/aixm_indication_fixtures.py', ['K1395'], 'Invented AIXM indications built by the author'),
    ('tests/aixm_route_fixtures.py', ['K1396', 'K1423', 'K1424', 'K1425'], 'Invented AIXM route facts built by the author'),
    ('tests/fixtures/aixm_point_snapshot/**', ['K1393'], 'Invented AIXM point and navaid files'),
    ('tests/fixtures/aixm_indications/**', ['K1395'], 'Invented AIXM indication file'),
    ('tests/fixtures/aixm_route_facts/**', ['K1396'], 'Invented AIXM route file'),
    ('tests/fixtures/aixm_descriptions/**', ['K1423'], 'Invented AIXM route and point files'),
    ('tests/fixtures/aixm_navaid_components/**', ['K1424'], 'Invented AIXM navaid system and equipment files'),
    ('tests/fixtures/aixm_navaid_status/**', ['K1425'], 'Invented AIXM navaid status files'),
    ('tests/test_aip_aixm_points.py', ['K1393'], 'Author tests taken as they are'),
    ('tests/test_aip_aixm_snapshot.py', ['K1394'], 'Author tests taken as they are'),
    ('tests/test_aip_aixm_indications.py', ['K1395'], 'Author tests taken as they are'),
    ('tests/test_aip_aixm_route_facts.py', ['K1396'], 'Author tests taken as they are'),
    ('tests/test_aip_aixm_descriptions.py', ['K1423'], 'Author tests taken as they are'),
    ('tests/test_aip_aixm_descriptions_review.py', ['K1423'], 'Author tests taken as they are'),
    ('tests/test_aip_aixm_navaid_components.py', ['K1424'], 'Author tests taken as they are'),
    ('tests/test_aip_aixm_navaid_components_review.py', ['K1424'], 'Author tests taken as they are'),
    ('tests/test_aip_aixm_navaid_status.py', ['K1425'], 'Author tests taken as they are'),
    ('tests/test_aip_aixm_status_validation.py', ['K1425'], 'Author tests taken as they are'),
    ('tests/test_aip_fact_budget.py', ['K1397'], 'Author tests taken as they are'),
    ('tests/test_aip_aixm_snapshot_security.py', ['K1399'], 'Author tests taken as they are'),
    ('tests/test_aip_fact_encoding.py', ['K1400'], 'Author tests taken as they are'),
    ('tests/test_proc_departure_preflight.py', ['K1401'], 'Author tests taken as they are'),
    ('tests/test_restricted_grid_context.py', ['K1403'], 'Author tests taken as they are'),
    ('tests/test_reader_point_locals.py', ['K1404'], 'Author tests taken as they are'),
    ('tests/test_proc_common_coding_grid.py', ['K1375'], 'Author tests taken as they are'),
    ('tests/test_proc_common_grid_datum.py', ['K1378'], 'Author tests taken as they are'),
    ('tests/procedure_delivery_policy.py', ['K1335', 'K1339', 'K1352'], 'The layout policy that the author’s procedure tests share'),
    ('tests/test_eaip_grid_json_guard.py', ['K1407'], 'Author tests taken as they are'),
    ('tools/aip_connecting_path.py', ['K1409', 'K1410', 'K1411', 'K1413', 'K1415', 'K1416', 'K1418'], 'The syntax of a printed connecting flight plan (nothing calls it)'),
    ('tools/aip_connecting_plans.py', ['K1410', 'K1411', 'K1413', 'K1415', 'K1416', 'K1418'], 'The ENR 3.3 FRA connecting tables (not registered)'),
    ('tests/connecting_plans_fixtures.py', ['K1410', 'K1418'], 'Invented connecting tables built by the author'),
    ('tests/fixtures/connecting_plans/**', ['K1410', 'K1418'], 'Invented connecting tables'),
    ('tests/test_aip_connecting_path.py', ['K1409'], 'Author tests taken as they are'),
    ('tests/test_aip_connecting_plans.py', ['K1410'], 'Author tests taken as they are'),
    ('tests/test_connecting_text_edges.py', ['K1418'], 'Author tests taken as they are'),
    ('tests/test_connecting_text_scope.py', ['K1418'], 'Author tests taken as they are'),
    ('tests/test_connecting_scope_barriers.py', ['K1418'], 'Author tests taken as they are'),
    ('tests/test_compact_designators.py', ['K1419'], 'Author tests taken as they are'),
    ('tests/test_designator_scope.py', ['K1419'], 'Author tests taken as they are'),
    ('tests/test_point_row_accounting.py', ['K1419'], 'Author tests taken as they are'),
    ('tests/test_complete_coordinate_guards.py', ['K1419'], 'Author tests taken as they are'),
    ('tests/test_datum_reference_bounds.py', ['K1419'], 'Author tests taken as they are'),
    ('tests/test_designator_condition_capacity.py', ['K1419'], 'Author tests taken as they are'),
    ('tests/test_designator_symbol_coordinates.py', ['K1419'], 'Author tests taken as they are'),
    ('tests/test_indexed_point_sections.py', ['K1420'], 'Author tests taken as they are'),
    ('tests/designator_fixtures.py', ['K1419', 'K1420'], 'Invented pages built by the author for the compact points'),
    ('tests/indexed_points_fixtures.py', ['K1419', 'K1420'], 'Invented collections built by the author'),
    ('tests/fixtures/aip_compact_designators/**', ['K1419'], 'Invented pages of the compact points'),
    ('tests/fixtures/aip_indexed_points/**', ['K1420'], 'Invented collections of routes and points'),
    ('tests/v3/cases/aip_interleaved_fixtures.py', ['K1419', 'K1420', 'K1421'], 'Invented route pages that the collections reuse'),
    ('tools/aip_word_rows.py', ['K1412', 'K1413', 'K1415', 'K1416'], 'The positioned words of a page grouped into rows (nothing calls it)'),
    ('tools/aip_connecting_columns.py', ['K1413', 'K1415', 'K1416'], 'The connecting tables read from their columns (not registered)'),
    ('tools/aip_mixed_sections.py', ['K1414', 'K1415', 'K1417'], 'A subsection published NIL beside prose of references (not registered)'),
    ('tests/connecting_columns_fixtures.py', ['K1412', 'K1413', 'K1416'], 'Invented positioned tables built by the author'),
    ('tests/fixtures/connecting_columns/**', ['K1413', 'K1416'], 'Invented positioned tables'),
    ('tests/mixed_sections_fixtures.py', ['K1414', 'K1417'], 'An invented mixed subsection built by the author'),
    ('tests/fixtures/mixed_sections/**', ['K1414', 'K1417'], 'An invented mixed subsection'),
    ('tests/test_aip_word_rows.py', ['K1412'], 'Author tests taken as they are'),
    ('tests/test_aip_connecting_columns.py', ['K1413'], 'Author tests taken as they are'),
    ('tests/test_connecting_columns_edges.py', ['K1416'], 'Author tests taken as they are'),
    ('tests/test_connecting_columns_scope.py', ['K1416'], 'Author tests taken as they are'),
    ('tests/test_physical_scope_barriers.py', ['K1416'], 'Author tests taken as they are'),
    ('tests/test_aip_mixed_sections.py', ['K1414'], 'Author tests taken as they are'),
    ('tests/test_mixed_section_edges.py', ['K1417'], 'Author tests taken as they are'),
    ('tests/test_mixed_scope_followup.py', ['K1417'], 'Author tests taken as they are'),
    ('tests/test_mixed_number_scopes.py', ['K1417'], 'Author tests taken as they are'),
    ('tests/test_mixed_literal_headings.py', ['K1417'], 'Author tests taken as they are'),
    ('tests/test_mixed_list_captions.py', ['K1417'], 'Author tests taken as they are'),
    ('tests/test_mixed_latest_refusals.py', ['K1417'], 'Author tests taken as they are'),
    ('tests/test_mixed_civil_ranges.py', ['K1417'], 'Author tests taken as they are'),
    ('tests/test_mixed_list_sentences.py', ['K1417'], 'Author tests taken as they are'),
    ('tests/v3/cases/author_tests.py', ['K1268', 'K1270', 'K1271', 'K1272', 'K1273', 'K1274', 'K1275', 'K1276', 'K1277', 'K1315', 'K1327', 'K1328', 'K1329', 'K1330', 'K1333', 'K1334', 'K1335', 'K1336', 'K1337', 'K1338', 'K1339', 'K1340', 'K1341', 'K1342', 'K1343', 'K1344', 'K1345', 'K1346', 'K1347', 'K1348', 'K1349', 'K1350', 'K1351', 'K1352', 'K1367', 'K1368', 'K1369', 'K1370', 'K1371', 'K1372', 'K1373', 'K1374', 'K1376', 'K1377', 'K1379', 'K1380', 'K1381', 'K1382', 'K1383', 'K1384', 'K1385', 'K1386', 'K1387', 'K1388', 'K1389', 'K1390', 'K1393', 'K1394', 'K1395', 'K1396', 'K1397', 'K1398', 'K1399', 'K1400', 'K1401', 'K1402', 'K1403', 'K1404', 'K1375', 'K1378', 'K1405', 'K1406', 'K1407', 'K1408', 'K1409', 'K1410', 'K1411', 'K1412', 'K1413', 'K1414', 'K1415', 'K1416', 'K1417', 'K1418', 'K1419', 'K1420', 'K1421', 'K1423'], "The author's unittest files, one case per file"),
    ('tools/airnav_eaip.py', ['K70', 'K71', 'K733', 'K1137', 'K1138', 'K1139', 'K1140', 'K1141', 'K1142', 'K1143', 'K1144', 'K1145', 'K1146', 'K1147', 'K1148', 'K1149', 'K1150', 'K1151', 'K1152', 'K1153', 'K1154', 'K1155', 'K1156', 'K1157', 'K1158', 'K1181', 'K1182', 'K1183', 'K1184', 'K1185', 'K1186', 'K1187', 'K1188', 'K1189', 'K1190', 'K1191', 'K1192', 'K1193', 'K1194', 'K1195', 'K1196', 'K1197', 'K1198', 'K1199', 'K1200', 'K1201', 'K1202', 'K1203', 'K1204', 'K1205', 'K1206', 'K1207', 'K1208', 'K1209', 'K1210', 'K1211', 'K1212', 'K1213', 'K1214', 'K1215', 'K1271', 'K1373', 'K1374', 'K1391', 'K1392', 'K1406', 'K1408'], 'The Irish ENR reader, its published direction and the exported GeoJSON'),
    ('tools/aip_html_limits.py', ['K70', 'K1181', 'K1182', 'K1183', 'K1184', 'K1185', 'K1186', 'K1187', 'K1188', 'K1189', 'K1190', 'K1191', 'K1192', 'K1193', 'K1194', 'K1195'], 'The highest usable levels (caps) of the Irish legs'),
    ('tools/aip_html_mea.py', ['K70', 'K1196', 'K1197', 'K1198', 'K1199', 'K1200', 'K1201', 'K1202', 'K1203', 'K1204', 'K1205', 'K1206', 'K1207', 'K1208', 'K1209', 'K1210', 'K1211', 'K1212', 'K1213', 'K1214', 'K1215'], 'The explicit MEA of the Irish legs'),
    ('tools/aip_html_series.py', ['K70', 'K1137', 'K1138', 'K1139', 'K1140', 'K1141', 'K1142', 'K1143', 'K1144', 'K1145', 'K1146', 'K1147', 'K1148', 'K1149', 'K1150', 'K1158', 'K1181', 'K1182', 'K1183', 'K1184', 'K1185', 'K1186', 'K1187', 'K1188', 'K1189', 'K1190', 'K1191', 'K1192', 'K1193', 'K1194', 'K1195', 'K1196', 'K1197', 'K1198', 'K1199', 'K1200', 'K1201', 'K1202', 'K1203', 'K1204', 'K1205', 'K1206', 'K1207', 'K1208', 'K1209', 'K1210', 'K1211', 'K1212', 'K1213', 'K1214', 'K1215', 'K1271', 'K1405'], 'The direction columns (cruising series) of the nested Annex-15 HTML table'),
    ('tests/v3/cases/airnav_directions.py', ['K70', 'K1137', 'K1138', 'K1139', 'K1140', 'K1141', 'K1142', 'K1143', 'K1144', 'K1145', 'K1146', 'K1147', 'K1148', 'K1149', 'K1150', 'K1151', 'K1152', 'K1153', 'K1154', 'K1155', 'K1156', 'K1157', 'K1158', 'K1181', 'K1182', 'K1183', 'K1184', 'K1185', 'K1186', 'K1187', 'K1188', 'K1189', 'K1190', 'K1191', 'K1192', 'K1193', 'K1194', 'K1195', 'K1196', 'K1197', 'K1198', 'K1199', 'K1200', 'K1201', 'K1202', 'K1203', 'K1204', 'K1205', 'K1206', 'K1207', 'K1208', 'K1209', 'K1210', 'K1211', 'K1212', 'K1213', 'K1214', 'K1215'], 'Invented tables: the published direction of the Irish airways'),
    ('tools/pdf_ocr_words_child.py', ['K1179', 'K1180', 'K1275', 'K1332', 'K1371'], 'Bounded OCR child feeding the narrative reader (not called by anything yet)'),
    ('tests/v3/cases/space_readers.py', ['K1222', 'K1223', 'K1224', 'K1225', 'K1226', 'K1227', 'K1228', 'K1229', 'K1230', 'K1231', 'K1232', 'K1233', 'K1234', 'K1235', 'K1236', 'K1237', 'K1238', 'K1239', 'K1240', 'K1241', 'K1242', 'K1243', 'K1244', 'K1245', 'K1310', 'K1311', 'K1312', 'K1316', 'K1317', 'K1318', 'K1319'], 'The space readers, a case for each kind and reader (SOG-0782)'),
    ('tools/proc_narrative_star.py', ['K1161', 'K1162', 'K1163', 'K1164', 'K1165', 'K1166', 'K1167', 'K1168', 'K1169', 'K1170', 'K1171', 'K1172', 'K1173', 'K1174', 'K1175', 'K1176', 'K1177', 'K1178', 'K1179', 'K1180', 'K1275', 'K1370'], 'OCR narrative STAR and prefix-DMS coordinates, on invented words (not yet wired)'),
    ('tests/v3/cases/proc_narrative_star.py', ['K1161', 'K1162', 'K1163', 'K1164', 'K1165', 'K1166', 'K1167', 'K1168', 'K1169', 'K1170', 'K1171', 'K1172', 'K1173', 'K1174', 'K1175', 'K1176', 'K1177', 'K1178', 'K1179', 'K1180', 'K1332'], 'Invented OCR narrative and coordinate cases'),
    ('tools/proc_serial_read.py', ['K1260', 'K1261', 'K1262', 'K1263', 'K1264', 'K1265', 'K1266', 'K1267'], 'The inline serial coding tables, branched: coordinator, bounds of the child, an invented PDF end to end'),
    ('tests/v3/cases/proc_serial_inline.py', ['K1260', 'K1261', 'K1262', 'K1263', 'K1264', 'K1265', 'K1266', 'K1267'], 'The inline serial coding tables, branched: coordinator, bounds of the child, an invented PDF end to end'),
    ('tests/v3/fixtures/procedure_readers/hr/', ['K1260', 'K1261', 'K1262', 'K1263', 'K1264', 'K1265', 'K1266', 'K1267'], 'The inline serial coding tables, branched: coordinator, bounds of the child, an invented PDF end to end'),
    ('tools/pdf_charboxes_child.py', ['K1260', 'K1261', 'K1262', 'K1263', 'K1264', 'K1265', 'K1266', 'K1267'], 'The inline serial coding tables, branched: coordinator, bounds of the child, an invented PDF end to end'),
    ('tools/proc_inline_tab.py', ['K1079', 'K1080', 'K1081', 'K1082', 'K1083', 'K1084', 'K1085', 'K1086', 'K1087', 'K1088', 'K1089', 'K1090', 'K1091', 'K1092', 'K1093', 'K1267', 'K1272', 'K1352'], 'Pure readers of procedure and VFR documents, proved on invented rows and glyphs'),
    ('tools/proc_serial_positions.py', ['K1079', 'K1080', 'K1081', 'K1082', 'K1083', 'K1084', 'K1085', 'K1086', 'K1087', 'K1088', 'K1089', 'K1090', 'K1091', 'K1092', 'K1093', 'K1267'], 'Pure readers of procedure and VFR documents, proved on invented rows and glyphs'),
    ('tools/proc_point_table.py', ['K1094', 'K1095', 'K1096', 'K1097', 'K1098', 'K1099', 'K1100', 'K1101', 'K1102', 'K1273'], 'Pure readers of procedure and VFR documents, proved on invented rows and glyphs'),
    ('tools/vfr_report_labels.py', ['K1103', 'K1104', 'K1105', 'K1106', 'K1107', 'K1108', 'K1109', 'K1110', 'K1274'], 'Pure readers of procedure and VFR documents, proved on invented rows and glyphs'),
    ('tests/v3/cases/proc_pure_readers.py', ['K1079', 'K1080', 'K1081', 'K1082', 'K1083', 'K1084', 'K1085', 'K1086', 'K1087', 'K1088', 'K1089', 'K1090', 'K1091', 'K1092', 'K1093', 'K1094', 'K1095', 'K1096', 'K1097', 'K1098', 'K1099', 'K1100', 'K1101', 'K1102', 'K1103', 'K1104', 'K1105', 'K1106', 'K1107', 'K1108', 'K1109', 'K1110'], 'Pure readers of procedure and VFR documents, proved on invented rows and glyphs'),
    ('tools/vfr_circuit_vectors.py', ['K1112', 'K1113', 'K1114', 'K1115', 'K1116', 'K1117', 'K1118', 'K1119', 'K1120', 'K1121', 'K1122', 'K1123', 'K1124', 'K1125', 'K1126', 'K1127', 'K1128', 'K1129', 'K1130', 'K1131', 'K1132', 'K1133', 'K1276', 'K1315', 'K1323'], 'The circuit traces and, through them, the holding glyphs (the second reader reuses its checks and its curve sampling)'),
    ('tools/vfr_glyph_holds.py', ['K1123', 'K1124', 'K1125', 'K1126', 'K1127', 'K1128', 'K1129', 'K1130', 'K1131', 'K1132', 'K1133', 'K1277', 'K1372'], 'Pure readers of procedure and VFR documents, proved on invented rows and glyphs'),
    ('tests/v3/cases/vfr_drawn_readers.py', ['K1112', 'K1113', 'K1114', 'K1115', 'K1116', 'K1117', 'K1118', 'K1119', 'K1120', 'K1121', 'K1122', 'K1123', 'K1124', 'K1125', 'K1126', 'K1127', 'K1128', 'K1129', 'K1130', 'K1131', 'K1132', 'K1133', 'K1323'], 'Pure readers of procedure and VFR documents, proved on invented rows and glyphs'),
    ('tools/pdf_charboxes_child.py', ['K1079', 'K1080', 'K1081', 'K1082', 'K1083', 'K1084', 'K1085', 'K1086', 'K1087', 'K1088', 'K1089', 'K1090', 'K1091', 'K1092', 'K1093'], 'Fixed bounded PDF child feeding a pure reader of procedure or VFR documents (not called by anything yet)'),
    ('tools/pdf_vfr_vectors_child.py', ['K1112', 'K1113', 'K1114', 'K1115', 'K1116', 'K1117', 'K1118', 'K1119', 'K1120', 'K1121', 'K1122', 'K1276'], 'Fixed bounded PDF child feeding a pure reader of procedure or VFR documents (not called by anything yet)'),
    ('tools/pdf_vfr_glyphs_child.py', ['K1123', 'K1124', 'K1125', 'K1126', 'K1127', 'K1128', 'K1129', 'K1130', 'K1131', 'K1132', 'K1133', 'K1372'], 'Fixed bounded PDF child feeding a pure reader of procedure or VFR documents (not called by anything yet)'),
    ('tests/v3/cases/proc_kinds.py', ['K797', 'K1357'], 'Kinds of procedures proved on invented pages'),
    ('tools/chart_register.py', ['K796', 'K1433', 'K1434', 'K1435', 'K1436', 'K1437'], 'The register of the official readers of the types Ground, VAC and VACH (SOG-0836)'),
    ('tools/space_register.py', ['K796', 'K1247', 'K1248', 'K1250'], 'The register of the official space readers (SOG-0782)'),
    ('tools/aip/progress.py', ['K794', 'K795', 'K796', 'K798', 'K799', 'K1247', 'K1248', 'K1250', 'K1434'], 'Progress of the readers by State, one pure function'),
    ('tools/build_reader_progress.py', ['K794', 'K795', 'K796', 'K798', 'K799', 'K1248', 'K1250', 'K1434'], 'Generator of the committed table of the progress of the readers'),
    ('frame/aerodb/reader_progress.json', ['K794', 'K795', 'K796', 'K798', 'K799'], 'Committed table of the progress of the readers'),
    ('tests/v3/cases/reader_progress.py', ['K794', 'K795', 'K796', 'K798', 'K799'], 'Progress of the readers: the function, the generator, the committed table'),
    ('tools/build_source_references.py', ['K787', 'K788', 'K789'], 'Table of the public references drawn from the source atlas'),
    ('frame/aerodb/catalogue.js', ['K', 'K1432', 'K2395'], 'The catalogue of the sources: the address of each page is on a host its source declares (https)'),
    ('frame/aerodb/source_references.json', ['K787', 'K788', 'K789'], 'Committed table of the public references of the sources'),
    ('tests/v3/cases/source_references.py', ['K787', 'K788', 'K789'], 'Source references: public only, aligned with the cards and the profiles'),
    ('tools/pdf_preview_child.py', ['K888'], 'Fixed bounded PDF raster child used by the source atlas'),
    ('tools/source_atlas.py', ['K880', 'K881', 'K882', 'K883', 'K884', 'K885', 'K886', 'K887', 'K888', 'K790', 'K791', 'K792', 'K793'], 'Local source atlas, exact original/data links and bounded read-only serving'),
    ('tools/source-atlas/**', ['K880', 'K881', 'K882', 'K883', 'K884', 'K885', 'K886', 'K887', 'K888', 'K790', 'K791', 'K792', 'K793'], 'Source atlas interface and visual/data references'),
    ('tests/v3/cases/source_atlas.py', ['K880', 'K881', 'K882', 'K883', 'K884', 'K885', 'K886', 'K887', 'K888', 'K790', 'K791', 'K792', 'K793'], 'Source atlas invented counterexamples'),
    ('tools/aero_cycles.py', ['K', 'I'], 'Shared PDF-source lifecycle; preserve the full aerodb scope'),
    ('frame/aerodb/reads.json', ['I80'], 'The declarations of the staged readers (SOG-0863): what each tool of the base reads and writes, by closed families'),
    ('tests/v3/reads_scan.py', ['I80'], 'The scan and the check of the staged readers (SOG-0863)'),
    ('tools/base_upload.py', ['K', 'I', 'L197', 'K1465', 'K1581', 'K1676', 'K2156'], 'Shared PDF-source lifecycle; preserve the full aerodb scope'),
    ('tools/skyguide_enr.py', ['K684', 'K685', 'K686', 'K687', 'K688', 'K717', 'K736', 'I'], 'Swiss airway tables, complete section, direction columns, source lifecycle and personal gates'),
    ('tools/enav_enr.py', ['K717', 'K721', 'K722', 'K723', 'K724', 'K725', 'K736', 'I'], 'ENAV Italy airway tables, complete PDF intake, direction columns and source lifecycle'),
    ('tools/naviair_enr.py', ['K716', 'K717', 'K718', 'K719', 'K720', 'K721', 'K722', 'K723', 'K724', 'K725', 'K684', 'K685', 'K686', 'K687', 'K688', 'K736', 'I'], 'Naviair Denmark reader, direction columns and the geographic distance helper reused by ENAV and Skyguide'),
    ('tools/aip_directions.py', ['K717', 'K736', 'K737', 'I'], 'Published direction columns, named level limits and the audit of a derivative'),
    ('tools/aip_pdf_directions.py', ['K717', 'K718', 'K687', 'K724', 'K737', 'I'], 'Guarded native PDF direction columns, mirrored headers and exact continuation endpoints'),
    ('tools/pdf_words_child.py', ['K717', 'K718', 'K687', 'K724', 'I'], 'Fixed bounded positioned-PDF decoder'),
    ('tools/aip_capture.py', ['K718', 'K687', 'K724', 'I'], 'One owned bounded staging of a deposited PDF for the positioned readers'),
    ('tools/route_engine/airway_permissions.py', ['K1026', 'K1028', 'K1213', 'K1214', 'K1218'], 'The published bounds of a leg and the code of the reason for a level outside them (SOG-0770, SOG-0779)'),
    ('tools/route_engine/procedures.py', ['I', 'K106', 'K366', 'K502', 'K668', 'K1322', 'K1324'], 'The SID and STAR read by the route engine; a constraint that cannot be read makes the procedure incomplete'),
    ('frame/aerodb/chart_pages.js', ['K1677', 'K1576', 'K1577', 'K2285'], 'SOG-0917 lot 2: circuitText, the circuit written in an AD 4 sheet, revalidated by the page.'),
    ('frame/aerodb/aerodb.js', ['K2208'], 'status().outdated: the publication of the cycle in force is missing (most recent published cycle over all the zones older than the cycle in force); null when unknown'),
    ('frame/aerodb/airac.js', ['K2208'], 'AeroAirac.outdated: the one rule of the frame for « the publication of the cycle in force is missing »'),
    ('frame/aerodb/aerodb.js', ['K1677'], 'SOG-0917 lot 2: AeroDB.circuitText.'),
    ('frame/aerodb/heli_block.js', ['K2397', 'K2398'], 'The block « code of a heliport » of the sheet (the sentence, the link of the publisher\'s page, « Prendre le fichier téléchargé » through the job helistations/import; four states; nothing drawn once there is a code).'),
    ('frame/aerodb/aerodb.js', ['K2397'], 'AeroDB.heliportBlock / heliportTake: the block of the sheet and the take of the list by the launcher.'),
    ('frame/aerodb/aerodb.js', ['K2396'], 'AeroDB.heliportCode: the code of a heliport of the base that has none, from the SIA list, by name under four conditions.'),
    ('tools/check_reader.py', ['K1679', 'K1680', 'K1681', 'K1682'], 'The guard of the readers played by a command (the module of an author is an untrusted document).'),
    ('tests/v3/cases/aip_check_reader.py', ['K1679', 'K1680', 'K1681', 'K1682'], 'The guard of the readers played by a command.'),
    ('tools/bhansa_facts.py', ['K1674', 'K1675', 'K1676', 'K1677', 'K1678'], 'AD 4 Bosnia and Herzegovina: the file of the circuit facts.'),
    ('tools/bhansa_ad.py', ['K1670', 'K1671', 'K1672', 'K1673', 'K1674', 'K1675', 'K1676', 'K1677'], 'AD 4 Bosnia and Herzegovina: the reader of the traffic circuit in prose.'),
    ('tests/v3/cases/aip_bhansa.py', ['K1670', 'K1671', 'K1672', 'K1673', 'K1674', 'K1675', 'K1676', 'K1677'], 'AD 4 Bosnia and Herzegovina: the reader of the traffic circuit in prose.'),
    ('tools/route_engine/level_rule.py', ['I', 'K1642'], 'SOG-0908 b: the series of levels of the direct track (parity), no search'),
    ('tools/route_engine/plan.py', ['I', 'K1642', 'K1993', 'K1997', 'K2029', 'K2091', 'K2092'], 'SOG-0908 b: route/compute action parity, the closed request'),
    ('tools/route_engine/clock.py', ['K2082', 'K2083', 'K2084', 'K2085'], 'The clock of a route computation: the instant of the flight, and the window of its result told by every site and every cache'),
    ('tools/route_engine/results_cache.py', ['K266', 'K2083', 'K2085'], 'The results cache of the route computation: a result is served only inside its window, never across a base, a cycle or midnight'),
    ('tools/route_engine/', ['K2084'], 'Every read of the date or the hour in the route engine goes through its clock; every cache kept in memory is listed'),
    ('tools/route_engine/collector.py', ['K1993'], 'The cycle collector paused during a route computation, its pass made after the answer when the engine is idle'),
    ('tools/regen/stats.py', ['I', 'K87', 'K1643'], 'SOG-0894: the verbs stats/output and stats/landings'),
    ('tools/route_engine/view.py', ['I', 'K1644', 'K499', 'K504', 'K2083', 'K2091'], 'SOG-0915: the faulty state of the screen (violated_ids, violated_n, budget_out)'),
    ('tools/route_engine/fra.py', ['I', 'K360', 'K373', 'K670', 'K1949', 'K1994', 'K1995', 'K2029'], 'The free-route graph: Python, and the Rust core that gives the same graph (two engines)'),
    ('tools/route_engine/rust_core.py', ['K1990', 'K1992', 'K1995', 'K2020', 'K2029'], 'The two route engines: the Rust core runs the alternate routes when compiled, Python the reference and the fallback'),
    ('tools/route_engine/rad_flight.py', ['K303', 'K305', 'K317', 'K332', 'K334', 'K335', 'K347', 'K366', 'K371', 'K374', 'K377', 'K379', 'K391', 'K488', 'K489', 'K490', 'K491', 'K492', 'K493', 'K498', 'K530', 'K676', 'K1018', 'K1019', 'K1020', 'K1021', 'K1022', 'K1023', 'K1025', 'K1948', 'K1996'], 'The RAD conditions of a flight: analysed once per text, judged for each route (the same verdicts)'),
    ('tools/route_engine/planning.py', ['I', 'K1993'], 'The cost of an edge: read once per request for a whole graph, the same numbers'),
    ('tools/route_core/', ['K1990', 'K1991', 'K1995', 'K2020'], 'The Rust core of the route engine: its answers equal the Python engine on invented data'),
    ('tools/regen/route.py', ['I', 'K1642', 'K1997', 'K266', 'K2083'], 'SOG-0908 b: route/compute accepts the closed parity form and answers it without a search'),
    ('tools/route_engine/engine.py', ['I', 'K106', 'K366', 'K502', 'K668', 'K1322', 'K1324', 'K1326', 'K1993', 'K1997', 'K2090', 'K2091', 'K2092', 'K2093', 'K2094', 'K2095'], 'The route engine: the position of a point is judged by its bounds'),
    ('tools/route_engine/graph_build.py', ['I', 'K106', 'K366', 'K502', 'K668', 'K1322', 'K1324', 'K1326', 'K1993', 'K1994', 'K1997'], 'The graph of a request (Nav.routing_graph): the network at the level, free route, procedures, connectors, costs, RAD bands'),
    ('tools/route_engine/flight_profile.py', ['K1213', 'K1214', 'K1218', 'K1326'], 'The reason for a level outside the bounds of a leg (SOG-0779), the aerodrome elevation (SOG-0805)'),
    ('tools/route_engine/recovery.py', ['I', 'K106', 'K366', 'K502', 'K668', 'K1326'], 'The recovery proposals and the connection gaps of a refused route'),
    ('tools/route_engine/findings.py', ['I', 'K106', 'K366', 'K502', 'K668', 'K1213', 'K1214', 'K1313', 'K1314'], 'The codes and values of the findings of the route check (SOG-0788)'),
    ('tools/route_engine/leg_alerts.py', ['I', 'K106', 'K366', 'K1028', 'K1213', 'K1214'], 'The code and values of a reason on the leg that carries it (SOG-0787)'),
    ('tools/route_engine/base_stamp.py', ['K1216', 'K1217', 'K1026', 'K1028'], 'The stamp of the base in the answer of the engine (SOG-0778)'),
    ('tools/route_engine/directions.py', ['K717', 'K718', 'K687', 'K724', 'I'], 'Validation of the direction metadata of a segment (the engine does not read it yet)'),
    ('docs/**', ['I'], 'documents only'),
    ('**/*.md', ['I'], 'documents only'),
    ('frame/help/recette.js', HELP + ['A147', 'A148', 'A153', 'A154', 'A445', 'A446', 'A447', 'A448', 'A449', 'A450', 'A451', 'A452', 'A211', 'A212'], 'the Recette screen: answers and verdicts are written by the launcher or leave through the data repository, or a notification says they did not'),
    ('frame/lib/recette_verdicts.js', HELP + ['A147', 'A148', 'A153', 'A154', 'A445', 'A446', 'A447', 'A448', 'A449', 'A450', 'A451', 'A452', 'A211', 'A212'], 'the rules of the verdicts and answers of the data repository (the adapter and the Recette screen)'),
    ('frame/help/signaler.js', HELP + ['A179', 'A181', 'A196', 'A197', 'A200', 'A419', 'A453'], 'the Signaler screen: the captures of the workstation and the photos of a pilot'),
    ('frame/help/**', HELP, 'manuals of the frame'),
    ('apps/aide/**', HELP, 'online help bundle'),
    ('modules/*/help/**', HELP, 'manuals of a module'),
    ('frame/lib/sheet.js', SHEET, 'sheet primitive: the two fixed modules'),
    ('frame/design/primitives.css', SHEET, 'sheet and overlay primitives'),
    ('frame/lib/test/weather_store.html', ['A25', 'I'], 'weather layer bench'),
    ('frame/lib/weather_store.js', ['A25', 'A8', 'D', 'E', 'F', 'I'], 'weather layer: its bench, the Status line, its readers, the map cut among them'),
    ('frame/lib/launcher_note.js', ['A132', 'A133', 'A428', 'K2075', 'I'], 'the launcher note and its waiting gestures (ctx.needLauncher, ctx.sayLauncher)'),
    ('frame/settings/kit.js', ['K2329'], 'alpha 7: faultLine, the sentence of a launcher code on the Settings screens'),
    ('frame/settings/devices.js', ['K2329'], 'alpha 7: the refusals of the devices screen are said by their code'),
    ('frame/lib/fault_text.js', ['K2328', 'K2329', 'I'], 'alpha 7: the sentence of a launcher fault code, said by the screen with its action, four languages; the launcher\'s English sentences on no screen'),
    ('frame/lib/net_feeds.js', ['K2345', 'K2346', 'K2347', 'A391', 'A434', 'A507', 'A508', 'A509', 'A510', 'I'], 'the ONE reader of the IVAO and VATSIM feeds: the copy for the publisher\'s period, zero request on a hidden page, a growing gap after a failure (position, controller watch, ATIS)'),
    ('frame/lib/atc_watch.js', ['K2346', 'A507', 'A508', 'A509', 'A510', 'I'], 'the controller watch reads the feeds through the shared reader'),
    ('frame/lib/routing.js', ['F', 'I'], "airway path finding: fuel's Auto button"),
    ('frame/lib/test/routing.html', ['F'], 'routing bench'),
    ('frame/lib/test/current_flight.html', ['D', 'I'], 'the flight in time: bench (D38)'),
    ('frame/lib/procedures.js', ['F', 'D', 'I'], "procedure rules shared by fuel's lists and the Map's choose mode"),
    ('frame/lib/test/procedures.html', ['F', 'I'], 'procedure rules bench (F32)'),
    ('frame/lib/test/route_text.html', ['F'], 'route text bench (F69)'),
    ('frame/lib/adnames.js', ['F', 'D', 'I'], 'the aerodrome name next to its code, shared by fuel and the Map (V3 § 10.27)'),
    ('frame/lib/test/adnames.html', ['F'], 'aerodrome names bench (F71)'),
    ('frame/lib/wind.js', ['F', 'D', 'I'], 'wind components on a runway, shared by fuel and the Map (V3 § 10.30)'),
    ('frame/lib/test/wind.html', ['F', 'I'], 'wind components bench (F62)'),
    ('frame/lib/test/time.html', ['F', 'I'], 'time formats bench (F39)'),
    ('frame/lib/fms.js', ['F', 'I'], "flight plan writers for the simulators (X-Plane .fms, MSFS .pln): fuel's export buttons"),
    ('frame/lib/test/fms.html', ['F', 'I'], 'flight plan writers bench (F60)'),
    ('frame/lib/test/launcher.html', ['A29', 'I'], 'launcher client bench'),
    ('frame/lib/cycle_line.js', FRAME_ALL, 'the end-of-cycle lines of the status block (moved out of frame/app.js, no change of behaviour)'),
    ('frame/lib/entry_level.js', FRAME_ALL + ['K2301'], 'the level of a menu entry: the module that shows several views at several levels (Données: « » at 3, planches at 2) gives meta.levels.views'),
    ('docs/tutorial/installation.*', ['A619', 'K2322'], 'The Windows installation tutorial in four languages: the steps and the pictures, and every phrase it quotes is a text of the app, of the launcher or a named word of Windows'),
    ('frame/lib/device_reset_view.js', ['K2317', 'K2331'], 'Reset this device: the window (what leaves, what stays, the refusals, the start on Cancel, a real gesture only)'),
    ('frame/lib/device_reset.js', ['K2314', 'K2315', 'K2316', 'K2331'], 'Reset this device: the registry of what the suite writes (keys, databases, caches, service worker), the origin class and the order of the gesture'),
    ('frame/lib/home_field.js', FRAME_ALL + ['K2303', 'K2308', 'K2311', 'K2312', 'K2313'], 'Home airfield: the common aerodrome field, kept with the identity; a verified aerodrome adds its country, an unverified one only offers it'),
    ('frame/lib/lang_pref.js', FRAME_ALL + ['K2304', 'K2305'], 'The language of the screen chosen on the device: one function for Settings and the first-start tutorial'),
    ('frame/help/tutorial_start.js', FRAME_ALL + ['K2304', 'K2305', 'K2306', 'K2307', 'K2308', 'K2311', 'K2324'], 'The first-start tutorial: three cards, Skip always there, never twice, the card rank survives the language reload'),
    ('frame/lib/level_block.js', FRAME_ALL + ['K2302', 'K2312'], 'the Level block: one control, three lines, the chosen one open (Settings and the first-start tutorial)'),
    ('frame/lib/first_start.js', FRAME_ALL + ['K2134', 'K2324'], 'first start of a device (alpha 7): a NEW device starts at the Discovery level and carries device/tutorial.json; a used one keeps its level, written once'),
    ('frame/lib/theme.js', ['A409', 'I'], 'the theme of the frame, resolved once (SOG-0720): design, tone, auto, and the event when it changes'),
    ('frame/lib/busy.js', ['A404', 'A29', 'K1751', 'K2133', 'I'], 'the station is busy (SOG-0658): the sentence of a refusal and the request that waits'),
    ('frame/store/test/publish.html', ['A30', 'I'], 'publication bench'),
    ('frame/store/test/revalidate.html', ['A33', 'I'], 'revalidate bench'),
    ('frame/lib/mission.js', ['N', 'I'], 'the V2 missions read as they are, and the flight a mission gives (modules/missions)'),
    ('frame/lib/mission_events.js', ['A403', 'N', 'I'], 'the events of a mission (SOG-0620): the pure reader, planned minutes, dependents, real times, what the pilot sees'),
    ('frame/lib/test/mission.html', ['N', 'I'], 'missions bench (N1)'),
    ('frame/lib/sortlist.js', ['A311', 'A312', 'I'], 'the common sortable list block (SOG-0498): its bench and its demonstration; no module imports it yet'),
    ('frame/lib/test/sortlist*.html', ['A311', 'A312'], 'sortable list bench and demonstration (SOG-0498)'),
    ('frame/lib/test/**', ['C', 'I'], 'sheet bench'),
    ('modules/missions/brief_map.js', ['N313', 'N111', 'N9', 'N308', 'I65'], 'SOG-0457: « Théâtre », the map of the mission in the Brief (the draw, the Registry, an address)'),
    ('modules/missions/mission_map.js', ['N111', 'N110', 'N313'], 'SOG-0456 / SOG-0457: the block of the map in read only, its round « Recentrer » on the map'),
    ('modules/missions/**', ['N', 'I'] + TITLED, 'the Missions module: list, choose, draw, prepare the flight in Fuel'),
    ('modules/aircraft/**', ['M', 'I'] + TITLED, 'the aircraft module of Maintenance: fleet, sheets, registry (V3 § 10.34 A2)'),
    ('modules/hello/**', ['A34', 'I'], 'the example module (ctx.consume)'),
    ('frame/app.js', FRAME_ALL + ['L', 'M', 'K2075', 'K2135', 'K2136', 'K2137', 'K2138', 'K2139', 'K2300', 'K2346', 'K2347', 'K2349', 'A178', 'A266', 'K1743'], 'the frame reaches every screen (and registers the Données and Appareils modules)'),
    ('frame/store/transport_gitlab.js', ['K2335'], 'the api of a GitLab instance: a plain host, never an « @ »'),
    ('frame/store/transport_github.js', ['K2335'], 'the settings cleaner keeps the same closed host form for a GitLab api'),
    ('frame/app.js', ['K2338', 'A41', 'A44'], 'the return of the IVAO sign-in follows a request made from this tab'),
    ('frame/sw.js', ['K2336'], 'the precache keeps only addresses of its own origin and scope'),
    ('frame/lib/launcher.js', ['K2337'], 'a coded refusal never carries the launcher text to the screens; an uncoded one is bounded'),
    ('frame/frame.css', FRAME_ALL + ['K2071', 'K2321'], 'the frame reaches every screen; K2321: the invisible touch zone of a text link (f-tap); K2071: the help on a phone (no « # » after the titles, the back link on one line)'),
    ('frame/index.html', FRAME_ALL, 'the frame reaches every screen'),
    ('frame/lib/jobs_pill.js', ['K1753', 'K2077', 'K2079', 'K2131'], 'the pill of the jobs of the launcher and the notes of their end (the aside note, the failure with its number)'),
    ('frame/frame.css', ['K2332'], 'a job that runs on a phone is only its line of progress, 4 px under the header, no text, no touch: no move of the view, no button covered (§ 3.14)'),
    ('frame/app.js', ['K2089', 'K2332'], 'the header line takes the pill of a job before the band under the header reads whether it is shown: no band, no jump of the view'),
    ('frame/lib/jobs_pill.js', ['K2089'], 'a job that starts at the Discovery level, device alone: the line or the band, never both one after the other'),
    ('frame/lib/jobs_view.js', ['K1753', 'K2079', 'K2131', 'K2132', 'K2210', 'A607', 'A143'], 'the revalidated list of the jobs of the launcher: the pill, the end notes, the questions that stay silent'),
    ('frame/lib/*.js', FRAME_ALL + ['L'], 'frame library (dom.js and time.js are used by the Données module)'),
    ('frame/design/**', ['A', 'H', 'I', 'B2', 'B9'], 'designs and chrome (button look)'),
    ('frame/settings/**', ['K2318', 'K2317', 'A8', 'A12', 'A19', 'A20', 'D5', 'K2309', 'K2311', 'I'], 'settings screen, its Status block and the keys of the device; aerodb warning on maps'),
    ('frame/store/**', ['A12', 'A15', 'A19', 'A30', 'A33', 'I'], 'data layer: settings, access states, keys of the device'),
    ('frame/aerodb/**', ['A12', 'A20', 'D5', 'K', 'I'], 'settings screen; aerodb warning on maps; the aerodb benches; the Sources screen'),
    ('tests/v3/cases/aerodb.py', ['K'], 'the aerodb cases'),
    ('tests/v3/cases/maps_recode.py', ['D'], 'the map cases added with the recode'),
    ('tests/v3/fixtures/missions/**', ['D33', 'D38', 'J6'], 'the synthetic mission of the map tests'),
    ('modules/maps/lib/map_base.js', ['D', 'E', 'B', 'I'], 'shared map base: both map modules'),
    ('modules/maps/texts.js', ['D', 'B', 'C', 'I', 'K1325', 'K1678'], 'the texts of the Map; a line of gain names one of its layers'),
    ('modules/maps/layers.js', ['D', 'B', 'C', 'I', 'K1325'], 'the layers of the Map; a line of gain says where its airspaces are filed'),
    ('modules/maps/render_airspace.js', ['D', 'B', 'C', 'I', 'K1325'], 'the airspaces of the Map; a line of gain says in which layer they are filed'),
    ('modules/maps/lib/aero_symbols.js', ['D', 'B', 'C', 'I', 'K1325'], 'the layer families of the Map; a line of gain says in which one its airspaces are'),
    ('modules/maps/**', ['D', 'B', 'C', 'I'], 'the map module and the primitives it uses'),
    ('modules/atmosphere/**', ['E', 'B', 'C', 'I'], 'the atmosphere module and the primitives it uses'),
    ('modules/fuel/**', ['F', 'I', 'A7'] + TITLED, 'fuel (in the Preparer group: the popover)'),
    ('modules/data/hatch.js', ['L251', 'L', 'I'], 'the fixed pitch of the hatches of the map of the countries (SOG-0842)'),
    ('tests/v3/cases/data_hatch.py', ['L251'], 'SOG-0842: the case of the hatches'),
    ('modules/data/vatsim.js', ['K1637', 'K1638', 'K1639', 'K1640', 'L', 'I'], "SOG-0914: the line « Zones VATSIM » of the base panel, its read and its gesture"),
    ('modules/data/chart_cache.js', ['K1627', 'L', 'I'], "SOG-0903: the line « Cartes gardées par le lanceur » of the Procédures panel (the space, the ceiling, « Vider… »)"),
    ('modules/data/charts.js', ['K1562', 'K1563', 'K1564', 'K1547', 'K1800', 'K1988', 'K2212', 'L', 'I'], "SOG-0843: the line « Cartes du poste » of the Procédures panel, its read and its gesture"),
    ('modules/data/zonemap.js', ['K1564', 'L23', 'L', 'I'], "the map of the States of the Données module, its points and their line (SOG-0843: « · cartes pas encore lues »)"),
    ('modules/data/panels.js', ['K1811', 'K1812', 'K1813', 'L', 'I'], 'SOG-0929 c, d, e: the busy sentence once in the base panel, the head of an empty base names the operation, the folded lines follow the redraw of the panels'),
    ('modules/data/publish.js', ['K1814', 'K1815', 'L', 'I'], 'SOG-0929: no repository (no button, one grey line, the link), the cause of an unread state is the frame\'s'),
    ('modules/data/model_publish.js', ['K1814', 'L', 'I'], 'SOG-0929: the reason « no-repo » of the Publier button'),
    ('modules/data/chain.js', ['K1814', 'L', 'I'], 'SOG-0929: the end of the chain says the same words as the card (no repository is not a failure)'),
    ('modules/data/state.js', ['K1814', 'L', 'I'], 'SOG-0929: the state of the launcher said by the frame (launcherState, withSaid)'),
    ('modules/data/upload.js', ['K1814', 'L', 'I'], 'SOG-0929: the upload sentence of a launcher with no answer is the frame\'s'),
    ('modules/data/follow.js', ['K1814', 'L', 'I'], 'SOG-0929: a start with no answer says the frame\'s sentence'),
    ('modules/data/hydro.js', ['K1814', 'L', 'I'], 'SOG-0929: a start or an upload with no answer says the frame\'s sentence'),
    ('modules/data/route.js', ['K1814', 'L', 'I'], 'SOG-0929: a start with no answer says the frame\'s sentence'),
    ('modules/data/world.js', ['K1814', 'L', 'I'], 'SOG-0929: a start with no answer says the frame\'s sentence'),
    ('modules/data/model_results.js', ['K1814', 'L', 'I'], 'SOG-0929: a refusal carries the frame\'s sentence (said)'),
    ('modules/data/todo.js', ['K1811', 'L', 'I'], 'SOG-0929 c: the lines of « À faire ce mois-ci » do not repeat the busy sentence the head of the base already says'),
    ('modules/data/busy.js', ['K1811', 'K1812', 'L', 'I'], 'SOG-0929 c, d: the sentences of the postponed readings (deferredText)'),
    ('modules/data/scope.js', ['K1812', 'L', 'I'], 'SOG-0929 d: the line of the title says when the reading of the state of the post is postponed'),
    ('modules/data/countries.js', ['K1812', 'L', 'I'], 'SOG-0929 d: the line of Downloads on a sheet says when its reading is postponed'),
    ('modules/data/screen.js', ['K1813', 'L', 'I'], 'SOG-0929 e: the folded line of a set says « en cours » while its operation runs'),
    ('modules/data/chain.js', ['K1813', 'L', 'I'], 'SOG-0929 e: setRunning, the operation that holds a set'),
    ('modules/data/**', ['L', 'I'], 'the Données module (read-only screen) and its model'),
    ('modules/flightlog/**', ['G', 'I', 'A8', 'A9'] + TITLED, 'flightlog (the Status block and the gear read its pending file)'),
    ('modules/report/**', ['G', 'I', 'A8', 'A9'] + TITLED, 'report (the Status block hands over to it)'),
    ('tools/proc_sia.py', ['K', 'I', 'K1430'], 'the SIA eAIP procedures reader (France) and its aerodb cases'),
    ('tools/proc_it_es.py', ['K', 'I'], 'the Italian and Spanish page readers (cut out of proc_layouts) and their aerodb cases'),
    ('tools/proc_layouts.py', ['K', 'I'], 'the foreign page layouts (one ordered list) and their aerodb cases'),
    ('tools/proc_records.py', ['K', 'I'], 'lines to records, the common pass of every reader, and its aerodb cases'),
    ('tools/proc_pdf.py', ['K', 'I'], 'PDF reading shared by the readers and its aerodb cases'),
    ('tools/proc_fr_iac.py', ['K', 'I'], 'the French IAC ILS / LOC final reader (SIA) and its aerodb cases'),
    ('tools/proc_iac_positions.py', ['K', 'I'], 'the positioned text of the IAC pages (DME / threshold columns, IF / FAF labels) and its aerodb cases'),
    ('tools/proc_iac_levels.py', ['K', 'I'], 'the IF levels of the IAC pages and its aerodb cases'),
    ('tools/pdf_rows_child.py', ['K', 'I'], 'the bounded child process of the PDF reading and its aerodb cases'),
    ('tools/proc_inventory.py', ['K', 'I'], 'the read-only census of the local charts and stored procedure documents and its aerodb cases'),
    ('tools/proc_readers.py', ['K', 'I'], 'the register of the procedure readers (layout, State, source, licence of the source, test pages), read by the launcher, and its aerodb cases'),
    ('tools/proc_ie_public.py', ['K', 'I'], 'the public acquisition of the Irish chart inputs and its aerodb cases'),
    ('tools/ground_geo.py', ['K', 'I'], 'the SWEREF 99 TM and GeoPDF registration of the surface charts and their aerodb cases'),
    ('tools/ground_pdf.py', ['K', 'I'], 'the native surface-chart candidates and their aerodb cases'),
    ('tools/ground_positions.py', ['K', 'I'], 'the printed stand and holding coordinates of the surface charts and their aerodb cases'),
    ('tools/aip_ground_names.py', ['K', 'I'], 'the named ground facts of the AD 2.8 pages and their aerodb cases'),
    ('tools/chart_catalogue.py', ['K', 'I'], 'the catalogue of the visual and surface charts and its aerodb cases'),
    ('tools/helistations.py', ['K1607'], 'SOG-0844: the reader of the SIA list of heliports (a PDF read in the bounded child) and the derived file of ALL the heliports (version 2, each with its closed `hospital` fact)'),
    ('tools/aero_charts.py', ['K2185', 'K2186', 'K2187'], 'The analysis of the file of pages is kept by the fingerprint of its content (one document, dropped by the writer)'),
    ('tools/aero_charts.py', ['K1809', 'K2285'], 'SOG-0903: NATIVE_READ_PAGES = 40, the pages whose geometry and native calage are read'),
    ('tools/pdf_geo_child.py', ['K1809'], 'SOG-0903: the child reads the first forty pages of a PDF'),
    ('tools/aero_chart_local.py', ['K1809'], 'SOG-0903: the keys of the boxes and of the native calages of the file of local sources go from 1..3 to 1..40'),
    ('tools/pdf_pool.py', ['K1807'], 'SOG-0929 lot 4: the point of resume asked for every few answers'),
    ('tools/pdf_pool.py', ['K1774', 'K1775'], 'SOG-0903 lot 4: the pool of the readings of PDFs, bounded children, writes serialised, a stop that tells the running ones'),
    ('tools/regen/base_charts.py', ['K1807'], 'SOG-0929 lot 4: the shield of the job and the points of resume given to the builder'),
    ('tools/regen/base_charts.py', ['K1776'], 'SOG-0903 lot 4: the progress of the readings of charts, rank of the kind read from one closed list, the count that never goes down'),
    ('frame/aerodb/chart_pages.js', ['K2218'], 'acceptLocal carries the `failed` field of the launcher when well formed and ignores it otherwise, never refusing the answer'),
    ('frame/aerodb/registry.js', ['K2296'], 'the example sheets shipped with the suite (demo_sheets.json): read only, the pilot\'s sheet of the same type wins, put refused, copyExample'),
    ('frame/aerodb/aircraft.js', ['K2294', 'K2265'], 'the codes shipped with the suite (AircraftDB/aircraft_types.txt) are proposed at the « type » rank when the base of types has no record of them'),
    ('frame/aerodb/aerodb.js', ['K2219'], 'natEnsure without force posts why screen-open with auto: the automatic NAT update says its cause'),
    ('frame/aerodb/chart_pages.js', ['K1777', 'K1779'], 'SOG-0903 lot 4: the fourth cause of a chart not served yet, reading, from the state of the charts of the workstation and whether the reading runs'),
    ('tools/charts_verdict.py', ['K1778'], 'SOG-0903 lot B1: the verdicts of the owner on the charts, strict arguments, a known card, a bounded atomic file, undo, the Map follows'),
    ('modules/aircraft/registry_read.js', ['K1806'], 'SOG-0341 lot 5a: the phone reads the table « model of the register → candidate ICAO codes » like the register (same checks as the launcher at write)'),
    ('tools/registry_models.py', ['K1805'], 'SOG-0341 lot 5a: the table « model of the register → candidate ICAO codes » (the written rule, k-anonymity before writing, rebuilt at write and at read, the verb aircraft/registry gives `codes`)'),
    ('tools/charts_delivery.py', ['K1803'], 'SOG-0903 lot B2 (a): the verdicts delivered with the suite (untrusted file, same PDF only, the owner wins, notApplied) and the export of the owner\'s own (complete, atomic, only with a git folder, withdrawals)'),
    ('frame/aerodb/chart_pages.js', ['K1804'], 'SOG-0903 lot B2 (a): AeroDB.chartDeliveryPlan / chartDeliver / chartWithdraw / chartWithdrawUndo, the answers revalidated, the six gestures in the API'),
    ('tools/charts_queue.py', ['K1808', 'K2285'], 'SOG-0903: a page with no calage carries the box of its whole page where its geometry was read; a calage without a frame is no pending card'),
    ('frame/aerodb/chart_pages.js', ['K1773', 'K1808'], 'SOG-0903: the box of a page with no calage (uncalibrated or no-grid card) is accepted by the page; a malformed card of the queue is dropped and counted (cardsDropped), the structure refuses it all'),
    ('tools/charts_queue.py', ['K1816'], 'SOG-0903: the fifth cause, `no-auto`, of a page with no calage of a kind with no automatic reader'),
    ('tools/aero_chart_local.py', ['K1816', 'K2285'], 'SOG-0903: AUTO_KINDS / NO_AUTO_KINDS, the kinds with and without an automatic calage'),
    ('frame/aerodb/chart_pages.js', ['K1816'], 'SOG-0903: `no-auto` accepted on an uncalibrated card only'),
    ('tools/charts_queue.py', ['K1772', 'K1803'], 'SOG-0903 lot 2 (lot A): the queue of the charts to check, base/charts { action: queue }, read only, closed fields, no path or file name'),
    ('frame/aerodb/chart_pages.js', ['K1773'], 'SOG-0903 lot 2 (lot A): AeroDB.chartQueue, the answer of the queue revalidated field by field and the airfields joined by the base'),
    ('frame/aerodb/chart_pages.js', ['K2086'], 'Optimisation (21 Dec 2026): the aerodromes of the queue in ONE reading of the light index of the launcher, the codes it cannot settle asked one by one'),
    ('frame/aerodb/launcher_index.js', ['K2086', 'K1942'], 'airfields(codes, published, pickCycle): the rule of rowsFor for many codes at once; a code in two zones, of another cycle or absent is left out'),
    ('frame/aerodb/aerodb.js', ['K2086'], 'chartQueue hands the queue the index of the launcher (aeroIx) and the cycle rule of the page'),
    ('tools/chart_keep.py', ['K1709', 'K1801'], 'SOG-0903 lot 2: a chart of the catalogue kept for reading and calage, and the background queue of its build'),
    ('tools/chart_cache.py', ['K1620', 'K1621', 'K1709'], "SOG-0903 lot 1: the launcher's cache of charts (closed table of hosts and path forms, one fetch at a time, ceiling, eviction, purge, GET that only serves, POST { url })"),
    ('tools/regen/chartcache.py', ['K1620', 'K1621', 'K1461'], 'SOG-0903 lot 1: the verbs base/chartcache (status, limit, purge) and base/space (the size of data/local and of the kept charts; read only, parallel)'),
    ('tools/regen/helistations.py', ['K1607'], 'SOG-0844: the launcher verb helistations/import (the document taken from Downloads by its name, plan, take, one commit, the same bytes again: nothing)'),
    ('frame/aerodb/perimeter.js', ['K1619', 'K1622', 'K1635'], 'SOG-0381 lot 1: the perimeter of an aerodrome (CTR / TMA by geometry and family) and the FIR of a French centre'),
    ('frame/aerodb/heli.js', ['K1608', 'K2396'], 'SOG-0844: the cleaning of data/helistations/fr.json (every row, version 2) and its link with the base (hospital rows by code; the code of a heliport without one by name under four conditions)'),
    ('tools/chart_native_measure.py', ['K1606'], 'SOG-0852: the measure of the native calage in a real eAIP package (counts by kind, a path given by the user, nothing kept)'),
    ('tools/aero_charts.py', ['K1807'], 'SOG-0929 lot 4: the writes of the end of the pass under the shield, the points of resume of a long reading'),
    ('tools/aero_charts.py', ['K1440', 'K1441', 'K1442', 'K1443', 'K1444', 'K1445', 'K1446', 'K1447', 'K1448', 'K1542', 'K1543', 'K1544', 'K1549', 'K1554', 'K1556', 'K1574', 'K1575', 'K1576', 'K1577', 'K1583'], 'The per-page chart file of the Map (data/local/charts/pages.json): the validation, the builder, the reader (the verbs call it; the native calage comes in through a reader argument; the procedures are not linked)'),
    ('tools/aero_traces.py', ['K2183'], 'The width of the stroke of a track, read once in the reader of the suite, is served with the tracks of a page (the bound of the twin of the VACH)'),
    ('tools/aero_traces.py', ['K1609'], 'SOG-0889 (a): the reviewed traces of the VAC of the author in a side file of the chart file (closed kinds, as published, the hand read, bounds, bound to the hash of the VAC) and their read'),
    ('tools/aero_chart_native.py', ['K1451', 'K1452', 'K1453', 'K1554'], 'The native calage of the originals for the per-page chart file: the hashed owned copy, pdf_guard, the revalidation of the child answer'),
    ('tools/pdf_geo_child.py', ['K1451', 'K1453', 'K1583'], 'The bounded child that reads the /VP viewports of the first three pages of a chart PDF (launched by pdf_guard only)'),
    ('frame/aerodb/chart_pages.js', ['K1727'], 'SOG-0843: the cause of an absent calage, the state of a calage, the chart of a record or of a chart-only row'),
    ('tools/aero_chart_local.py', ['K1802', 'K1801', 'K1731', 'K1727', 'K1729', 'K1709', 'K1542', 'K1543', 'K1544', 'K1545', 'K1546', 'K1549', 'K1552', 'K1554', 'K1557', 'K1574', 'K1575', 'K1576', 'K1577', 'K1578', 'K1583', 'K1582', 'K1584', 'K1557', 'K1561'], 'The charts already on the workstation (data/local/eaip, data/local/vac, the most recent cycle not later than the one in force) as originals of the per-page chart file: published title and kind, the hashed list of the local sources, the automatic calage of the VACs'),
    ('tools/vatspy.py', ['K1630', 'K1631', 'K1632', 'K1633', 'K1634', 'K1636'], "SOG-0914: the VATSIM zone files of the VATSpy Data Project, read at build time (closed table, bounds, pinned SHA, derivative with its notice)"),
    ('tools/regen/vatspy.py', ['K1634', 'K1636'], "SOG-0914: the verb base/vatspy"),
    ('tools/eaip_fr_package.py', ['K1801', 'K1729', 'K1537', 'K1539', 'K1546', 'K1552', 'K1553', 'K1615', 'K1623', 'K1625', 'K1626', 'K1697'], 'The SIA eAIP package left in Downloads (France): recognised by its form, taken into the cycle cache for the procedure readers (take) and for the chart file (take_charts)'),
    ('frame/aerodb/chart_pages.js', ['K1705'], 'SOG-0855: the preferred hand of a circuit, served only when the reader gives it'),
    ('frame/lib/kept_charts.js', ['K2062', 'K2060', 'K2061', 'K2063', 'K2064', 'K2078', 'K2285', 'K2310', 'K2319', 'K2320'], 'SOG-0843: the state, the cause and the gesture of a chart kept on this computer (the four closed causes of chartsLocal().unread, the cause of a chart read with no calage), one function in four languages, read by Maintenance › Cartes'),
    ('frame/lib/pdf_cause.js', ['K1706', 'D417', 'K2078', 'K2062'], 'SOG-0843: the cause of an unready PDF reading and the gesture that lifts it, one function in four languages, read by the Map and the source atlas'),
    ('tools/pdf_guard.py', ['K1706'], 'SOG-0843: cause_of, the closed code of a PDF reading that is not ready (pdf/status cause)'),
    ('tools/source_atlas.py', ['K1706'], 'SOG-0843: a refused preview gives a closed code, never the text of a child'),
    ('frame/aerodb/chart_pages.js', ['K1704'], 'AeroDB.pdfReady: the reading of the PDF of this launcher (pdf/status, read-only), said on the Map only when the launcher says it'),
    ('frame/aerodb/sources.js', ['K2165'], 'The sites contacted without a gesture, told to the pilot in four languages from the same closed list as the launcher'),
    ('modules/maps/circuits.js', ['K2181', 'K2182'], 'A track found is drawn by the nature AeroDB serves: a circuit thick under the circuits box, an itinerary thin under the points box, a nature not told never thick'),
    ('frame/aerodb/chart_candidates.js', ['K2183'], 'The same itinerary read on the VAC and on the VACH is served once: the twin of the VACH (no hand, no runway, same extent under the bound of the recall) is not served'),
    ('frame/aerodb/chart_state.js', ['K2189'], 'approachSummary takes the list of chartOnly the caller has just read: one question to the charts per display'),
    ('frame/lib/pdf_cause.js', ['K2209'], 'REASON[`source-unreadable`]: the word of a reading that fails because a charts folder cannot be listed, four languages, no path'),
    ('tools/chart_keep.py', ['K2207'], 'The result of the kept reading carries `unreadPages`, the pages written `unreadable` by the job (absent when none)'),
    ('tools/chart_keep.py', ['K2209'], 'A folder of the charts that cannot be listed fails the reading with the closed word `source-unreadable` (no chart accused, no path)'),
    ('tools/chart_keep.py', ['K2207'], 'A PDF the native reader read and the automatic reader failed on is tried STRIKES times, then every page says `unreadable` (pages file, queue, page and screen words together); a reading too long or a missing library blames no chart'),
    ('tools/chart_keep.py', ['K2206'], 'A failed reading carries a closed reason written WITH the failure (first step that blocked, default `unreadable`), kept on the disk; an old failure with no reason is read once more; a reading too long, a vanished original, a pass that did not reach the PDF are no failure'),
    ('tools/charts_queue.py', ['K2201'], 'A page set aside or read with no calage keeps the box of its page, the closed cause `no-frame` for a page read with no frame'),
    ('tools/charts_verdict.py', ['K2201'], 'The card that answers a verdict carries the frames of the file of local sources, like the queue'),
    ('frame/aerodb/chart_pages.js', ['K2204'], 'The detail of the address of a chart is composed here: `chart: false` only on the fallback'),
    ('frame/aerodb/aerodb.js', ['K2203'], 'chartUrl in detail says `chart: false` when the address is the source page of the sheet and not a chart'),
    ('frame/aerodb/chart_candidates.js', ['K2202'], 'A track found without hand or runway on a page whose attribute is landing is of the circuit family'),
    ('frame/aerodb/chart_candidates.js', ['K2200', 'K2188'], 'A track goes with its drawing: one that lies in the frame of a plan or crosses it is placed by the calage of the plan (up to one smaller side beyond an edge), one entirely outside by the page, a doubtful one is not served, a plan with no calage serves none'),
    ('frame/aerodb/chart_candidates.js', ['K2180'], 'The nature of a track found (circuit, report_route, helicopter_route) is derived once from the signs of the reader: a circuit only on a positive sign, never every track'),
    ('tools/chart_commit.py', ['K2170', 'K2171', 'K2173', 'K2175', 'K2176', 'K2177'], 'The writer of the clicks and the whole pass write into the state of now under the one lock of the charts; the manifest of the local sources from the state of now, under the one lock of the charts'),
    ('tools/charts_verdict.py', ['K2179'], 'A gesture that writes a verdict takes the lock of the charts after its own; the end of the whole pass reads the words of the owner again under it'),
    ('tools/charts_tracks.py', ['K2179'], 'The tracks word goes through the same place as the verdicts'),
    ('tools/chart_lock.py', ['K2176'], 'A checkpoint of the whole pass gives way while a writer waits for the lock'),
    ('tools/aero_charts.py', ['K2175', 'K2177', 'K2178'], 'The end of the whole pass (its worst case measured at the bound of 50 000 charts) is merged into the state of now, under the lock of the charts (the click read during the pass is still there)'),
    ('tools/chart_lock.py', ['K2167', 'K2168', 'K2169'], 'The lock of the state of the charts: re-entrant, a safe file, let go by the system when the process dies'),
    ('tools/chart_keep.py', ['K2173', 'K2174'], 'The wait behind a `busy` of the lock is bounded (an hour); the critical section of the writer of the clicks is measured on 2 400 charts; a `busy` is only « not now » for the thread of the clicks'),
    ('tools/chart_keep.py', ['K2166'], 'The automatic read of a VAC contacts no site (no network module in the files of the job)'),
    ('tools/proc_sia.py', ['K2164'], 'The closed list of hosts of the reception of the SIA (SIA_HOSTS)'),
    ('modules/fuel/proc_read.js', ['K2481', 'K2485'], 'a reading refused by the site (4xx): the sentence with its code in place of the button, no retry, never the text of the site'),
    ('modules/fuel/procedures_texts.js', ['K2481', 'K2485'], 'the row site-refused of procReasons, in four languages'),
    ('frame/aerodb/proc_source.js', ['K2481', 'K22', 'K23', 'K89', 'K382', 'K1366', 'K110', 'K2162', 'K2163'], 'The source of a read of the procedures on request (the SIA eAIP, the UK package, EAD Basic or nothing) and the body of its request, moved out of aerodb.js'),
    ('frame/aerodb/held.js', ['K1713', 'K2430'], 'Positions in three states, the previous cycle held on the device, the state of the base'),
    ('modules/fuel/unread.js', ['K1713', 'F'], 'Route names without a position: unknown zone or base not read'),
    ('frame/aerodb/aerodb.js', ['K1713'], 'Three states of a position (found / absent / not read), the kept copy and the previous cycle served while the new one is read'),
    ('frame/store/frame_data.js', ['K1713'], 'read(kept, cached, awaited): the kept reference copy served at once, status().newer'),
    ('frame/lib/ad_field.js', ['K1713', 'A368'], 'The aerodrome field: « not checked » is not « unknown »'),
    ('frame/lib/aircraft_field.js', ['K2246', 'K2366', 'K2367', 'K2368', 'K2369', 'J1'], 'The common aircraft field (Fuel, « Nouvelle fiche »): fleet, sheets, types by code and name; no free code; « Aucun aéronef ne correspond. » and « Créer la fiche ZZZC », greyed at Discovery'),
    ('tools/report-vfr/vac_auto.py', ['K1712', 'K1543', 'K1574', 'K1583', 'I80'], "The suite's VAC reader (calage from the graduations, circuits), run in a bounded child"),
    ('tools/iac_graticule.py', ['K1730', 'K1731', 'K1727', 'K1583', 'I80', 'K2285'], 'SOG-0843: the calage of an approach chart by its graticule and the witness of the published points'),
    ('tools/pdf_iac_child.py', ['K1583', 'K1731', 'I80'], 'SOG-0843: the bounded child that reads the plan of an approach chart (graticule labels, waypoint symbols)'),
    ('tools/chart_points.py', ['K1731', 'K1583', 'K2285'], 'SOG-0843: the published points of an aerodrome and its position, read only and bounded'),
    ('tools/aero_chart_native.py', ['K2205'], 'A reading too long is counted native-timeout, apart from native-unreadable'),
    ('tools/aero_chart_local.py', ['K2205'], 'A reading too long is counted auto-timeout, apart from auto-unreadable'),
    ('tools/aero_charts.py', ['K2205'], 'native-timeout and auto-timeout are counted codes and count as unread charts'),
    ('tools/pdf_vac_child.py', ['K2202'], 'The attribute `sight` of a VAC page, read from the header of the page by a bounded whole-line comparison'),
    ('tools/aero_chart_local.py', ['K2202'], 'The attribute `sight` of a page revalidated (check_auto, auto_of) and carried to the entry of the index'),
    ('tools/aero_charts.py', ['K2202'], 'The attribute `sight` of an index entry: a closed label, outside the print of a page'),
    ('frame/aerodb/chart_pages.js', ['K2202'], 'The page accepts the closed label `sight` of a VAC or VACH entry'),
    ('tools/pdf_vac_child.py', ['K2184'], 'The altitude (AMSL) and the height (AGL) of a track found are two attributes, each kept once read for this track, the height under the altitude, two values of one kind for one type and hand none'),
    ('tools/pdf_vac_child.py', ['K1712', 'K1543', 'K1574', 'K1583'], "The bounded child that runs the author's automatic calage of a VAC (vac_auto) on one owned copy (launched by pdf_guard only)"),
    ('tools/regen/base_charts.py', ['K1709', 'K2211', 'K1449', 'K1450', 'K1453', 'K1543', 'K1546', 'K1548', 'K1555', 'K1556', 'K1557', 'K1676'], "the launcher's verbs of the per-page chart file: base/charts-build (a work verb) and base/charts (read only, parallel)"),
    ('tests/v3/cases/chart_pages.py', ['K1440', 'K1441', 'K1442', 'K1443', 'K1444', 'K1445', 'K1446', 'K1447', 'K1448', 'K1449', 'K1450', 'K1451', 'K1452', 'K1453', 'K1542', 'K1543', 'K1544', 'K1545', 'K1546', 'K1549', 'K1550', 'K1552', 'K1553', 'K1554', 'K1555', 'K1556', 'K1557', 'K1583', 'K1584'], 'Chart pages: shape and bounds, strict reading, the three sources, the merge, the stale pages, the links, the reader, what the build writes'),
    ('tools/proc_ie_iac.py', ['K', 'I'], 'the Irish final fixes of an ILS and their aerodb cases'),
    ('tools/proc_se.py', ['K', 'I'], 'the Swedish LFV coding tables and their aerodb cases'),
    ('tools/proc_replay.py', ['K', 'I'], 'the immutable snapshot of the local corpus inputs and the offline replay, and their aerodb cases'),
    ('tools/proc_local_corpus.py', ['K', 'I'], 'the candidate builds from local packages and cached PDFs, and their aerodb cases'),
    ('tools/proc_roadmap.py', ['K', 'I'], 'the coordinator of the national and local source builds, and its aerodb cases'),
    ('tools/proc_national.py', ['K', 'I'], 'the national source build of the SIA (workstation tool, injected get) and its aerodb cases'),
    ('tools/proc_geometry.py', ['K', 'I'], 'the geometry check and the doubt policy and their aerodb cases'),
    ('tools/make_eaip_fixtures.py', ['K', 'I'], 'the page sets of the French aerodromes and their regeneration tool'),
    ('tools/proc_ocr.py', ['K', 'I'], 'the OCR reader of drawn pages and its aerodb cases'),
    ('tools/ead_probe.py', ['K', 'I'], 'the EAD Basic probe and its aerodb case'),
    ('tools/proc_cifp.py', ['K', 'I'], 'the FAA CIFP procedures builder and its aerodb case'),
    ('tools/proc_ead.py', ['K', 'I'], 'the EAD Basic library (survey, fetch) and its aerodb case'),
    ('tools/proc_manual.py', ['K', 'I'], 'the manual interpretations installer and its aerodb case'),
    ('tools/regen/proc.py', ['K', 'K1605', 'I8', 'I'], "the launcher's reading job for the procedures (one job, a source table) and its aerodb cases"),
    ('frame/aerodb/build/headless.js', ['K', 'K51', 'K1431'], 'the build page of the aeronautical base: it checks the claim, reads the files and renders every zone for the launcher'),
    ('tools/regen/base.py', ['K', 'I8', 'I'], "the launcher's build job for the aeronautical base (one headless browser per zone) and its aerodb cases"),
    ('tools/regen/base_state.py', ['K', 'I8', 'I'], "the state of the zones of the aeronautical base (base/status) and the incremental update, and their aerodb cases (SOG-0834: `awaitsTick`)"),
    ('tools/regen/base_sources.py', ['K', 'I8', 'I'], "the launcher's fetch and purge jobs for the raw sources of a zone (base/fetch, base/purge) and their aerodb cases"),
    ('tools/aero_fetch.py', ['K', 'I'], 'the raw-source downloads (base/fetch calls them) and the cases of the fetch job'),
    ('shared/aero_zones.js', ['K', 'I'], 'the zone and source catalogue (the fetch job keeps a mirror of it) and the mirror case'),
    ('tools/data_template/.gitignore', ['K', 'I'], 'the data repository template: the raw sources it ignores (case of the fetch and purge jobs)'),
    ('shared/maintenance_page.js', ['K1360', 'I'], 'the V2 maintenance panel: for which sources it offers to drop files (SOG-0808)'),
    ('shared/sia_base.js', ['K', 'I'], 'the base builders (V2 page, Worker path, per-zone build of the launcher) and their aerodb cases'),
    ('shared/mission_registry.js', ['K219', 'K220', 'K221', 'K222', 'K223', 'K224', 'K225', 'I'], "the V2 mission registry: its index of old numbers, the re-reading of a renumbered folder, the opening that never ends silently (K219, K220, K221) and the missions the browser keeps (K222, K223), the received files of a batch (K224)"),
    ('tools/regen_jobs.py', ['I8', 'K408', 'K1461', 'K1462', 'K1470', 'K1471', 'K1472', 'K1473', 'K1474', 'K1475', 'K1476', 'K1477', 'L250', 'D372', 'A250', 'I', 'K1548', 'K1660', 'K1661', 'K1662', 'K1663', 'K1664', 'K1665', 'K1666', 'K1667', 'K1870', 'K1871', 'K1999', 'K2157', 'K2158', 'K2159', 'K2211', 'K2213'], "the launcher's jobs base (Data module): the lanes (SOG-0841: the reads beside a long job)"),
    ('tools/regen_answer.py', ['K2080', 'K2081'], "the launcher: the answer of a QUESTION inside the response of its POST (answer: true), bounded"),
    ('tools/regen/aircraft.py', ['K1460', 'K1462'], 'SOG-0841: the bound of the fleet file; aircraft/status is one of the reads beside a long job'),
    ('tools/vfr_circuits.py', ['K1463', 'K1464', 'K1462', 'K469', 'K', 'I'], 'SOG-0841: the bound of the compiled file that aero_traces opens (the verb vfr/circuits is gone: K2156)'),
    ('tools/vfr_import.py', ['K142', 'K242', 'K1582', 'I18', 'I'], 'SOG-0863: the VFR points matched with the base of the cycle of the chart, the parserVersion written'),
    ('tools/regen/vfr.py', ['K1460', 'K1462', 'K1582', 'K142', 'I18', 'K2156'], 'SOG-0841: the bounds of the base of the French aerodromes and of the state of a cache; vfr/status is a read beside a long job (vfr/circuits is gone: K2156)'),
    ('frame/aerodb/ground.js', ['K85', 'K110', 'K128', 'K1481', 'K1482', 'K1483', 'K1484', 'K1485', 'I26', 'I65'], 'the ground layer of an aerodrome, moved out of aerodb.js (7 Dec 2026): its reads, its status, the read after the procedures'),
    ('frame/aerodb/aerodb.js', ['K128', 'K186', 'K1481', 'K1482', 'K1483', 'K1484', 'K1485'], 'SOG-0841 lot 2 (3): the reads without a gesture marked auto, a busy launcher is « not now », groundStatus none with procs'),
    ('frame/aerodb/aerodb.js', ['K1550', 'K1551', 'K1558', 'K1561', 'K1565'], 'SOG-0843: the cycle of a chart and « périmé » (older than the cycle in force), in chartPages and in chartUrl(proc, { detail: true }) for every form'),
    ('frame/aerodb/chart_pages.js', ['K1550', 'K1558', 'K1560', 'K1561', 'K1565', 'K1584', 'K1610'], 'SOG-0843: the cycle of an entry revalidated; each page and the page to superpose say cycle and outdated'),
    ('frame/aerodb/packs.js', ['K112'], 'the country packs and thematic filters: the file read and the outlines of the zones in, the frozen packs out (moved out of aerodb.js, I65)'),
    ('frame/aerodb/base_absent.js', ['K2480', 'K2439', 'K2438', 'K2437', 'K2433', 'K2398', 'K2299', 'K2298', 'K2297', 'K2289', 'K2290', 'K2291', 'K1735', 'K1744'], 'the block no base / old base: states, gestures, buttons'),
    ('modules/fuel/no_base.js', ['K2292', 'K1736'], 'the Fuel card asks baseAbsent({ home }) and draws the block'),
    ('frame/aerodb/aerodb.js', ['K2295', 'K2293', 'K2289'], 'AeroDB.stationCoverage(): the zones the station defines, read-only, untrusted'),
    ('frame/aerodb/suggest.js', ['K2288', 'K2264', 'K126', 'K1568'], 'the shipped list of aerodromes answers the search too: code, name, city, seven at most, the base wins by code, `origin`'),
    ('frame/aerodb/airports.js', ['K2286', 'K2287', 'K2288'], 'the reader of the aerodromes shipped with the suite and the reference aerodrome: closed shape, provenance, every row checked again, one row per code, the base wins by code, unreadable()'),
    ('frame/aerodb/airports_extract.json', ['K2287'], 'the shipped extract of aerodromes: under 2 MiB, the closed shape, the provenance of the tool, one row per code, no markup'),
    ('frame/aerodb/aerodb.js', ['K2286'], 'AeroDB.reference: ready(), the synchronous preview(code) and unreadable(): a code neither the list nor the base knows is null, the base wins, the zone of the catalogue'),
    ('tools/build_airports_extract.py', ['K2266', 'K2267', 'K2280'], 'the authoring tool of the aerodromes shipped with the suite: two hosts, honest, bounded, never run by a test, not shipped'),
    ('frame/aerodb/suggest.js', ['K126', 'K1568', 'K2264'], 'the completion of an aerodrome input: one list per zone, a late or failed zone asked again, the answer with the zones read and its state'),
    ('tools/regen/scoop.py', ['K1600', 'I80'], 'SOG-0849 lot 1: the reader of the national order (ONO FDF) in the isolated PDF child, the annex found by its header, the white list, the result at the workstation'),
    ('frame/aerodb/scoop.js', ['K1601', 'I65'], 'SOG-0849 lot 1: scoopZones() reads the published list first, else the workstation file, and cleans it (known fields, closed zones, bounds)'),
    ('tools/net_hosts.py', ['K2281', 'K2282', 'K2284'], 'The closed tables of the hosts that scripts may contact, the one check, the listing, the redirections inside the tables'),
    ('AircraftDB/update_aircraft_db.py', ['K2282', 'K2283'], 'The script opens every address by one door: a host of its table, the honest client, a refusal said once, bounded reads, `--hosts`'),
    ('AircraftDB/update_aircraft_db.py', ['K1604'], 'SOG-0882: the build reads the manual corrections as an untrusted file (safe_json, bounds, four fields), like the module of the screen'),
    ('frame/aerodb/overrides.js', ['K1602', 'K1603', 'K1604', 'I65'], 'SOG-0882: the manual corrections of the aircraft-type base (references/aircraft_overrides.json): bounds at the read and at the write, entry-wise merge, applied or pending'),
    ('frame/aerodb/publication.js', ['K76', 'K129', 'K1599', 'I65'], 'SOG-0874: the computation of publication() (what is published, without loading the base), moved out of aerodb.js to lower it; no change of behaviour'),
    ('frame/aerodb/chart_state.js', ['K163', 'K1579', 'I65'], 'SOG-0855: the chart state of an aerodrome (none only on a complete published list); approachSummary moved here to lower aerodb.js'),
    ('tools/aero_chart_local.py', ['K1705'], 'SOG-0855: the optional `preferred` mark of a circuit row'),
    ('tools/aero_chart_local.py', ['K1575', 'K1576', 'K1578'], 'SOG-0855: the circuit rows of a VAC, the published list of the eAIP read from the disk'),
    ('frame/aerodb/chart_flight.js', ['K1975', 'K1976'], "Optimisation du lanceur, 19 Dec 2026: one question in flight per read of the charts (pages of an aerodrome, state of the charts), never a cache of a result; the job of the launcher forgets them at the first write"),
    ('frame/aerodb/chart_unread.js', ['K1989', 'K2019', 'K2022'], "the ergonomist, 19 Dec 2026: the list of the charts that no current reader has read (`unread`, with its cause) and the gesture that starts the read again (`chartsRetry`)"),
    ('frame/aerodb/chart_open.js', ['K1707', 'D423'], "SOG-0903: AeroDB.openChart — « prepare, then open » at the click: the tab at once with its waiting words, the local link of the launcher or the publisher's address, silently; null without a launcher, paired, not https"),
    ('modules/maps/flight_charts.js', ['D387', 'D388', 'D389', 'D393', 'D423', 'D417', 'K2112'], 'SOG-0903: the click on the title of a chart goes through AeroDB.openChart; the line of the absent VAC charts; the kept line of a row'),
    ('frame/aerodb/chart_original.js', ['K1558', 'K1559', 'K1560'], 'SOG-0843 lot 4: the bytes of the original of a page to superpose — the key of the index, the bound, the hash, never paired'),
    ('tools/regen/ground.py', ['K128', 'K1470', 'K1472', 'K1473', 'K1477'], 'SOG-0841 lot 2: the request in a helper thread, the writes in a shield, a ceded reading is not recorded as « cancelled »'),
    ('tools/regen/base_sources.py', ['K1473', 'K1471'], 'SOG-0841 lot 2: the NAT source read by a resumed job (helper thread, shield)'),
    ('tools/regen/base.py', ['K1473', 'K1471'], 'SOG-0841 lot 2: the install of a zone under the shield'),
    ('tools/aero_fetch.py', ['K1473', 'K1476'], 'SOG-0841 lot 2: nat() reads in a helper thread and writes under the shield when it is given a job'),
    ('tests/v3/cases/regen_reads.py', ['K1460', 'K1461', 'K1462', 'K1463', 'K1464', 'K1470', 'K1471', 'K1472', 'K1473', 'K1474', 'K1475', 'K1476', 'K1477', 'L250', 'D372', 'L1302', 'K1660', 'K1661', 'K1662', 'K1663', 'K1664', 'K1665', 'K1666', 'K1667', 'K1870', 'K1871', 'K2211', 'K2213'], 'SOG-0841: the cases of the reads of the launcher; SOG-0916: the list of the jobs of the launcher'),
    ('frame/lib/launcher.js', FRAME_ALL + ['L', 'K1461', 'D372', 'K2130', 'A623', 'K2133'], 'the client of the launcher: the table of the jobs that do not wait for the send (SOG-0841: the five reads beside a long job)'),
    ('modules/data/setstate.js', ['L', 'I'], 'the read of the states of the other sets (SOG-0841: served beside a long job)'),
    ('modules/maps/circuits.js', ['D', 'D372', 'I', 'K1678'], 'the traffic circuits of the Map (SOG-0841: read beside a long job)'),
    ('tools/net_guard.py', ['I13', 'I74', 'I75', 'I108'], 'the network guard of the test launcher (--no-sim)'),
    ('tools/nosim_dirs.py', ['K1872', 'I108', 'I74'], 'the closed profile of the test launcher (--no-sim, --profile)'),
    ('tools/launch.py', ['I8', 'A12', 'A29', 'I', 'K1660', 'K1667', 'K2211'], 'the launcher: its routes, Settings, the client of the frame'),
    ('tools/launch.py', ['K2087', 'K2088'], 'the index of the aerodromes of the served folder built at the start, in its own daemon thread after the listening, an error swallowed'),
    ('tools/aero_index.py', ['K2088', 'K1942'], 'the index of the aerodromes: built at the start of the launcher and at the first question'),
    ('tools/jobs_view.py', ['K1660', 'K1661', 'K1662', 'K1663', 'K1664', 'K1666', 'K1667', 'K2211'], 'The list of the jobs of the launcher (SOG-0916): who asked, why, how each verb stops and what it leaves; « cancel all »'),
    ('tools/lock_watch.py', ['K1665', 'K1667'], 'The locks of the launcher that say who holds and who waits (SOG-0916): the synchronisation and the aeronautical download'),
    ('shared/defa_site.js', ['I109'], 'the read of the company website: only once a company is set on the workstation'),
    ('tools/pdf_child.py', ['K1583', 'K1543', 'I'], 'The child library that every PDF read loads (a file of the print of the readers of the local charts, SOG-0863)'),
    ('tools/pdf_guard.py', ['K', 'I'], 'The guard of every PDF read by a bounded child: shared by the wired readers (ENR deposits and EAD, procedures, VAC)'),
    ('tools/faa_nasr.py', ['K54', 'K131', 'K153', 'K166', 'K184', 'K286', 'K501', 'K717', 'I'], 'the FAA NASR tool: the cases that import it'),
    ('tools/regen/recette.py', ['I', 'A147', 'A148', 'A153', 'A154', 'A211', 'A212', 'A445', 'A446', 'A447', 'A448', 'A449', 'A450', 'A451', 'A452'], "the launcher's verbs recette/verdict and recette/decision (organisation/RECETTE.json, DECISIONS_REPONSES.json): the bounds of an entry, the merge, SOG-0847 the origin of a folded entry"),
    ('lancer.sh', ['I', 'K284'], 'the launcher for macOS / Linux: Python 3.11 at least, Homebrew on a Mac (I79); the search for Python is tools/find_python.sh, the same as installer_bibliotheques.sh (K284, I106)'),
    ('tools/find_python.sh', ['I', 'K284'], 'the ONE search for Python of lancer.sh and installer_bibliotheques.sh: the active virtual environment first, then the order of the suite; it says the Python chosen and why (I106, I79, K284)'),
    ('installer_bibliotheques.sh', ['I', 'K284'], 'the optional libraries for macOS / Linux: the search for Python of lancer.sh (K284, I79)'),
    ('tools/**', ['I'], 'tooling'),
    ('tests/**', ['I'], 'tooling'),
    ('.github/**', ['I'], 'tooling'),
]
FALLBACK = (['A1', 'I'], 'anything else: smoke and static rules')
# smoke base of --touched (30 Oct 2026): one quick case per area that opens its screen for real, at most 12 cases and
# 3 minutes of wall time with the default workers; added to the cases chosen by the changed files
SMOKE = ['A1', 'A3', 'B6', 'C3', 'D1', 'E11', 'F1', 'G3', 'H4', 'J1', 'J4', 'L4', 'M1']


def _rx(glob):
    out, i = '', 0
    while i < len(glob):
        if glob.startswith('**/', i):
            out += '(?:.*/)?'
            i += 3
        elif glob.startswith('**', i):
            out += '.*'
            i += 2
        elif glob[i] == '*':
            out += '[^/]*'
            i += 1
        else:
            out += re.escape(glob[i])
            i += 1
    return re.compile('^' + out + '$')


_COMPILED = [(_rx(g), sel, why, g) for g, sel, why in RULES]


def selectors_for(path):
    """(selectors, why, glob) for one repository-relative path."""
    p = path.replace('\\', '/').lstrip('./')
    for rx, sel, why, g in _COMPILED:
        if rx.match(p):
            return sel, why, g
    return FALLBACK[0], FALLBACK[1], '*'


def select(paths):
    """(set of selectors, [explanations]) for a list of paths."""
    chosen, why = set(), []
    for p in paths:
        sel, w, g = selectors_for(p)
        chosen.update(sel)
        why.append(f'{p} -> {" ".join(sel)} ({w})')
    return chosen, why


def matches(case, selectors):
    """True if the case is chosen by one of the selectors (area letter, case id)."""
    return case.area in selectors or case.id in selectors


# The level of an application (APPS.<app>.level in frame/app.js: the usage level a device needs to open it, 23 Dec 2026, N89) is read by every case that opens that
# application, in any area, and no file of that application changes with it: the path rule above cannot know them.  `app_level_cases` reads the DIFF of frame/app.js.
APP_FILE = 'frame/app.js'
_LEVEL_LINE = re.compile(r'^[+-]\s*level:\s*\d')
_APP_HEAD = re.compile(r'^\s*APPS\.(\w+)\s*=')
_HUNK = re.compile(r'^@@ -\d+(?:,\d+)? \+(\d+)')
_CASE_HEAD = re.compile(r"^@case\(\s*'([A-Za-z]+\d+)'", re.M)


def apps_with_level_change(diff_text, new_text):
    """The names of the applications (APPS.<name>) in whose block a `level:` line is added, removed or changed, from a unified diff (-U0) of frame/app.js and the new
    text of the file: the block of a hunk is the last `APPS.<name> =` at or above its first new line (a module's `level:` inside the block counts: it moves the cases that open it)."""
    heads = [(i + 1, m.group(1)) for i, ln in enumerate(new_text.split('\n')) if (m := _APP_HEAD.match(ln))]
    apps, start, hit = set(), None, False

    def close():
        if hit and start is not None:
            above = [n for ln, n in heads if ln <= max(start, 1)]
            if above:
                apps.add(above[-1])
    for ln in diff_text.split('\n'):
        h = _HUNK.match(ln)
        if h:
            close()
            start, hit = int(h.group(1)), False
        elif _LEVEL_LINE.match(ln):
            hit = True
    close()
    return apps


def cases_opening_app(cases_text, app):
    """The ids of the cases whose source opens `app` (`app='company'` in a call, or `?app=company` in an address): `cases_text` is the text of the files of cases."""
    ids, rx = set(), re.compile(r"app\s*=\s*['\"]" + re.escape(app) + r"['\"]|\?app=" + re.escape(app) + r"\b")
    parts = _CASE_HEAD.split('\n' + cases_text)         # [text before, id, text, id, text, ...]
    for i in range(1, len(parts) - 1, 2):
        if rx.search(parts[i + 1]):
            ids.add(parts[i])
    return ids


def app_level_cases(root, paths, base=None):
    """{case id: [applications]} : the cases that open an application whose `level:` the changes since `base` (default origin/v3: commits, then the working tree) touch in
    frame/app.js; {} when frame/app.js is not among `paths` or its diff cannot be read.  Never raises."""
    import os
    try:
        if APP_FILE not in [p.replace('\\', '/') for p in paths]:
            return {}
        base = base or BASE_DEFAULT

        def git(*a):
            p = subprocess.run(['git', *a], cwd=root, capture_output=True, text=True, encoding='utf-8', errors='replace')
            return p.stdout if p.returncode == 0 else ''
        diff = git('diff', '-U0', f'{base}...HEAD', '--', APP_FILE) or git('diff', '-U0', f'{base}..HEAD', '--', APP_FILE)
        diff += '\n' + git('diff', '-U0', 'HEAD', '--', APP_FILE)
        with open(os.path.join(root, APP_FILE), encoding='utf-8', errors='replace') as f:
            apps = apps_with_level_change(diff, f.read())
        if not apps:
            return {}
        folder = os.path.join(root, 'tests', 'v3', 'cases')
        text = '\n'.join(open(os.path.join(folder, n), encoding='utf-8', errors='replace').read() for n in sorted(os.listdir(folder)) if n.endswith('.py'))
        out = {}
        for a in sorted(apps):
            for i in cases_opening_app(text, a):
                out.setdefault(i, []).append(a)
        return out
    except Exception:  # noqa: BLE001 - a selection that cannot read its diff runs what the path rules chose, as before
        return {}


def changed_paths(root, base=None):
    """Paths changed since `base` (default origin/v3): commits `base...HEAD`, plus the working tree and untracked files."""
    base = base or BASE_DEFAULT

    def run(*a):
        p = subprocess.run(['git', *a], cwd=root, capture_output=True, text=True, encoding='utf-8', errors='replace')
        return p.returncode, p.stdout.split('\n')
    rc, committed = run('diff', '--name-only', f'{base}...HEAD')
    if rc != 0:
        rc, committed = run('diff', '--name-only', f'{base}..HEAD')
    if rc != 0:
        raise SystemExit(f'--changed: cannot diff against {base!r} (is the ref known? try --changed <base>)')
    paths = set(committed)
    paths.update(run('diff', '--name-only', 'HEAD')[1])
    paths.update(run('ls-files', '--others', '--exclude-standard')[1])
    return sorted(p for p in paths if p)
