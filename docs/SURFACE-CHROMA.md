# Experimental SiYuan surface chroma

Authorized 2026-11-22. This optional experiment tests surface relationships for manual comparison. It adds no target, optimizer, palette redesign, rejection gate or Atlas mutation. Lower chroma is not assumed better.

## Pipeline contract

`generate` and `import` accept `--surface-chroma K`, a finite multiplier in `0..1`. Default `1` takes an exact bypass, including metadata and quantization. A non-default value requires `siyuan` among the selected targets and affects only that result. Existing output collision/transaction safeguards apply.

Both commands also accept `--surface-chroma-threshold T` (finite, nonnegative) to compress only the excess above T. To use the compared illustrative soft ceiling, append **both** `--surface-chroma .25 --surface-chroma-threshold .035`. Without the threshold, the multiplier applies uniformly. Multiplier `1` still disables conditioning even when a threshold is supplied. Surface options require SiYuan among the targets; unrelated selected targets retain their outputs. Enabled soft-ceiling parameters are recorded in `run.json` and target reports.

```powershell
.\Invoke-AptTheme.ps1 import output\dnf-Julia\palette.toml --targets siyuan --surface-chroma .25 --surface-chroma-threshold .035 --output pilot\julia-soft-ceiling-new --json
```

```powershell
.\.venv\Scripts\python.exe -m apt_theme.cli import output\dnf-Julia\palette.toml --targets siyuan --surface-chroma .75 --name dnf-Julia-surface-c75 --output pilot\julia-surface-c75-new --json
```

Insertion is **after semantic assignment and target adaptation, before serialization**. This is the nearest precise equivalent to conditioning immediately after assignment: native surface aliases and final derived coordinates exist here, and text stays fixed for comparison. No pipeline restructuring is needed. `apt_theme.surface_chroma.condition` copies the SiYuan result; canonical colors and assignments are never modified.

The existing `siyuan.ROLES` registry resolves `document`, `panel` and `raised`. Its `SURFACE_ROLES` eligibility metadata maps canvas/workspace to document, sidebar/base panel to panel, and raised panel/overlay to raised. These three shared tokens receive `L'=L`, `C'=C×K`, `H'=H` through the existing `colors.derive` fixed-L/H gamut mapper. The baseline is each **adapted surface**, not its canonical ancestor.

Original inputs and byte-exact `source/` copies retain canonical IDs, source hex/OKLCH, weights and lineage. The importer retains its existing normalization behavior; this experiment does not turn it into a lossless TOML reserializer. All variants' generated canonical entries remain equal. Each conditioned token records its complete preconditioning token/origin under `origin.surface_conditioning.original`, alongside requested coordinates, gamut decisions and canonical source ID.

Text, accent, border, syntax and state tokens stay fixed. Native foreground, hover/active, code and feedback uses that share a surface token explicitly retain its original color. Validation records `foreground_hex`/`background_hex` for these protected usages. Table, embed and ordinary card panels still follow their shared surface role. Token counts and budgets are unchanged.

Exported RGB bytes govern contrast. Requested L/H are fixed; quantization can shift exported L/H. Hue deltas are omitted below C=.002 because near-neutral hue becomes unstable; this is a reporting convention. OKLab distances, lightness ordering and identical-hex collapse diagnostics do not establish a universal perceptual threshold.

## Reproduce the comparison

The helper accepts explicitly selected canonical palettes and the published BlueSlate package. It refuses existing destinations, duplicate identities and output/source overlap. It has no network, install or activation behavior. Atlas remains a separate read-only snapshot workflow.

```powershell
.\.venv\Scripts\python.exe tools\surface_chroma_experiment.py output\dnf-Julia\palette.toml output\dnf-Coffeescript\palette.toml D:\THEME-DESIGNER\PRODUCTION\Pipeline\output\gen-one\apt-Bash\palette.toml --control-package .build\marketplace-blueslate-1.0.0.zip --output pilot\surface-chroma-new
```

Each palette produces `original` (1), `surface-c75` (.75), `surface-c50` (.50) and `surface-c25` (.25) as separate SiYuan runs/packages. Original means the current unconditioned generator, not an older archived build. Separate `*-disabled-check` trees prove byte equality with default invocation. Variant/root `comparison.json` reports include source hashes, before/requested/exported OKLCH and hex, declared contrast ratios and new failures, hierarchy diagnostics and acceptance limits. `index.html` compares offline specimens beside one another.

### Published BlueSlate control

The user selected **marketplace BlueSlate**, not local generated BlueSlate. The source is [release 1.0.0](https://github.com/APTlantis/Aptlantis-BlueSlate/releases/tag/1.0.0), listed in the [SiYuan marketplace registry](https://github.com/siyuan-note/bazaar/blob/main/themes.txt). The published `package.zip` SHA-256 is `e5e2c6c897322cecbeed09c06f3ab33708c2e6f8e935eaaefbc16633913404c2`. The release ZIP governs this control; the tag's `theme.json` has older metadata and is not substituted for the asset.

The helper verifies the hash/members, then uses the package's semantic roles `editor`, `chassis`, `panel`, `panel-raised` and `popover`. Only those declarations change; the reference palette is preserved, and the focused tab's shared raised-panel state is frozen. Original package members remain byte-exact; conditioned packages receive distinct names. The source ZIP is retained. No fabricated canonical 32-color palette or extraction is introduced for this non-pipeline control.

Control measurements cover four text roles (body, soft, muted, link) against five opaque surfaces. Fixed gradients, translucent fills, border compositing, arbitrary content and syntax retain published styling and need native review. Its specimen uses published CSS with native-shaped containers, not the pipeline exporter's stylesheet.

## Evidence and limits

### Fifth output per theme: illustrative soft ceiling (2026-11-23)

The user-authorized fifth output uses `T=.035`, `k=.25` and the explicit continuous compression:

`C_new = C_original` when `C_original <= T`; otherwise `C_new = T + k * (C_original - T)`.

Requested L/H remain unchanged. This is an illustrative soft ceiling, not a hard cap: C can remain above T. Colors at/below T bypass conversion and retain exact token metadata. The policy is available through the helper, the conditioning function's optional `threshold` keyword, and the `--surface-chroma-threshold` generate/import flag. Existing defaults and the four uniform levels keep their behavior.

[Open the 25-output comparison](../pilot/surface-chroma-2026-11-23-soft-ceiling/index.html) or [machine report](../pilot/surface-chroma-2026-11-23-soft-ceiling/comparison.json). Each new `surface-soft-t0035-k025` package starts from its original baseline. All 20 prior outputs remain byte-identical in the copied collection, and the previous source collection stays unchanged. The published marketplace BlueSlate source package remains the control.

```powershell
.\.venv\Scripts\python.exe tools\add_surface_chroma_ceiling.py pilot\surface-chroma-2026-11-23-codex --threshold .035 --k .25 --output pilot\surface-soft-ceiling-new
```

All five new outputs have zero new declared contrast failures and preserve measured surface lightness order without collapse. Julia changes most visibly; Bash/BlueSlate changes are smaller. CoffeeScript's panel/raised hex values and all three apt-Codex surface hex values remain unchanged after byte quantization, despite tiny requested reductions above T. That is a valid result of thresholding and quantization, not a forced recoloring. [Acceptance](../evidence/surface-chroma-2026-11-23-soft-ceiling/acceptance.json) records tests, preservation and browser evidence separately from native preference.

### Fifth comparison theme: recorded apt-Codex (2026-11-23)

The user-supplied `Y:/THEME-OUTPUTS/apt-Codex/siyuan/` is the fifth comparison theme. Its recorded baseline has 179 declared checks and zero failures. All original SiYuan files are copied byte-for-byte, including its package, tokens, CSS and preview. The three conditioned variants start from those recorded tokens, without rerunning extraction or semantic assignment. The current serializer is required to match the supplied CSS before conditioning. Canonical/source metadata and excluded tokens remain fixed.

[Open the five-theme comparison](../pilot/surface-chroma-2026-11-23-codex/index.html) or [machine report](../pilot/surface-chroma-2026-11-23-codex/comparison.json). The earlier four-theme collection remains untouched; its existing theme artifacts are copied byte-for-byte into the new collection. [Codex extension evidence](../evidence/surface-chroma-2026-11-23-codex/acceptance.json) records preservation and separate browser/native limits.

```powershell
.\.venv\Scripts\python.exe tools\add_surface_chroma_run.py pilot\surface-chroma-2026-11-22-comparison --siyuan Y:\THEME-OUTPUTS\apt-Codex\siyuan --output pilot\surface-chroma-codex-new
```

This helper requires a fresh destination and refuses input/output overlap, duplicate themes, altered artifact hashes or an incompatible CSS serializer. It extends a copy; it never rewrites the supplied run or previous comparison. All four Codex levels have zero new declared contrast failures. Native visual preference remains unassessed.

[Open the 16-variant comparison](../pilot/surface-chroma-2026-11-22-comparison/index.html), [machine report](../pilot/surface-chroma-2026-11-22-comparison/comparison.json) and [acceptance](../evidence/surface-chroma-2026-11-22/acceptance.json).

Final variants have zero new declared contrast failures. All measured lightness orders survive quantization, with no surfaces collapsing to identical hex. Screenshots show visibly less colored canvases/panels; they do not establish a preferred variant. Marketplace gradients and translucent fixed fills intentionally remain colored.

35 focused pipeline, SiYuan, surface and converter tests pass outside the sandbox; the sandbox blocked the existing PowerPoint hard-link check. A complete 16-target Julia default import matches all 373 pre-change files byte-for-byte. Browser checks cover 16 specimens, protected usages, measured canvas/sidebar/overlay colors, four comparison screenshots and mobile index overflow. Native SiYuan import/rendering, installation/activation, public-copy updates and publication were not performed.
