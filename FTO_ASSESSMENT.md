# Preliminary U.S. freedom-to-operate assessment

Prepared December 5, 2026. Responsible analyst: IP research orchestrator. Scope: both architectures, as requested by the project owner. **Preliminary technical and legal-information screening, not an attorney-issued legal opinion or clearance to commercialize.**

**Assessment: freedom to operate has not been established for either architecture.** The compartment-and-media architecture warrants priority claim mapping. A simpler monitored container presents fewer apparent feature overlaps under the assumptions below, but is not cleared. This conclusion reflects unresolved rights, incomplete product definitions and a limited search; it is not a finding of infringement.

## Designs and activities assessed

**A — Gravity-fed gated isolation system:** controlled distribution into isolated compartments, thermal monitoring, removable cassette and potentially removable isolation/suppression media. Basis: project brief and `../vape-isolation-simulator/ARCHITECTURE.md`. The simulator models cassette exchange and material dispensing, not a manufactured product. Actual lid construction, sleeve geometry, wall/vent paths, media location and deployment mechanism remain unspecified.

**B — Simpler monitored collection container:** for this comparison only, assume one undivided receptacle with temperature/fill monitoring and managed pickup, without modular internal sleeves, thermal-release pillows, X-ray analysis or a pressurized-water suppression assembly. These are analyst-defined boundaries, not an approved design. Adding compartments, liners, cooling/suppression or supplier accessories requires reassessment.

Geography: U.S. making, use, sale, offer for sale and import. Nevada is the proposed operating location, not a separate patent jurisdiction. Foreign manufacture/export rights, design patents, trademarks, software licensing, trade secrets and contractual restrictions are outside this pass. No commercial product revision, drawings, BOM, manufacturing process, servicing specification or launch date has been frozen.

## Interpretation rules

Patentability and freedom to operate are separate questions. Claims—not similar product descriptions—define the comparison. The USPTO describes infringement analysis as comparing claims with the product/process and does not provide infringement determinations. [USPTO, Managing a patent](https://www.uspto.gov/patents/basics/manage), updated October 20, 2025; retrieved December 5, 2026.

Literal infringement requires every limitation of at least one claim. Nonliteral equivalents and prosecution-history limits can alter the analysis. An apparent missing feature is therefore a screening observation, not a legal safe harbor. [WIPO judicial guide, U.S. infringement](https://www.wipo.int/patent-judicial-guide/en/full-guide/united-states/10.5.2), publication date not supplied; retrieved December 5, 2026.

All claim summaries below are selective paraphrases. They identify issues for a full limitation-by-limitation chart; they are not complete claim constructions. “Not specified” does not mean “absent.” No opinion on validity, enforceability, equivalents, indirect infringement or available licenses is reached.

## Claim-to-design screening

### Redwood — U.S. publication US20250065162A1

Application 18/809,874, published February 27, 2025; Google labels it pending. Current official prosecution status and operative claim text were not verified. These are published application claims, not treated as issued rights. [Publication and claims](https://patents.google.com/patent/US20250065162A1/en), retrieved December 5, 2026.

| Claim | Selected combination | Architecture A | Architecture B, as bounded above |
|---|---|---|---|
| 1 | Lidded collection cavity, retained modular battery insert, overhead pillows deploying suppressant during a thermal event | Cassette overlap possible; lid/pillow mechanism unspecified | Modular insert and pillows assumed absent |
| 8 | Modular insert; dual walls, offset vents and intervening filter forcing gas through it | Wall/vent/filter arrangement unspecified | Modular insert assumed absent; wall details still unspecified |
| 15 | Lidded cavity, modular insert with battery sleeves configured against inter-sleeve heat/flame spread, surrounding suppressant | Priority comparison: compartment cassette and material placement may approach this combination | Modular sleeves and surrounding suppressant assumed absent |

**Assessment:** A needs detailed claim mapping, especially claim 15. Omitting overhead pillows alone does not address independent claims 8 or 15. B has apparent distinctions only if its assumed exclusions remain true. Neither assessment establishes noninfringement. Changes during prosecution may matter.

### Redwood — WO2025043120A1 family lead

Published February 27, 2025. The record links U.S. application 18/809,874. Its displayed “Ceased” PCT status does not establish the status of that separate U.S. application or all family rights. Treat it as a family/search lead, not a U.S. grant or proof of clearance. [PCT publication](https://patents.google.com/patent/WO2025043120A1/en), retrieved December 5, 2026.

### Fike — issued U.S. system patent US11581601B1

Grant publication February 14, 2023; Google labels it active. Official maintenance, ownership, terminal disclaimers and post-grant events remain unchecked. [Publication and claims](https://patents.google.com/patent/US11581601B1/en), retrieved December 5, 2026.

| Claims screened | Selected limitation group | A | B |
|---|---|---|---|
| Independent claims 1, 3, 4, 6, 8, 10, 13 and 14 | Water reservoir plus connected gas-propellant tank; nozzle/conduit delivery to rack-held battery modules; additional control/configuration limitations vary | This assembly is not specified | Assumed absent |
| Claim 1 example | Fan control linked to water-flow initiation and elapsed time | Not specified | Assumed absent |

**Assessment:** Neither current description identifies the required pressurized-water arrangement. That is a conditional distinction, not a complete noninfringement opinion. Dependent claims and other independent limitations require final-design mapping. Adding active water suppression changes this comparison; a different application size alone would not resolve it.

### Fike — issued U.S. method patent US12665244B2

Application 18/154,960; grant publication June 23, 2026; divisional of the earlier Fike application. Google labels it active; official status remains unverified. This additional grant was absent from the initial discovery register. [Publication and claims](https://patents.google.com/patent/US12665244B2/en), retrieved December 5, 2026.

| Independent claim | Selected steps | A | B |
|---|---|---|---|
| 1 | Supply tank/propellant/nozzle system to rack-held modules; deliver water on thermal detection; detect discharge, time it and activate exhaust fans | No such operating sequence specified | Assumed absent |
| 2 | Similar water delivery; detect discharge-related tank-level change and activate exhaust fans | Not specified | Assumed absent |

**Assessment:** Operation and service instructions also need review, not just hardware. The assumed designs do not describe this water/fan sequence. No clearance is inferred for other methods or variants.

### WesortAI / Fraunhofer — U.S. publication US20260034566A1

Application 19/357,587, published February 5, 2026; Google labels it pending. Official prosecution and amended claims were not obtained. [Publication and claims](https://patents.google.com/patent/US20260034566A1/en), retrieved December 5, 2026.

| Claim | Selected limitations | A | B |
|---|---|---|---|
| 1 | Conveyed material, X-ray radiography and AI recognition using specified radiographic information | Gravity transport alone does not supply X-ray/AI features; not specified | Assumed absent |
| 15; 16 | Multi-energy radiography recycling method; corresponding computer program | Not specified | Assumed absent |
| 5 | Text appears to omit an explicit dependency while referring to processor/features | Requires specific claim-construction/prosecution review | Same unresolved drafting issue |

**Assessment:** Claims 1, 15 and 16 show an apparent technical distinction for designs without X-ray analysis. Do not extrapolate that observation to claim 5, all amended claims or all sorting patents. Gate/flap similarity alone is insufficient to determine coverage.

## Status and search limits

Official Patent Center access failed for the three originally identified U.S. applications; WIPO access also failed. Detailed attempts and source observations are retained in `research/fto_status.json`. Google status labels are expressly qualified by that provider and are not official legal determinations. Official status verification remains a blocked follow-on task. Current maintenance payments and complete prosecution histories were not retrieved.

This pass revisited the three initial publications, followed the Redwood U.S. counterpart and Fike divisional, and screened selected claims. It is not an exhaustive search of active/pending U.S. rights, continuations, reissues, litigation, classifications, unindexed documents or unpublished filings. Material formulations, packaging, sensor/control software and collection/service methods need additional searching. No inference of clearance follows from a missing search result. Potential provisional-rights issues for published applications require counsel review; pending applications are not treated here as ordinary issued exclusionary rights.

## Conditional design considerations

For A, freeze cassette/sleeve geometry, suppressant placement, lid/access details and vent/filter paths before assessing alternatives. For B, document whether supplied packaging or a removable liner could change the assumed absence of modular inserts. A purchased component or vendor safety claim is not evidence of a license covering the assembled venture system.

Explore engineering alternatives with counsel and safety specialists together. Do not remove a safety feature merely to improve a patent comparison. No proposed modification is represented as a validated design-around. Any design change must also preserve the separate safety, regulatory and recycling gates.

## Required work before a counsel-issued opinion

1. Freeze both product specifications and intended activities, including manufacturing and servicing; provide drawings, materials and software/control descriptions.
2. Retrieve official U.S. family, ownership, maintenance and prosecution records; identify currently issued and pending claims, including the additional Fike grant.
3. Expand the search and produce complete claim charts; address construction, equivalents, prosecution estoppel, validity only where supported, and relevant indirect/provisional-rights issues.
4. Have U.S. patent counsel evaluate each architecture and any design alternatives or license scope, with an explicit dated conclusion and stated assumptions.

The existing patent-counsel inquiry remains an unsent draft. No firm was engaged, contacted or paid. This assessment can support that engagement; it cannot be relabeled as a counsel-issued opinion. The platform's IP requirement remains open.
