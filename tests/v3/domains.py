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
HELP = ['I', 'A11', 'A17', 'A18']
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
    ('tests/test_airnav_navaid_join.py', ['K1373'], 'Author tests taken as they are'),
    ('tests/test_airnav_required_distance.py', ['K1374'], 'Author tests taken as they are'),
    ('tests/fixtures/enr_navaid_join/**', ['K1373'], 'Invented pages of the navaid join'),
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
    ('tools/aip_aixm_snapshot.py', ['K1393', 'K1394', 'K1395', 'K1396', 'K1398', 'K1399', 'K1423', 'K1424'], 'The shared bounded scan of the AIXM fact components (nothing calls them from the suite)'),
    ('tools/aip_aixm_points.py', ['K1393', 'K1395', 'K1396', 'K1398', 'K1399', 'K1423'], 'The AIXM point and navaid snapshots (not registered)'),
    ('tools/aip_aixm_cells.py', ['K1395', 'K1396', 'K1423', 'K1424'], 'The AIXM source cells and links shared by the fact readers'),
    ('tools/aip_aixm_indications.py', ['K1395'], 'The AIXM distance and bearing indications (not registered)'),
    ('tools/aip_aixm_route_facts.py', ['K1396'], 'The AIXM route availability and cruising levels (not registered)'),
    ('tools/aip_aixm_descriptions.py', ['K1423'], 'The AIXM route identities and point descriptions (not registered, nothing calls it)'),
    ('tools/aip_aixm_navaid_components.py', ['K1424'], 'The AIXM navaid systems and equipment (not registered, nothing calls it)'),
    ('tools/aip_fact_encoding.py', ['K1396', 'K1397', 'K1400', 'K1407', 'K1409', 'K1410', 'K1411', 'K1412', 'K1413', 'K1414', 'K1415', 'K1416', 'K1417', 'K1418', 'K1419', 'K1420', 'K1421', 'K1423', 'K1424'], 'The finite JSON encoding of the facts of the author'),
    ('tools/aip_fact_budget.py', ['K1396', 'K1397', 'K1400', 'K1410', 'K1411', 'K1413', 'K1414', 'K1415', 'K1416', 'K1417', 'K1418', 'K1419', 'K1421', 'K1423', 'K1424'], 'The cumulative budget of retained facts'),
    ('tests/aixm_snapshot_fixtures.py', ['K1393', 'K1394', 'K1395', 'K1396', 'K1398', 'K1399', 'K1423'], 'Invented AIXM snapshots built by the author'),
    ('tests/aixm_description_fixtures.py', ['K1423', 'K1424'], 'Invented AIXM descriptions built by the author'),
    ('tests/aixm_navaid_component_fixtures.py', ['K1424'], 'Invented AIXM navaid systems and equipment built by the author'),
    ('tests/aixm_indication_fixtures.py', ['K1395'], 'Invented AIXM indications built by the author'),
    ('tests/aixm_route_fixtures.py', ['K1396', 'K1423', 'K1424'], 'Invented AIXM route facts built by the author'),
    ('tests/fixtures/aixm_point_snapshot/**', ['K1393'], 'Invented AIXM point and navaid files'),
    ('tests/fixtures/aixm_indications/**', ['K1395'], 'Invented AIXM indication file'),
    ('tests/fixtures/aixm_route_facts/**', ['K1396'], 'Invented AIXM route file'),
    ('tests/fixtures/aixm_descriptions/**', ['K1423'], 'Invented AIXM route and point files'),
    ('tests/fixtures/aixm_navaid_components/**', ['K1424'], 'Invented AIXM navaid system and equipment files'),
    ('tests/test_aip_aixm_points.py', ['K1393'], 'Author tests taken as they are'),
    ('tests/test_aip_aixm_snapshot.py', ['K1394'], 'Author tests taken as they are'),
    ('tests/test_aip_aixm_indications.py', ['K1395'], 'Author tests taken as they are'),
    ('tests/test_aip_aixm_route_facts.py', ['K1396'], 'Author tests taken as they are'),
    ('tests/test_aip_aixm_descriptions.py', ['K1423'], 'Author tests taken as they are'),
    ('tests/test_aip_aixm_descriptions_review.py', ['K1423'], 'Author tests taken as they are'),
    ('tests/test_aip_aixm_navaid_components.py', ['K1424'], 'Author tests taken as they are'),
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
    ('tools/space_register.py', ['K796', 'K1247', 'K1248', 'K1250'], 'The register of the official space readers (SOG-0782)'),
    ('tools/aip/progress.py', ['K794', 'K795', 'K796', 'K798', 'K799', 'K1247', 'K1248', 'K1250'], 'Progress of the readers by State, one pure function'),
    ('tools/build_reader_progress.py', ['K794', 'K795', 'K796', 'K798', 'K799', 'K1248', 'K1250'], 'Generator of the committed table of the progress of the readers'),
    ('frame/aerodb/reader_progress.json', ['K794', 'K795', 'K796', 'K798', 'K799'], 'Committed table of the progress of the readers'),
    ('tests/v3/cases/reader_progress.py', ['K794', 'K795', 'K796', 'K798', 'K799'], 'Progress of the readers: the function, the generator, the committed table'),
    ('tools/build_source_references.py', ['K787', 'K788', 'K789'], 'Table of the public references drawn from the source atlas'),
    ('frame/aerodb/source_references.json', ['K787', 'K788', 'K789'], 'Committed table of the public references of the sources'),
    ('tests/v3/cases/source_references.py', ['K787', 'K788', 'K789'], 'Source references: public only, aligned with the cards and the profiles'),
    ('tools/pdf_preview_child.py', ['K888'], 'Fixed bounded PDF raster child used by the source atlas'),
    ('tools/source_atlas.py', ['K880', 'K881', 'K882', 'K883', 'K884', 'K885', 'K886', 'K887', 'K888', 'K790', 'K791', 'K792', 'K793'], 'Local source atlas, exact original/data links and bounded read-only serving'),
    ('tools/source-atlas/**', ['K880', 'K881', 'K882', 'K883', 'K884', 'K885', 'K886', 'K887', 'K888', 'K790', 'K791', 'K792', 'K793'], 'Source atlas interface and visual/data references'),
    ('tests/v3/cases/source_atlas.py', ['K880', 'K881', 'K882', 'K883', 'K884', 'K885', 'K886', 'K887', 'K888', 'K790', 'K791', 'K792', 'K793'], 'Source atlas invented counterexamples'),
    ('tools/aero_cycles.py', ['K', 'I'], 'Shared PDF-source lifecycle; preserve the full aerodb scope'),
    ('tools/base_upload.py', ['K', 'I'], 'Shared PDF-source lifecycle; preserve the full aerodb scope'),
    ('tools/skyguide_enr.py', ['K684', 'K685', 'K686', 'K687', 'K688', 'K717', 'K736', 'I'], 'Swiss airway tables, complete section, direction columns, source lifecycle and personal gates'),
    ('tools/enav_enr.py', ['K717', 'K721', 'K722', 'K723', 'K724', 'K725', 'K736', 'I'], 'ENAV Italy airway tables, complete PDF intake, direction columns and source lifecycle'),
    ('tools/naviair_enr.py', ['K716', 'K717', 'K718', 'K719', 'K720', 'K721', 'K722', 'K723', 'K724', 'K725', 'K684', 'K685', 'K686', 'K687', 'K688', 'K736', 'I'], 'Naviair Denmark reader, direction columns and the geographic distance helper reused by ENAV and Skyguide'),
    ('tools/aip_directions.py', ['K717', 'K736', 'K737', 'I'], 'Published direction columns, named level limits and the audit of a derivative'),
    ('tools/aip_pdf_directions.py', ['K717', 'K718', 'K687', 'K724', 'K737', 'I'], 'Guarded native PDF direction columns, mirrored headers and exact continuation endpoints'),
    ('tools/pdf_words_child.py', ['K717', 'K718', 'K687', 'K724', 'I'], 'Fixed bounded positioned-PDF decoder'),
    ('tools/aip_capture.py', ['K718', 'K687', 'K724', 'I'], 'One owned bounded staging of a deposited PDF for the positioned readers'),
    ('tools/route_engine/airway_permissions.py', ['K1026', 'K1028', 'K1213', 'K1214', 'K1218'], 'The published bounds of a leg and the code of the reason for a level outside them (SOG-0770, SOG-0779)'),
    ('tools/route_engine/procedures.py', ['I', 'K106', 'K366', 'K502', 'K668', 'K1322', 'K1324'], 'The SID and STAR read by the route engine; a constraint that cannot be read makes the procedure incomplete'),
    ('tools/route_engine/engine.py', ['I', 'K106', 'K366', 'K502', 'K668', 'K1322', 'K1324', 'K1326'], 'The route engine: the position of a point is judged by its bounds'),
    ('tools/route_engine/flight_profile.py', ['K1213', 'K1214', 'K1218', 'K1326'], 'The reason for a level outside the bounds of a leg (SOG-0779), the aerodrome elevation (SOG-0805)'),
    ('tools/route_engine/recovery.py', ['I', 'K106', 'K366', 'K502', 'K668', 'K1326'], 'The recovery proposals and the connection gaps of a refused route'),
    ('tools/route_engine/findings.py', ['I', 'K106', 'K366', 'K502', 'K668', 'K1213', 'K1214', 'K1313', 'K1314'], 'The codes and values of the findings of the route check (SOG-0788)'),
    ('tools/route_engine/leg_alerts.py', ['I', 'K106', 'K366', 'K1028', 'K1213', 'K1214'], 'The code and values of a reason on the leg that carries it (SOG-0787)'),
    ('tools/route_engine/base_stamp.py', ['K1216', 'K1217', 'K1026', 'K1028'], 'The stamp of the base in the answer of the engine (SOG-0778)'),
    ('tools/route_engine/directions.py', ['K717', 'K718', 'K687', 'K724', 'I'], 'Validation of the direction metadata of a segment (the engine does not read it yet)'),
    ('docs/**', ['I'], 'documents only'),
    ('**/*.md', ['I'], 'documents only'),
    ('frame/help/**', HELP, 'manuals of the frame'),
    ('apps/aide/**', HELP, 'online help bundle'),
    ('modules/*/help/**', HELP, 'manuals of a module'),
    ('frame/lib/sheet.js', SHEET, 'sheet primitive: the two fixed modules'),
    ('frame/design/primitives.css', SHEET, 'sheet and overlay primitives'),
    ('frame/lib/test/weather_store.html', ['A25', 'I'], 'weather layer bench'),
    ('frame/lib/weather_store.js', ['A25', 'A8', 'D', 'E', 'F', 'I'], 'weather layer: its bench, the Status line, its readers, the map cut among them'),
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
    ('frame/lib/theme.js', ['A409', 'I'], 'the theme of the frame, resolved once (SOG-0720): design, tone, auto, and the event when it changes'),
    ('frame/lib/busy.js', ['A404', 'A29', 'I'], 'the station is busy (SOG-0658): the sentence of a refusal and the request that waits'),
    ('frame/store/test/publish.html', ['A30', 'I'], 'publication bench'),
    ('frame/store/test/revalidate.html', ['A33', 'I'], 'revalidate bench'),
    ('frame/lib/mission.js', ['N', 'I'], 'the V2 missions read as they are, and the flight a mission gives (modules/missions)'),
    ('frame/lib/mission_events.js', ['A403', 'N', 'I'], 'the events of a mission (SOG-0620): the pure reader, planned minutes, dependents, real times, what the pilot sees'),
    ('frame/lib/test/mission.html', ['N', 'I'], 'missions bench (N1)'),
    ('frame/lib/sortlist.js', ['A311', 'A312', 'I'], 'the common sortable list block (SOG-0498): its bench and its demonstration; no module imports it yet'),
    ('frame/lib/test/sortlist*.html', ['A311', 'A312'], 'sortable list bench and demonstration (SOG-0498)'),
    ('frame/lib/test/**', ['C', 'I'], 'sheet bench'),
    ('modules/missions/**', ['N', 'I'] + TITLED, 'the Missions module: list, choose, draw, prepare the flight in Fuel'),
    ('modules/aircraft/**', ['M', 'I'] + TITLED, 'the aircraft module of Maintenance: fleet, sheets, registry (V3 § 10.34 A2)'),
    ('modules/hello/**', ['A34', 'I'], 'the example module (ctx.consume)'),
    ('frame/app.js', FRAME_ALL + ['L', 'M'], 'the frame reaches every screen (and registers the Données and Appareils modules)'),
    ('frame/frame.css', FRAME_ALL, 'the frame reaches every screen'),
    ('frame/index.html', FRAME_ALL, 'the frame reaches every screen'),
    ('frame/lib/*.js', FRAME_ALL + ['L'], 'frame library (dom.js and time.js are used by the Données module)'),
    ('frame/design/**', ['A', 'H', 'I', 'B2', 'B9'], 'designs and chrome (button look)'),
    ('frame/settings/**', ['A8', 'A12', 'A19', 'A20', 'D5', 'I'], 'settings screen, its Status block and the keys of the device; aerodb warning on maps'),
    ('frame/store/**', ['A12', 'A15', 'A19', 'A30', 'A33', 'I'], 'data layer: settings, access states, keys of the device'),
    ('frame/aerodb/**', ['A12', 'A20', 'D5', 'K', 'I'], 'settings screen; aerodb warning on maps; the aerodb benches; the Sources screen'),
    ('tests/v3/cases/aerodb.py', ['K'], 'the aerodb cases'),
    ('tests/v3/cases/maps_recode.py', ['D'], 'the map cases added with the recode'),
    ('tests/v3/fixtures/missions/**', ['D33', 'D38', 'J6'], 'the synthetic mission of the map tests'),
    ('modules/maps/lib/map_base.js', ['D', 'E', 'B', 'I'], 'shared map base: both map modules'),
    ('modules/maps/texts.js', ['D', 'B', 'C', 'I', 'K1325'], 'the texts of the Map; a line of gain names one of its layers'),
    ('modules/maps/layers.js', ['D', 'B', 'C', 'I', 'K1325'], 'the layers of the Map; a line of gain says where its airspaces are filed'),
    ('modules/maps/render_airspace.js', ['D', 'B', 'C', 'I', 'K1325'], 'the airspaces of the Map; a line of gain says in which layer they are filed'),
    ('modules/maps/lib/aero_symbols.js', ['D', 'B', 'C', 'I', 'K1325'], 'the layer families of the Map; a line of gain says in which one its airspaces are'),
    ('modules/maps/**', ['D', 'B', 'C', 'I'], 'the map module and the primitives it uses'),
    ('modules/atmosphere/**', ['E', 'B', 'C', 'I'], 'the atmosphere module and the primitives it uses'),
    ('modules/fuel/**', ['F', 'I', 'A7'] + TITLED, 'fuel (in the Preparer group: the popover)'),
    ('modules/data/**', ['L', 'I'], 'the Données module (read-only screen) and its model'),
    ('modules/flightlog/**', ['G', 'I', 'A8', 'A9'] + TITLED, 'flightlog (the Status block and the gear read its pending file)'),
    ('modules/report/**', ['G', 'I', 'A8', 'A9'] + TITLED, 'report (the Status block hands over to it)'),
    ('tools/proc_sia.py', ['K', 'I'], 'the SIA eAIP procedures reader (France) and its aerodb cases'),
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
    ('tools/regen/proc.py', ['K', 'I8', 'I'], "the launcher's reading job for the procedures (one job, a source table) and its aerodb cases"),
    ('tools/regen/base.py', ['K', 'I8', 'I'], "the launcher's build job for the aeronautical base (one headless browser per zone) and its aerodb cases"),
    ('tools/regen/base_sources.py', ['K', 'I8', 'I'], "the launcher's fetch and purge jobs for the raw sources of a zone (base/fetch, base/purge) and their aerodb cases"),
    ('tools/aero_fetch.py', ['K', 'I'], 'the raw-source downloads (base/fetch calls them) and the cases of the fetch job'),
    ('shared/aero_zones.js', ['K', 'I'], 'the zone and source catalogue (the fetch job keeps a mirror of it) and the mirror case'),
    ('tools/data_template/.gitignore', ['K', 'I'], 'the data repository template: the raw sources it ignores (case of the fetch and purge jobs)'),
    ('shared/maintenance_page.js', ['K1360', 'I'], 'the V2 maintenance panel: for which sources it offers to drop files (SOG-0808)'),
    ('shared/sia_base.js', ['K', 'I'], 'the base builders (V2 page, Worker path, per-zone build of the launcher) and their aerodb cases'),
    ('shared/mission_registry.js', ['K219', 'K220', 'K221', 'K222', 'K223', 'K224', 'K225', 'I'], "the V2 mission registry: its index of old numbers, the re-reading of a renumbered folder, the opening that never ends silently (K219, K220, K221) and the missions the browser keeps (K222, K223), the received files of a batch (K224)"),
    ('tools/regen_jobs.py', ['I8', 'I'], "the launcher's jobs base (Data module)"),
    ('tools/launch.py', ['I8', 'A12', 'A29', 'I'], 'the launcher: its routes, Settings, the client of the frame'),
    ('tools/pdf_guard.py', ['K', 'I'], 'The guard of every PDF read by a bounded child: shared by the wired readers (ENR deposits and EAD, procedures, VAC)'),
    ('tools/faa_nasr.py', ['K54', 'K131', 'K153', 'K166', 'K184', 'K286', 'K501', 'K717', 'I'], 'the FAA NASR tool: the cases that import it'),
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
