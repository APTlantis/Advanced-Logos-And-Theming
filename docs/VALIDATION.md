# Current validation and evidence limits

## Component semantic mappings — 2026-12-05

Four fresh palettes cover SiYuan, website, Typora, Markdown, and editable SVG. Each adapter exports the component declaration or paint inventory in `tokens.json`. Chromium checked the chosen CSS bindings, website button state precedence, and all authored SVG paint occurrences. The SiYuan browser check composed installed 3.8.12 stylesheets with the generated theme. Native SiYuan activation, Typora editing, and native SVG editor import remain outside this pass. [Pilot index](../../../THEME-OUTPUTS/pilot/component-semantic-mapping-2026-12-05/index.html) · [Evaluation record](../../../EVALUATIONS/records/component-semantic-mapping-2026-12-05/report.md)

## Extensible native semantic mappings — 2026-12-05

Four fresh palettes exercise Mermaid, KMind Zen, Prism, and both CodeMirror adapters, with Markdown as a control. The native engine evidence covers Mermaid’s effective overrides and fallback colors, KMind Zen 0.46.0’s published variant validator, Prism’s computed token colors, and CodeMirror’s search state and syntax bindings. [Pilot index](../../../THEME-OUTPUTS/pilot/native-extensible-mapping-2026-12-05/index.html) · [Evaluation record](../../../EVALUATIONS/records/native-extensible-mapping-2026-12-05/report.md)

## Fixed native semantic mappings — 2026-12-04

Five fresh Windows Terminal and PowerPoint pilots pass all declared contrast checks and reproduce byte-for-byte. The comparison records canonical preservation, the old and revised native assignments, and 70 matching adaptations across the other 14 targets. The focused pipeline, naming, and converter suite passed all 32 tests. [Before-and-after pilot](../../../THEME-OUTPUTS/pilot/native-semantic-mapping-2026-12-04/index.html) · [Evaluation record](../../../EVALUATIONS/records/native-semantic-mapping-2026-12-04/report.md)

Portable Windows Terminal 1.25.3131.0 returned the expected 16 ANSI colors, default foreground and background, and cursor color in all five sessions. Selection rendering remains unverified. PowerPoint 16.0 build 20326 opened five PPTX files, five POTX files and five link/accents fixtures read-only with repair disabled. It exposed the expected colors and internal link targets. The followed color was rendered explicitly, and the transition after clicking a link was outside this check.

**2026-12-03 ImageMagick crash diagnostics:** Reproduced the reported bare `Error:` with `assets/sources/TrueGen2/aptlantis-mermaid-v1-logo.png`. The first executable on PATH, `C:/Program Files/ImageMagick-7.1.2-Q16/magick.exe`, exits `3221226505 (0xC0000409)` during PNG identification with empty stdout/stderr. The separately installed Q16-HDRI executable reads the same source successfully. Extraction now reports the operation, executable, exit status and diagnostic fallback. All 25 focused pipeline/converter tests pass outside the sandbox with Q16-HDRI first on the process PATH, including a regression for silent failure and stdout/stderr diagnostics. The requested fresh `output/TrueGen2/aptlantis-mermaid-v1` run completed across all sixteen targets with zero declared contrast failures; all 152 manifest artifact hashes verify, and preserved source SHA-256 matches `b24a1f37d82f7bf1d9c3aad3871d32385dcfa07cdf8c67f3d130ef492e1fb987`. The real failing executable now produces the full diagnostic on stderr and in the JSON envelope, exits 1 and leaves no output directory. No system PATH change or installation was needed; native application acceptance remains pending. Discovery paths/priorities, identity, ownership and parent/root registrations are unchanged, so the read map and parent records need no update.

**2026-11-23 direct threshold flag:** `generate`/`import` accept `--surface-chroma-threshold .035` with `--surface-chroma .25`. All 37 focused surface/SiYuan/pipeline/converter tests pass outside the sandbox, including exact disabled output bytes, unrelated target isolation and invalid-threshold guards. A Julia CLI import matches the previously compared soft-ceiling tokens exactly. [Evidence](../evidence/surface-chroma-2026-11-23-threshold-cli.json). Previous comparisons remain unchanged; no native acceptance or publication is claimed.

**2026-11-23 illustrative soft ceiling:** Five additional outputs use T=.035, k=.25, preserving chroma at/below T and compressing only the excess above it. All 20 previous outputs and the source collection remain unchanged. All five new outputs have zero new declared contrast failures and preserve measured hierarchy; Chromium checks pass for all 25 specimens. Some requested changes quantize to the original hex values, including all apt-Codex surfaces. [Comparison](../pilot/surface-chroma-2026-11-23-soft-ceiling/index.html), [evidence and precise formula](SURFACE-CHROMA.md). Native preference remains unassessed.

**2026-11-23 apt-Codex extension:** The supplied `Y:/THEME-OUTPUTS/apt-Codex/siyuan/` adds a fifth comparison theme with its audited original plus c75/c50/c25 levels. All 12 original SiYuan files and all existing theme artifacts are byte-preserved; previous collection/source trees remain unchanged. Each Codex level has 179 declared checks, zero contrast failures and preserved surface lightness order. Browser checks pass for all 20 specimens in the new collection. [Comparison](../pilot/surface-chroma-2026-11-23-codex/index.html), [extension evidence](../evidence/surface-chroma-2026-11-23-codex/acceptance.json). Native visual judgement remains pending.

**2026-11-22 surface chroma experiment:** 35 focused tests pass outside the sandbox; all 373 files of a default 16-target Julia import match pre-change output. The 16 final variants (Julia, CoffeeScript, Bash, published marketplace BlueSlate 1.0.0 control) have zero new declared contrast failures and preserve measured lightness order without identical-hex collapse. Offline Chromium checks pass for all 16 specimens and mobile comparison layout. [Acceptance](../evidence/surface-chroma-2026-11-22/acceptance.json), [contract and limits](SURFACE-CHROMA.md). Native visual preference/import/rendering remains pending. Existing source runs and public copies remain unchanged; no parent/root registration update is needed.

**2026-11-21 Mermaid addition:** 32 focused tests passed outside the sandbox. The first sandbox run passed 28 of 29 pipeline/converter/naming tests; PowerPoint metadata repair encountered the sandbox's hard-link `WinError 5` and passed outside it. All three new Mermaid tests passed. Five source fixtures parsed and rendered with the local bundled Mermaid runtime in Chromium, without external requests; visual review checked flowchart branching, sequence messages, class relationship, state progression and ER entities. The final installed wheel produced the same 16 target files as source generation. [Acceptance](../evidence/mermaid-acceptance-2026-11-21.json), [native contract and renderer limits](MERMAID-TARGET.md). Native host import/rendering remains pending. Historical runs, artwork, archives and public copies were preserved. Parent manifests and the D-drive index need no changes: identity, ownership, registration and roots are unchanged.

2026-11-08 semantic token constraints: 44 focused pipeline, converter, SiYuan,
Typora, website, KMind and browser-theme tests passed outside the managed
sandbox. The first sandbox run encountered the PowerPoint repair hard-link
`WinError 5`; the outside-sandbox run passed that check. New regression cases
check exported RGB contrast and the 0.385 text lightness delta across hues and
targets, 0.70 high-lightness hover chroma requests, and canonical immutability.
The [current output contract](OUTPUT-REFERENCE.md#semantic-text-constraints--2026-11-08)
records the exact scope. Existing runs and public assets were not regenerated;
native theme import/rendering was not performed. Parent/root registrations and
discovery priorities remain unchanged.

The [2026-11-02 refinement acceptance](../evidence/theme-refinement-2026-11-02/acceptance.json) records KMind compatibility, scoped SiYuan styling, the three-theme pilot, preservation checks, and source/browser/installed-wheel gates. Native application import/apply/rendering remains pending. The [2026-10-25 stabilization acceptance record](../evidence/stabilization-2026-10-25.json) remains the stabilization verification index. It separates the original 59-test baseline, complete generation/import hash comparisons, current regression tests, installed-wheel resource/use checks, actual SESM validation and offline browser rendering. Earlier evidence below remains attached to its original source/artifacts.

Real tracing fidelity, native SVG editor import and downstream application acceptance are not established by static, stub or browser checks. No theme installation/activation, public asset changes or publication occurred. [Stabilization findings](STABILIZATION-AUDIT.md).

<details><summary>Historical validation entries</summary>

All counts and uses of “current” below refer to their original dated entries.

Version-aware naming implementation and local validation: [acceptance record](../migration/version-naming-acceptance-2026-10-18.json). This changes future generation/import only; dated runs, public copies and native acceptance remain separate.

## Complete Atlas collection - 2026-10-16

[Current acceptance](../migration/chromatic-atlas-collection-acceptance-2026-10-16.json): 19 runs, 608 canonical colors, 10,583 exported tokens, 342 data source receipts and 171 copied offline examples. Copied examples preserve 5,548 local dependency files. The original 13-theme pilot and its dated evidence are preserved separately. No source outputs are regenerated.

## Typora diagram defaults — 2026-10-25

[Acceptance record](../migration/typora-diagrams-acceptance-2026-10-25.json) records 25 passing focused tests (3 Typora, 17 pipeline, 5 converter), a fresh Typora-only Black-Gold import with 40 tokens and zero declared contrast failures, verified v2 artifact hashes and unchanged canonical IDs/colors and adapted tokens. All 379 files in the source Black-Gold output and historical Typora pilot match their before-run hashes. [Test log](../migration/typora-diagrams-tests-2026-10-25.txt).

The existing Chromium checker passed at 1440/900/390 pixels, covering table alignment/layout, clipping, overflow, images, text contrast and absence of external requests/errors. Diagram fixtures display source in the browser simulation; native diagram rendering and export behavior remain pending. Initial Windows sandbox file-access and browser-launch failures were resolved using workspace temporary files and unsandboxed verification. No installation, activation or publication occurred. Discovery paths/priorities, project identity and parent/root registrations are unchanged; the read map and parent records need no update. [Contract and native checklist](TYPORA-REVIEW.md).

## Chromatic Atlas local pilot - 2026-10-16

[Acceptance evidence](../migration/chromatic-atlas-acceptance-2026-10-16.json) records source receipts, the 51-method suite, actual browser interactions and installed-wheel offline generation. The local snapshot has 13 palettes, 416 canonical colors and 7,241 exported tokens. No source palettes, existing outputs or public assets were regenerated. This is a read-only local exploration pilot, with no native application acceptance or publication claim.

## Markdown and CodeMirror extension — 2026-10-16

[Acceptance record](../migration/browser-themes-acceptance-2026-10-16.json) records the current 44-method suite, eight browser scenarios across Black-Gold/Ada, the installed-wheel offline generation check and preservation results. Both pilots have zero declared contrast failures. [Contract](MARKDOWN-EDITORS.md). Browser checks cover actual parsing and interactive editor instances, not downstream application acceptance. Existing public outputs remain unchanged; no installation, activation or publication occurred.

## Kmindz extension — 2026-10-14

The 40-method suite passed; the BlackGold pilot preserved canonical IDs/colors and recorded zero declared contrast failures. Wheel build, bundled-template byte checks, and isolated wheel resource loading passed. Original source hashes match their before-run receipt; existing hosted runs were not regenerated. See [acceptance evidence](../migration/kmindz-acceptance-2026-10-14.json) and [target contract](KMINDZ-TARGET.md). Native import/rendering, dark-only import acceptance, timestamp handling, installation, and publication remain pending or not performed.

# Validation and evidence limits

## 2026-10-11 — Typora Markdown

[Acceptance evidence](../migration/typora-markdown-acceptance-2026-10-11.json): 35 focused tests, Chromium at three widths and isolated wheel generation passed. Original Black-Gold output hashes, canonical palette and SiYuan CSS are unchanged. Typora colors/origins match; import-only legacy-family metadata is recorded separately. Native Typora acceptance is pending; print/PDF is deferred. No installation, activation or publication occurred.


Evaluator preparation, **2026-10-10**: [read map](../PROJECT-READMAP.toml), [starting context](EVALUATOR-START.md) and [fresh preflight evidence](../migration/evaluator-preflight-2026-10-10.json). Current source contains eleven defaults and 32 test methods. The preflight checks documentation, actual evaluator collector selection, manifest schema, CLI contract and focused tests. It does not rerun browser/Agg/native application/hosting checks or supply an evaluator verdict. Historical counts below retain their dated scope.

Website target, 2026-10-09: fresh D, CoffeeScript and Assembly imports retain canonical 32 RGB/IDs and all existing output bytes, emit 89 named tokens within the 112 budget, and pass declared contrast checks. Chromium checks desktop/mobile pages, actual visible text contrast and specimen interactions; visual suitability is pending operator review. Evidence: `migration/website-target-acceptance-2026-10-09.json`; contract: [WEBSITE-TARGET.md](WEBSITE-TARGET.md). No public theme assets or production integration changed.

The [testing reference](TESTING-REFERENCE.md) explains all 32 current methods, additional browser/Agg/packaging/native gates, their purpose and limits, safe command recipes and prioritized proposed coverage. The [output reference](OUTPUT-REFERENCE.md) defines the artifacts those checks inspect. Documentation recipes are not new test-run evidence; dated results below retain their original scope.

The separate [documentation reference check, 2026-10-09](../migration/documentation-reference-check-2026-10-09.json) records source/document hashes, 135 resolved local links/anchors, all ten target budget/count rows, the exact 29-method inventory, a fresh passing focused suite and command-contract lint. This is documentation/static verification; browser, Agg, native opening and hosted delivery were not rerun for this documentation change.

## SVG quality extension — 2026-10-09

The fresh `pilot/svg-quality-2026-10-09` run contains six 1200×800 compositions with unchanged canonical RGB/IDs, source bytes and zero declared contrast failures. All **29 focused tests** passed, including SVG contract tests for local references, unique IDs, accessible title/description, no active/external/raster content, token-only paint/gradient stops, minimum budgets, deterministic output and unchanged chart canvas dimensions. Offline Chromium checks text bounds and overlapping label boxes, all six loaded gallery images, exact downloads and 390-pixel layout. All six PNG previews were visually reviewed. Isolated installed-wheel SVG generation was verified separately. Measured commands, results and hashes: `migration/svg-quality-acceptance-2026-10-09.json`.

Illustrator, Inkscape, Office import, font substitution, printing/PDF export and importer treatment of symbols/patterns/clips/gradients remain unverified. Text/mark token checks do not establish contrast for decorative textures or opacity effects. Previous pilots and hosted outputs are preserved. Parent/root discovery records need no update because ownership, identity and roots are unchanged.

## Syntax and chart quality pass — 2026-10-09

`migration/visual-quality-acceptance-2026-10-09.json` records the fresh Black-Gold local pilot. All **26** focused pipeline/converter tests passed outside the Windows sandbox after its temporary-file restrictions prevented execution. New coverage checks Prism resource hashes and dependency order, substantial source examples, escaping, CSS variable declarations, deterministic chart dimensions and plotted SVG values. Existing tests retain canonical immutability, budgets, contrast, overwrite guards and converter preservation.

Chromium checked twelve real Prism grammars and three authored charts with HTTP/HTTPS blocked. Evidence covers computed token colors, exact source downloads, preserved code text, no executable sample scripts, keyboard navigation, narrow layouts, all 96 heatmap table values and a readable JavaScript-disabled fallback. Matplotlib 3.11.2/Agg rendered three PNG/SVG pairs, asserted values against the fixture, loaded the style without diagnostics and checked text/legend/colorbar bounds. Screenshots were visually reviewed; the line legend was moved outside the plot.

The built wheel contains all 31 vendor/source resources with matching bytes. `tools/verify_visual_package.py` verifies the wheel, isolated installation and strict generation from that installed package. The runtime needs no Node or network; Matplotlib remains optional. Fresh pilot paths and repeatable commands: `docs/VISUAL-TARGETS.md` and the acceptance record. Earlier evidence below remains historical. No native theme installation, editor acceptance or hosted-output regeneration is claimed by this pass. Parent and root navigation need no update because identity, ownership and discovery roots are unchanged.

## Earlier evidence

The SVG/Prism/Matplotlib extension is covered by the same 20 focused pipeline/converter tests, expanded for ten default targets, SVG paint provenance, scale ordering, required budgets and deterministic regeneration. All passed outside the sandbox after temporary-directory restrictions blocked the first run. `migration/visual-target-acceptance.json` records the separate Black-Gold pilot, browser checks and Matplotlib Agg rendering. [Visual contracts](VISUAL-TARGETS.md) state the limits; application editor import and Prism grammar integration remain pending.

Date: 2026-10-08, America/New_York.

Alacritty, Notepad++ and Sublime Text exporters are covered by the 20-test focused pipeline/converter suite, including native TOML/XML/JSON parsing, canonical immutability and deterministic default regeneration with all seven targets. Tests passed outside the Windows sandbox after sandbox filesystem restrictions blocked temporary path resolution. See `migration/editor-target-acceptance.json` and [editor contracts](EDITOR-TARGETS.md). Native loading, installation and rendering of these three targets remain pending; existing pilot and historical acceptance records remain unchanged.

PowerPoint's reported repair warning was reproduced in native PowerPoint with repair disabled. The malformed timestamp QName in `docProps/core.xml` was corrected without changing slide, theme or workbook parts. All six repaired current decks and a fresh exporter run opened and rendered in native PowerPoint without repair, retaining four slides, one table and one chart. See `migration/powerpoint-metadata-repair.json`. This extends the earlier static evidence; chart editing/save/reopen and application installation remain unverified.

The dark-surface regression fix is recorded in `migration/dark-surface-regression.json`. The prior `pilot/zig-dark` output remains intact; `pilot/zig-surface-fix` contains a separate corrected run with its previous canonical palette as the comparison. Canonical palette changes apply only on new image generation; importing an existing palette preserves its colors while applying the revised background mapping. Existing output collections require explicit regeneration. Coverage scores may worsen when redundant near-black shades are removed; they are not an aesthetic ranking.

The pilot source is the preserved `assets/sources/apt-zig-dark-16bit-logo.tif`. Its comparison palette is `assets/references/Aptlantis-Black-Gold/palette.toml`. Native files, reports and source hashes are in `pilot/zig-dark`.

Focused tests cover observed-color selection, NumPy/ColorAide conversion agreement, opacity handling, monochrome and insufficient-color inputs, hue-preserving gamut mapping, semantic overrides, target budgets, canonical immutability, import, deterministic regeneration, strict-mode findings, overwrite safeguards, JSON/XML/CSS parsing and SiYuan package contents. Converter tests cover ICO frames, SVG dimensions/raster preservation, collision safety and explicit tracing. Tracing integration is exercised with a stub; actual VTracer tracing remains unverified.

The separate SESM suite covers preview, config precedence, schema errors, preservation outside metadata and replacement/duplicate handling. The canonical safe-profile validator is a separate gate. Migration archives are restored completely and hashes checked for every file, including Git history and differing source versions.

`migration/acceptance.json` records final commands and results. Passing static and browser-report checks does not prove native application import, installation, application rendering, marketplace acceptance or release readiness. No themes are installed or published by this work.

The later PowerPoint sample-deck extension is recorded separately in `migration/powerpoint-sample-acceptance.json`. Tests compare embedded theme values against the standalone XML, check four slides, native table and chart objects, workbook cells, scheme references and deterministic deck bytes. The skill's package/layout/chart-workbook/font validators and Artifact Tool import/render review are separate from opening and editing the deck in native PowerPoint, which remains pending. Historical migration evidence is preserved.

The 2026-10-09 PowerPoint template replacement preserves the supplied 23-slide/14-layout reference under `apt_theme/templates`, emits PPTX and POTX, and removes the generation dependency on Node/Codex. Current contract: `docs/POWERPOINT.md`; measured evidence: `migration/powerpoint-template-acceptance.json`. Earlier four-slide checks and hashes remain dated historical evidence. Restore the template by its recorded SHA-256; regenerate into a fresh run. Parent registration and root navigation need no change because identity, ownership and discovery paths are unchanged.
## Output naming - 2026-10-16

[Acceptance record](../migration/output-naming-acceptance-2026-10-16.json): 55 tests passed, including two-theme/fifteen-target flat-name uniqueness, byte/hash equality, collision rejection and native SiYuan ZIP entry preservation. [Fresh Ada sample](../pilot/output-naming-2026-10-16/ada/review.html) generated all fifteen targets with zero declared contrast failures. Initial sandbox runs were blocked by Windows path-resolution permissions; the passing suite ran outside the sandbox using workspace temporary files. Native applications and browser rendering were not rerun. Existing generated/public runs and recovery archives were not modified.



</details>
