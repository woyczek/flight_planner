# Procedure reader reuse inventory

Assessment: 13 December 2026. Scope: repository capabilities and invented layout proofs, not a new country integration or an assertion about an unseen publication. Source of registered capability: tools/proc_readers.py READERS and tools/proc_layouts.py LAYOUTS. Author components below remain distinct from that registry. No source profile, registration or AeroDB adapter is changed.

## Prefer a layout family

Reuse a reader unchanged when columns, units, row boundaries, terminators, datum and coordinate appendix grammar agree. A country name is not a layout selector. Extend one generic family for a genuinely shared new production, retaining negative cases for its old users. Duplicate a dedicated implementation only when the publication has incompatible semantics that cannot be represented by closed layout parameters; a renamed file alone buys no capability.

A small reuse task means matching a retained original to an existing grammar and adding invented positive/negative pages, positions and limits. It does not mean merely adding a registry entry. A missing coordinate appendix, datum reference, grid producer or source-cycle binding is a separate input debt. Do not repair it from AeroDB.

| Family / implementation | What is already proved or available | Reuse boundary / next proof |
|---|---|---|
| Common ARINC coding, proc_common_coding_grid.read(rows, native=...) | Same twelve physical columns, IF/CF/TF/RF, inline positions, signed constraints and retained RF evidence. test_procedure_family_reuse now proves SID and STAR with the SAME implementation and unchanged positions/shared geometry checks. | Requires the actual physical grid and explicit datum. Other branches/terminators refuse the named route; an approach is not promoted into this family. No new caller. |
| Ruled STAR descriptions, proc_star_route_grid | Six columns, printed designator/points/tracks/NM/minimum, coordinate appendix. Existing invented geometry, unread cells, native input and limit tests. | STAR only. Header units define unsigned minima; do not copy this rule into an unsigned generic altitude column. Native grid capture is present as tools/pdf_grid_child.py, but an author module is not proof of normal intake. |
| RNAV transition/holding grid, proc_transition_grid | Physical split headers, source positions and constraint cells. | Transitions and holdings are their published source forms, not automatically a complete STAR or IAC. Preserve grouping and missing cells. |
| Serial inline coding, proc_inline_tab / serial-inline | Route in first IF row; shared parser selected by layout, not State. Croatia is registered for STAR with a separate coordinate-annex requirement. | Reuse only with the same serial/path/variation grammar. A positioned procedure requires the actual source appendix and explicit datum; the assembler owns cross-document agreement. |
| Conventional significant-point STAR, proc_significant_star | Bounded prose/point rows, no fabricated ARINC terminator. Exact 128-route / 256-leg tests are present in test_proc_significant_star_limits. | Candidate for matching conventional STAR pages; never relabel a generic string table as coded RF/TF data. |
| RNP STAR rows, proc_rnp_star_rows | Explicit RNP header, IF/TF/CF/DF rows and its coordinate appendix; unsigned/unread constraints stay unknown with scoped warnings. | The named RNP approach, metric-RNP and ILS/RNAV annex modules are different grammars. Do not merge their defaults or kinds. |
| Registered national coding variants, proc_layouts | UK SID/STAR/IAC; Irish SID/STAR; Austrian/Armenian STAR; Belgian IAC; German STAR. Layouts retain their own true/magnetic and position requirements. | Reuse the matching grammar; not the national label. Additional KIND needs its own invented position/negative proof and retained-original replay. |
| France / FAA | Registered SID, STAR and IAC paths already exist (proc_sia/proc_fr_iac; proc_cifp). | Extend the existing source family, rather than porting a European PDF table over it. Country completeness cannot be inferred from these kind declarations. |
| Swedish local coding, proc_se / se-coding | SID/STAR in a local-archive reader, positions required. | Local proof is separate from launcher's national source intake; no new wiring is done here. |

## Country sequence for source matching

The order retains routes/FRA first, then SID/STAR/APP; spaces/PRD remain last because the user's current data path supplies them through OpenAIP. VAC circuit work is the explicit immediate priority of this lot.

| Country / group | Existing anchor | Smallest useful next operation |
|---|---|---|
| Germany | Registered de-route STAR; unregistered Common and ruled-grid authors | Match a retained STAR and SID coding page to the existing grids, including positions and native-grid production; no duplicated German parser. Common STAR reuse is now proved on invented pages only. |
| Ireland | Registered ei-coding SID/STAR; separate proc_ie_iac author | Complete one retained approach-family replay with its actual coordinate/runway sources; preserve SID/STAR behavior. |
| Italy | Registered IAC/annex/metric families; RNP STAR author | Match an actual STAR to its existing row family, keep constraint/accounting proofs. Do not turn the named approach parser into a STAR reader. |
| Croatia | Registered serial-inline STAR, appendix dependency | Close source coordinate/datum/cycle proof using that family before extending SID or APP. |
| Poland | Significant-point STAR author available | Check actual STAR layout against the author and its coordinate source; a compatible page can reuse it without a copy. |
| Spain | Registered es-prose SID | Keep that reader's behavior. Match STAR and APP pages independently before proposing a generic coding/grid reuse. |
| France; United Kingdom | All three kinds registered | Complete missing forms in their existing families; validate source-specific true/magnetic geometry. |
| Sweden | Local SID/STAR coding | Reuse the existing local family; normal intake and APP remain separate proofs. |
| Belgium; Austria; Armenia | IAC; STAR; STAR respectively registered | Verify the missing kinds' actual pages first. Existing national capability does not prove a shared layout for them. |
| Estonia; Lithuania; Hungary | STAR debts in the country ledger | First compare retained STAR pages to significant-point, serial and Common grids. No match or cost is asserted before that inspection. |
| Denmark; Portugal; Finland; Latvia; Norway; Netherlands; Slovenia; Switzerland; Iceland; Georgia | Route/point intake does not establish procedure coverage | Inventory retained SID/STAR/IAC pages and coordinate annexes once, then route each layout to an existing family. Unseen pages stay unassessed. |
| Bosnia and Herzegovina | Upstream bhansa_ad AD 4 circuit prose; ENR grammar is separately pending | Preserve the heavily changed upstream reader. Its published side is not a circuit hand or an instrument procedure. Do not probe EAD: the SPEC reserves that check to the user. |
| Morocco; Algeria; Libya; Egypt; Tunisia; Turkey | No procedure-family match established by this inspection | Establish retained official source/package and actual layouts before claiming reuse. EAD availability is not guessed from geography. |
| Albania; North Macedonia; Serbia; Montenegro; Kosovo; Greece; Romania; Bulgaria; Moldova | No new procedure match established here | The same one-time original-layout inventory is required. No generic reader is promised from map proximity. |
| Canada | Registered procedure source absent in READERS | Establish the appropriate official data/document family; European PDF reuse is unproved. Keep this separate from OpenAIP aerodrome/space coverage. |

## Evidence required before a proposed integration

The author returns its exact contract, bounded inputs/output and source positions, unread constraints and named refused routes. Test an exact limit and one beyond, both directions, supported and unsupported kind, determinism and absence of base/prior-product feedback. Retain raw originals and independent replay under data/local. A source kind or coordinate is never inferred from a filename or another reader's product. Only AeroDB owns registration, assembly and map intake.

The extra Common STAR proof changes no parsing behavior and is not a second publisher source or a national completion claim. All country completion numbers remain those of EAIP_READER_COUNTRY_STATUS.md until real source/intake evidence justifies changing them.
