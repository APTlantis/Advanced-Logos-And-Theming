<p align="center">
  <picture><source media="(prefers-color-scheme: dark)" srcset="https://shieldcn.dev/header/dots.svg?title=Logos%20and%20Theming&amp;subtitle=Turn%20original%20artwork%20into%20palettes%20and%20application%20themes&amp;logo=false&amp;theme=slate&amp;font=geist&amp;mode=dark" /><img alt="Logos and Theming | Turn original artwork into palettes and application themes" src="https://shieldcn.dev/header/dots.svg?title=Logos%20and%20Theming&amp;subtitle=Turn%20original%20artwork%20into%20palettes%20and%20application%20themes&amp;logo=false&amp;theme=slate&amp;font=geist&amp;mode=light" /></picture>
</p>

<p align="center">
  <a href="#setup-and-theme-generation"><picture><source media="(prefers-color-scheme: dark)" srcset="https://shieldcn.dev/badge/Setup-Generation-64748b.svg?variant=secondary&amp;theme=slate&amp;font=geist&amp;mode=dark" /><img alt="Setup | Generation" src="https://shieldcn.dev/badge/Setup-Generation-64748b.svg?variant=secondary&amp;theme=slate&amp;font=geist&amp;mode=light" /></picture></a>
  <a href="#existing-theme-targets"><picture><source media="(prefers-color-scheme: dark)" srcset="https://shieldcn.dev/badge/Exports-Target%20formats-64748b.svg?variant=secondary&amp;theme=slate&amp;font=geist&amp;mode=dark" /><img alt="Exports | Target formats" src="https://shieldcn.dev/badge/Exports-Target%20formats-64748b.svg?variant=secondary&amp;theme=slate&amp;font=geist&amp;mode=light" /></picture></a>
  <a href="../../THEME-OUTPUTS/README.md"><picture><source media="(prefers-color-scheme: dark)" srcset="https://shieldcn.dev/badge/Runs-Theme%20Outputs-64748b.svg?variant=secondary&amp;theme=slate&amp;font=geist&amp;mode=dark" /><img alt="Runs | Theme Outputs" src="https://shieldcn.dev/badge/Runs-Theme%20Outputs-64748b.svg?variant=secondary&amp;theme=slate&amp;font=geist&amp;mode=light" /></picture></a>
</p>

<p align="center">
  <a href="../README.md">Pipelines</a> · <a href="#finish-selected-pngs-as-svg">SVG finishing</a> · <a href="#verification-and-recovery">Verification</a> · <a href="Project-README.md">Project records</a>
</p>

# Logos-And-Theming

Local image-to-theme engine and artwork utilities. Package **0.1.0**, **local pilot**. The **2026-11-21** authorized Mermaid addition brings the default output list to sixteen. Other exporter expansion remains paused while existing outputs are refined. SVG finishing remains an independent workflow.

Start with [architecture](docs/ARCHITECTURE.md), [the stabilization audit](docs/STABILIZATION-AUDIT.md), [command contracts](docs/COMMAND-CONTRACT.md) and [output naming](docs/OUTPUT-NAMING.md). [Project records](Project-README.md) distinguish implementation from native acceptance.

Explore [eight themed visual documentation volumes](docs/documentation-suite/visual-volumes-2026-10-31/README.md): 192 editable slides, slide PDFs, illustrated guides and guide PDFs, actual generated specimens, and an offline index. The 2026-10-31 collection preserves existing runs and distinguishes documentation rendering from downstream application acceptance.

## Setup and theme generation

Python 3.12+ and ImageMagick are required for image generation. Setup creates the project-local environment from locked dependencies; runtime generation needs no Node or network access.

Use the [Visual Engineering volume paths](../../INDEX.md) for new artwork, output and evaluation work. Database-backed evaluation uses the E: catalog endpoint from the [bootstrap completion record](../../CITY-HALL/bootstrap-completion.toml).

```powershell
.\Setup.ps1
.\Invoke-AptTheme.ps1 generate E:/CREATIVE-ASSETS/sources/gen-three/aptlantis-ada-v1-logo.png --theme-version 1 --name Aptlantis-Ada-v1 --output E:/THEME-OUTPUTS/pilot/ada-example --json
.\Invoke-AptTheme.ps1 import E:/THEME-OUTPUTS/pilot/ada-example/palette.toml --theme-version 1 --output E:/THEME-OUTPUTS/pilot/ada-example-import --targets windows_terminal --json
```

Use a fresh output directory. `--overwrite` permits replacement of an existing pipeline run; a non-pipeline nonempty directory is refused. Completed builds are staged and failed replacement restores the prior run. Successful replacement removes the prior run, so retain dated destinations when history is needed.

Artwork versions 1–5 use `apt`, `dnf`, `rpm`, `yum`, `eopkg`. Explicit and inferred identity must agree; unknown identity needs `--theme-version`. Package version is separate. Source bytes and SHA-256 are preserved; canonical 32 colors, semantic assignments and derived dark target tokens remain separate artifacts. No new hue families are introduced.

## Existing theme targets

The [SiYuan desktop polish](docs/SIYUAN-STYLING.md) ships with SiYuan output from both `generate` and `import`.

Optional [surface chroma experiment](docs/SURFACE-CHROMA.md): `--surface-chroma .75` conditions only SiYuan's eligible surfaces after adaptation. Default `1` bypasses chroma conditioning. [Compare Julia, CoffeeScript, Bash and the published marketplace BlueSlate control](pilot/surface-chroma-2026-11-22-comparison/index.html).

The [five-theme comparison with audited apt-Codex](pilot/surface-chroma-2026-11-23-codex/index.html) preserves those four themes and adds the supplied recorded SiYuan output with its original and three conditioned levels.

[Compare a fifth soft-ceiling output for all five themes](pilot/surface-chroma-2026-11-23-soft-ceiling/index.html): T=.035, k=.25; only chroma above T is compressed. All previous outputs remain intact.

Use that level directly with `generate` or `import` by adding `--surface-chroma .25 --surface-chroma-threshold .035`. The PowerShell launcher forwards both options. SiYuan must be included in the targets.

[Mermaid](docs/MERMAID-TARGET.md) adds a reusable base-theme JSON configuration, frontmatter and legacy init fragments, and five complete diagram sources. Generation needs no Mermaid runtime; host rendering and visual acceptance remain separate.

The [2026-11-02 output refinement](docs/SIYUAN-STYLING.md) adds scoped SiYuan component mappings and [KMind Zen compatibility](docs/KMINDZ-TARGET.md). Review the fresh [three-theme pilot](pilot/theme-refinement-2026-11-02-review/index.html); existing runs and public copies remain unchanged. Native import/apply/rendering remains pending.

All sixteen generate by default. Select a comma-separated subset with `--targets`:

`windows_terminal,siyuan,typora,powerpoint,alacritty,notepad_plus_plus,sublime_text,svg,syntax_highlighting,data_visualization,website,kmindz,markdown,codemirror5,codemirror6,mermaid`

Each selected target emits native payloads, provenance-bearing palette TOML, swatch PNG, tokens and validation. Run-root `palette.toml`, `palette.png`, diagnostics, provenance, `review.html` and `run.json` remain stable. Resolve target filenames through `run.json.artifact_manifests`; freely named files use the resolved version prefix, while required native package members stay fixed. [Native contracts and limits](docs/OUTPUT-REFERENCE.md).

Native editor, PowerPoint, SVG, browser and Matplotlib acceptance are distinct. Generation does not install or activate a theme. Declared contrast checks do not establish visual suitability in every native application.

## Finish selected PNGs as SVG

```powershell
# Read-only selection/schema preview.
.\Invoke-AptTheme.ps1 finish docs\examples\finish-selected.toml --output .build\svg-review --sesm-project D:/CTS/SESM-Metadata-Embedder --json
# Explicitly write to that still-fresh destination.
.\Invoke-AptTheme.ps1 finish docs\examples\finish-selected.toml --output .build\svg-review --sesm-project D:/CTS/SESM-Metadata-Embedder --write --json
```

Choose faithful raster wrapping, explicit VTracer tracing, or editable palette geometry from matching recorded data. The command invokes the independently governed sibling SESM embedder and canonical safe-profile validator. Source runs remain unchanged. The receipt separates schema validation, safe-profile warnings and native acceptance. [Full finishing contract](docs/SVG-FINISHING.md).

## Independent utilities

```powershell
.\.venv\Scripts\python.exe scripts\Convert-to-ICO.py --input image.png --output icon.ico
.\.venv\Scripts\python.exe scripts\Convert-to-SVG.py --input image.png --output wrapped.svg
.\.venv\Scripts\python.exe scripts\Convert-to-SVG.py --input image.png --output traced.svg --mode trace --vtracer C:\path\vtracer.exe
.\Invoke-AptTheme.ps1 atlas output --output .build\atlas-review
```

SVG wrapping preserves raster bytes; tracing requires VTracer 1.0.0-alpha.4 and never silently falls back. [Converter options](scripts/help.md). Atlas snapshots selected runs without regenerating themes; browser selections remain read-only. [Atlas contract](docs/CHROMATIC-ATLAS.md).

The older `scripts/generate_atlas.py` is the asset/catalog atlas and writes `assets/palette-atlas.html`; it is separate from the theme-run `atlas` command.

Analyze a palette with `python tools/analyze_palette.py palette.toml`. Add `--output-json reports/audit.json`, `--output-markdown reports/audit.md`, or both to save UTF-8 reports; missing parent directories are created. Filenames inherit the input manifest's parent directory name: `output/dnf-Zig/palette.toml` produces `reports/dnf-Zig-audit.json` and `reports/dnf-Zig-audit.md`. This lets batches share the same output arguments across distinct parent directory names. Existing reports for the same parent name and output filename are replaced. Console output remains unchanged (`--json` selects JSON on stdout).

Named target palettes support any nonzero token count and use their filename without `-palette.toml` as the report prefix: `apt-Ada/siyuan/apt-ada-siyuan-palette.toml` produces `apt-ada-siyuan-audit.json` and `.md`. Use a quoted glob such as `"output/*/siyuan/*siyuan-palette.toml"` for all SiYuan palettes, or `"output/dnf-Zig/**/*siyuan-palette.toml"` for recursive matching within one run. Each match gets separate report files; filename collisions and unmatched patterns fail before writing. JSON stdout contains one object for a single match and an array for multiple matches. The token count includes aliases sharing the same hex value; these recommendations do not validate existing native target role usage.

Every token group under `[palette]` is read (`canonical` and `derived` in target palettes). `--mode auto` (default) audits a target palette's own `[roles.tokens]` and recomputes its `[validation].checks` pairs from hex values, flagging failures and disagreements with the recorded ratios; manifests without declared roles (the 32-color source `palette.toml`) get the heuristic recommendations. Force either with `--mode declared` or `--mode recommend`. With several matches, files without colors (for example illustrative `syntax_highlighting/sources/palette.toml`) are skipped with a warning, a batch summary is printed (`--summary-only` hides per-palette detail), and `audit-summary.json`/`.md` are written beside the per-palette reports. Recomputed ratios are static checks, not native rendering evidence.

## Verification and recovery

Future generation/import applies the [semantic text constraints](docs/OUTPUT-REFERENCE.md#semantic-text-constraints--2026-11-08): a minimum 0.385 OKLCH lightness delta for non-terminal semantic text, plus 0.70 source chroma for hover text above L=0.85. Exported sRGB contrast checks and gamut mapping remain authoritative safeguards; existing runs are preserved.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Use [current testing guidance](docs/TESTING-REFERENCE.md) and the [acceptance record](evidence/stabilization-2026-10-25.json). Managed-sandbox `WinError 5` failures must be distinguished from a reliable outside-sandbox run. Browser rendering and installed-wheel checks do not establish native installation, import or publication.

[Migration/recovery](migration/README.md) preserves archive and restoration evidence. `tools/migrate.py`, `tools/verify.py` and `tools/governance.py` are historical mutating workflows, not general preflight checks. Existing artwork, output collections, historical specimens and public copies must not be casually regenerated.

Earlier overview bytes are retained in [the dated documentation snapshot](docs/history/stabilization-2026-10-25/README.md). Historical presentations and migration acceptance records retain their original scope; current contracts are authoritative. No installation, activation, public-copy updates or publication are part of stabilization.
