# Current command contract

`generate`/`import` optionally accept `--surface-chroma K` (finite `0..1`, default `1` bypass). Non-default values require SiYuan among the targets and condition only eligible SiYuan surfaces; other targets, streams, strict-mode failures and collision safeguards retain their contracts. [Experiment and comparison helper](SURFACE-CHROMA.md).

Add `--surface-chroma-threshold T` (finite, nonnegative) to preserve C at/below T and apply the multiplier only above T: `C_new = T + K*(C-T)`. The compared settings are `--surface-chroma .25 --surface-chroma-threshold .035`. Omitted threshold means uniform scaling; K=1 retains exact bypass. Threshold options require SiYuan among selected targets. Enabled soft-ceiling settings are included in the run summary; processing failures/strict-mode statuses retain their existing behavior.

Package **0.1.0**, reviewed **2026-11-21**. Commands are `generate`, `import`, `atlas` and `finish`. The authorized [Mermaid addition](MERMAID-TARGET.md) brings defaults to sixteen. Existing generate/import/Atlas streams, exit statuses and overwrite behavior remain unchanged. [Architecture](ARCHITECTURE.md).

Both generation entry points accept `--theme-version {1,2,3,4,5}` and require consistent identity evidence. Resolve actual target files through `run.json.artifact_manifests`; [OUTPUT-NAMING.md](OUTPUT-NAMING.md) supersedes historical generic target filenames and compatibility-copy examples below. Run-root filenames and required native package members retain their documented fixed names.

`apt-theme finish PLAN.toml --output DIRECTORY [--write] [--json]` previews explicit selections by default and writes only to a fresh destination. It supports embedded raster, explicit tracing and native palette geometry with independently governed SESM integration. Its tool-path flags, metadata validation, warnings and recovery are defined in [SVG-FINISHING.md](SVG-FINISHING.md). It adds no theme target or automatic generation step.

Generate/import use exit 0 for completion, 1 for processing failure and 2 for completed strict contrast failure; argparse also uses 2 for syntax errors. Atlas/finish use 0 for completion and 1 for processing failure. JSON stdout is one CTS envelope; errors/progress use stderr. Schema success, safe profile, browser previews and native acceptance remain distinct.

<details><summary>Earlier command documentation and dated extension notes</summary>

The following records retain their original dated scope. Generic target filenames are logical/native roles; older target counts and copy conventions do not override the current contracts above.

Both `generate` and `import` accept `--theme-version {1,2,3,4,5}`. Recognized prefix/source evidence must agree; unknown versions require the flag and conflicts fail before extraction. Output directories do not establish identity. New target filenames and `run.json.artifact_manifests` follow [OUTPUT-NAMING.md](OUTPUT-NAMING.md); package version and existing stream/exit/overwrite contracts remain unchanged.

Atlas command (2026-10-16): `apt-theme atlas COLLECTION --output DIRECTORY [--include PATTERN ...] [--overwrite] [--json]` builds a read-only offline collection snapshot. The original 2026-10-16 default included immediate `apt-*` and `dnf-*` children; the current default includes all five prefixes. JSON uses the existing CTS envelope, progress remains on stderr, errors return 1 and a completed snapshot returns 0. Warnings identify missing optional records. [Contract](CHROMATIC-ATLAS.md). Existing generate/import behavior and fifteen default targets remain unchanged.

Current targets (2026-10-16): fifteen defaults. Added `markdown,codemirror5,codemirror6`, each independently selectable using `--targets`; existing target identifiers, streams, exit codes and overwrite safeguards are unchanged. See [native/browser contracts](MARKDOWN-EDITORS.md).

# apt-theme command contract

Version: 0.1.0. Input: one image (`generate`) or 32-color TOML (`import`). Output: explicitly named directory.

Every selected target emits `<prefix>-<theme>-<target>-palette.toml` and `...-swatch.png` using its resolved artwork generation identity. Both commands emit actual target tokens, provenance and canonical/derived labels; the full canonical 32 remain independent. `run.json.artifact_manifests` indexes authoritative filenames and hashes. The review page links the files; existing runs remain unchanged. See [OUTPUT-NAMING.md](OUTPUT-NAMING.md).

## Invocation

`apt-theme {generate|import} INPUT --output DIRECTORY [--name NAME] [--targets windows_terminal,siyuan,typora,powerpoint,alacritty,notepad_plus_plus,sublime_text,svg,syntax_highlighting,data_visualization,website] [--config TOML] [--compare TOML] [--overwrite] [--strict] [--json]`

The `powerpoint` target writes `<slug>.xml` (12 Office color slots), `<slug>-sample.pptx` (the supplied 23 editable slides), `<slug>-template.potx` (the same slides and 14 layouts), and `template-provenance.json`. It adapts the hash-verified bundled reference using Python ZIP/XML handling, with no Node.js/Artifact Tool generation dependency. A missing or modified reference is a processing error (exit 1). Generation does not open or install it. See [POWERPOINT.md](POWERPOINT.md).

PowerShell launcher: `Invoke-AptTheme.ps1` forwards arguments and exit codes. `Setup.ps1` installs only a project-local environment. Generation never downloads dependencies or modifies installed themes.

## Streams and exit codes

Progress and errors use stderr. Human completion or the `--json` run summary uses stdout. Exit 0: generation completed, possibly with review findings. Exit 1: processing/input/configuration failure. Exit 2: strict-mode contrast failure after writing all completed artifacts. Argparse also uses 2 for invalid command syntax.

Machine output uses the CTS envelope (`status`, `tool`, `version`, `data`, `warnings`, `errors`). Its `data` summary schema is `aptlantis.theme-run.v1`, with name, variant, source SHA-256, targets, contrast-failure count, semantic findings and explicit native-acceptance/installation status. JSON stdout has no progress text. Processing failures also emit an error envelope when `--json` is selected.

Image extraction reports the ImageMagick operation, executable selected by `PATH`, and decimal/hex exit status on subprocess failure. Diagnostics prefer stderr, then stdout, with an explicit fallback when both are empty. This also reaches the JSON error message. A silent native crash must not appear as a bare `Error:`. Use `Get-Command magick -All` to inspect competing Windows installations; test the chosen executable on the actual input before placing its directory first on the current session's `PATH`.

## Outputs and compatibility

Canonical TOML uses `[theme]` and `[palette.canonical]`, with per-color hex, RGB, OKLCH and population weight. `semantics.json` is separate. Original source bytes and SHA-256 are retained. Application tokens and validation are JSON. The HTML report embeds artwork and needs no network connection.

The existing `syntax_highlighting` target now emits `prism.css`, twelve `syntax-<language>.html` pages, a themed `examples.html` index, bundled Prism 1.30.0 runtime/grammars/license/hash manifest under `vendor/prism`, and preserved examples under `sources`. `syntax-example.html` remains the JavaScript compatibility entry. Grammar execution occurs in the browser; generation needs no Node or network access. `tokens.json` lists the twelve primary example pages.

The existing `data_visualization` target retains its style, scales, SVG filenames and `example-data.json` value keys (`categories`, `bars`, `lines`, `heatmap`, `illustrative`). Added label/pattern metadata supports 12 bars, six 24-point lines and an 8×12 heatmap. `heatmap-values.html` supplies exact values. The optional Matplotlib renderer consumes the same data and writes separate PNG/SVG renders and evidence. Native import and host integration remain separate gates; see [visual contracts](VISUAL-TARGETS.md).

The existing `svg` target emits six 1200×800 compositions plus a themed offline gallery. The original `technical-flow.svg`, `editorial-infographic.svg` and `orbit-map.svg` names remain; `icon-sheet.svg`, `wayfinding-map.svg` and `product-illustration.svg` add broader vector uses. `tokens.json` lists all six examples. XML geometry, text, local symbols and presentation paints remain editable. CLI arguments, budgets and canonical palette contracts are unchanged.

TOML configuration accepts `[profiles]`, `[extraction]`, `[semantics]` and `[overrides]`. Semantic settings are `background_mode = "identity"` (default) or `"darkest"`, and `background_lightness = 0.20` (range .12–.32). Explicit background overrides take precedence and participate in foreground/secondary-text mapping. Canonical selection coalesces the near-black sRGB noise floor when enough observed alternatives remain. Imports preserve the supplied canonical values. Re-generation can change canonical IDs; review ID-based overrides when changing images or selection versions. Existing outputs are not automatically rewritten.

The new canonical format does not masquerade as the old language-template format with positional semantic sections. Import accepts the old grouped palette structure, UTF-8 BOM, hex/RGB/OKLCH representations and references; exactly 32 entries are required. Hex is authoritative. Legacy scripts and their original contracts remain archived.

## Write behavior and recovery

Existing directories require `--overwrite`; non-pipeline nonempty directories are rejected. The source cannot live under the output. Build in a sibling staging directory, then replace the completed run. A failed replacement restores the previous output. No partial artifacts are published on processing failure. The previous generated run is removed after successful replacement; retain revisions with different output directories.

## Examples

`apt-theme generate logo.tif --theme-version 1 --output output/dark --strict`

`apt-theme import palette.toml --theme-version 1 --output output/import --targets windows_terminal --json`

`apt-theme generate logo.tif --theme-version 1 --output output/review --compare previous.toml --config profiles.toml`

Editor contracts are in [EDITOR-TARGETS.md](EDITOR-TARGETS.md). SVG/Prism/Matplotlib contracts, examples, budgets and acceptance limits are in [VISUAL-TARGETS.md](VISUAL-TARGETS.md). The [website contract](WEBSITE-TARGET.md) defines scoped browser CSS and offline specimens. All eleven targets are generated by default. Matplotlib is needed only for the optional validation renderer, never during generation.


</details>
