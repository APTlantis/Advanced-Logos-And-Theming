# SiYuan component styling

Since 2026-12-04, `generate` and `import` include the desktop polish whenever they emit the SiYuan target. The [reference benchmark and native pilot](../../../EVALUATIONS/records/siyuan-polish-2026-12-04/report.md) informed the shared `apt_theme/siyuan_polish.css` layer. It differentiates active and inactive pane tabs, search matches and selected results, and App settings navigation. It tones down decorative table and settings dividers and gives Mermaid blocks a quiet frame. SiYuan supplies the diagram contents and the workspace chart.

The layer consumes the existing dark palette roles. `apt_theme/siyuan.py` owns component mappings, contrast checks, and authored specimens. `targets.py` owns palette adaptation and budgets, and `exporters.py` owns packaging. The optional [surface chroma experiment](SURFACE-CHROMA.md) conditions eligible surfaces after adaptation. The default multiplier is an exact bypass within the active styling revision. Search matches and hover fills use the native aliases that preserve their original colors during conditioning.

## Mapping contract

Palette tokens, semantic aliases, and native component selectors are separate. The default budget remains 64 and allocates 62 internal named tokens. Budgets from the existing 22-token minimum use deterministic base-token fallbacks. `tokens.json.siyuan` records the versioned contrast model, aliases, status collision, and pending native acceptance.

`tokens.json.component_bindings` inventories the complete emitted stylesheet, including desktop polish, native `--b3-*` property definitions, alias chains, and the declarations for search matches, settings selection, table dividers, and Mermaid block framing. Each entry identifies a selector and CSS property. Where declarations can resolve through several aliases, the report lists static candidates. Browser observations and prior native acceptance remain separate. [Component pilot evidence](VALIDATION.md#component-semantic-mappings--2026-12-05)

New mappings declare `style_revision = desktop-polish-v1` and identify SiYuan 3.8.12 as the selector evidence. ZIPs declare theme package version 0.1.1 so an upgrade can refresh the cached stylesheet. The separately versioned run identity and five-file ZIP layout follow the existing output contract. The recorded-artifact surface comparison tools replay the styling revision declared in their input. A historical mapping without a style revision replays the 3.8.9-era serialization.

The document title uses foreground; subordinate headings use secondary/type and muted roles. Primary is reserved for links, focus, and active controls. Metadata, references, inline code, and syntax receive separate existing roles. Warning/error collisions are adjusted only in the SiYuan target with hue-preserving lightness/chroma changes; unresolved collisions are recorded rather than concealed. Global semantic findings can still report the original canonical-role collision.

Native CSS variables cover surfaces, foregrounds, menus, toolbars, status cards, code, and tables. Explicit selectors cover the document tree, tabs, controls, editor blocks, embeds, and database headers/cards. Notebook headings are distinguished from document labels; folder indicators use the native `navigation-file`/`data-count` contract. Selection overrides folder colors. Highlight.js compound classes such as `.hljs-title.function_` and additional literal/attribute/diff classes remain editor-scoped.

All component rules are scoped beneath `html[data-theme-mode='dark']`. No global element styling, `!important`, font replacement, fixed table layout, sticky headers, or editor geometry redesign is included. Tables retain alignment, resizing, and native display, while adding header and alternating-row surfaces. Explicit inline document colors retain precedence. Plugin-owned iframe content is not styled.

## Output and acceptance

The [importable visual test specimen](examples/siyuan-visual-test/SiYuan-Visual-Test.md) provides one reusable notebook page with H1–H6, inline formatting, nested lists/tasks, tables, code, callouts, math, Mermaid, images, native setup slots, 13 content checks, 25 UI checks, and repeatable screenshot/results records. Its companion ZIP contains the same Markdown plus small local diagnostic attachments. Native database/reference/embed/media objects require the documented one-time setup. [Fixture validation](examples/siyuan-visual-test/validation.json) records installed-Lute conversion only; no notebook import or native visual pass is implied. CSS refinements remain shared in `apt_theme/siyuan.py`; a future Atlas coverage report must distinguish emitted mappings from actual native test evidence.

The native package contains `theme.css`, `theme.json`, `README.md`, `icon.png`, and `preview.png`. The version-prefixed `examples.html` is a standalone browser specimen linked through the artifact manifest. It includes split search, App settings, and Mermaid block chrome.

Contrast checks cover the added search and settings text, primary fills, and selected-row indicators alongside the base component checks. Explicit user colors and arbitrary third-party content are outside generated-color contrast guarantees. Native runtime review of the Plan9, BlackGold, and NeonInk pilot packages is linked above. Each generated run records its own native acceptance status.

[Pipeline verification](../../../THEME-OUTPUTS/pilot/siyuan-polish-pipeline-2026-12-04/README.md) covers the 65 Gen Three palettes, fresh CLI runs, browser specimens, and the installed wheel.

The three-theme pilot preserves `apt-Codex`, `apt-BlueSlate`, and `rpm-BlackGold`; source runs are read-only. Open [the offline review](../pilot/theme-refinement-2026-11-02-review/index.html) for before/after specimens and package links. Reproduce into a fresh destination:

```powershell
.\.venv\Scripts\python.exe tools/prepare_theme_refinement.py pilot/theme-refinement-new
```

[Dated evidence](../evidence/theme-refinement-2026-11-02/acceptance.json) separates source tests, authored browser rendering, installed-wheel checks, and native acceptance. Theme installation/activation, live KMind import/apply, live SiYuan rendering, and publication remain pending. Existing runs, artwork, historical evidence, and public asset copies are not updated.
