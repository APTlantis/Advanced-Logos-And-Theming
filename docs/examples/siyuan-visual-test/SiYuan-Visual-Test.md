# SiYuan visual test specimen

Use this single page to compare BlackGold, BlueSlate, Codex, and other themes with the same content and UI states. Import it once, finish the native setup below, and keep the resulting page as the reference specimen. Switch themes rather than rebuilding the page.

| Field | Value |
| :--- | :--- |
| Document type | Reusable visual test fixture and UI checklist |
| Fixture version | 1 |
| Reviewed | 2026-11-02 |
| Theme scope | Dark themes; preserve each palette's identity |
| Source | Logos-And-Theming: `docs/examples/siyuan-visual-test/SiYuan-Visual-Test.md` |
| Maintenance | Shared fixture in the repository; imported page is your working test copy |
| Acceptance | Every result starts **Not tested**; importing this page is not a visual pass |

## How to use this page

1. Extract the companion ZIP before importing the Markdown so its `assets` folder stays beside it. If importing only this Markdown, attach your own PNG/SVG in the image section.
2. Check that headings, tables, code, callouts, math, and Mermaid imported as their intended block types. Import settings and application versions can affect conversion. If a construct stays literal text, mark it **Import/setup needed** before judging the theme.
3. Complete the native setup section once. Block references, block embeds, database views, and media controls need native objects; Markdown placeholders do not prove those components are covered.
4. Record the application version, workspace, exact theme identity, font settings, editor width, zoom, window size, and plugins in the test record. Keep these fixed across themes.
5. Run the content checks and UI checklist below. Capture the same screenshots for every theme. Return to the same scroll positions and close temporary menus/dialogs between captures.
6. Preserve annotations and results on the imported page. A later fixture import should be a separate reviewed copy, not an overwrite of this annotated specimen.

Use **Pass**, **Fail**, **Not tested**, **Import/setup needed**, or **Unsupported** for each component. A missing component is not a pass. If it is plugin-owned or renderer-controlled, record that boundary instead of treating it as a palette failure.

## S01 — Heading hierarchy

The following are actual headings, not labels inside a code block. Inspect their relative emphasis in the editor and document outline. The title should remain readable without making every heading and link the same accent.

# Heading level 1 — Primary title

## Heading level 2 — Major section

### Heading level 3 — Supporting section

#### Heading level 4 — Detailed topic

##### Heading level 5 — Minor topic

###### Heading level 6 — Smallest heading

Body text after the smallest heading should clearly return to the normal reading role. Distinctions can come from size, weight, or selective color; six unrelated heading colors are not required.

## S02 — Body, inline formatting, links, and metadata

This is the body-text baseline. A theme should make extended reading comfortable on the document surface, with enough separation from side panels and raised controls. This paragraph deliberately mixes short words, punctuation, and a longer sentence so selection, cursor placement, and line wrapping can be compared at normal and narrow editor widths.

**Bold emphasis** · *Italic emphasis* · ***Bold and italic*** · ~~Deleted wording~~ · ==Highlighted wording== · `inline_code()` · `WGS.manifest.toml`

An external link: [SiYuan project](https://github.com/siyuan-note/siyuan). A second link: [SiYuan API reference](https://github.com/siyuan-note/siyuan/blob/master/docs/API.md). Inspect ordinary, hovered, pressed, and keyboard-focused link states without requiring an external page to load.

Keyboard notation: <kbd>Ctrl</kbd> + <kbd>K</kbd>. Superscript: x^2^. Subscript: H~2~O. These inline extensions depend on the importer; check their actual imported representation.

Typography sample: “Readable quotes,” apostrophes, en–dashes, em—dashes, ellipses… and brackets (round), [square], {curly}. Unicode sample: café, naïve, résumé; Ελληνικά; 日本語; 中文; العربية. Emoji: 📘 🧭 ✓ ⚠.

Metadata sample: Candidate · v0.2.7 · Reviewed 2026-11-02 · Owner: Example Team. This is ordinary prose until native attributes/tags are added in S11; do not count it as a native metadata-control test.

Footnote reference: palette identity and semantic roles are separate concepts.[^roles]

[^roles]: This is a footnote specimen. Check the reference marker, footnote body, link state, and return navigation where the application supports them.

## S03 — Lists, tasks, nesting, and structure

- An ordinary bullet with **emphasis** and a [reference link](https://github.com/siyuan-note/siyuan).
- A parent item with nested content.
  - A second-level item with `inline code`.
    - A third-level item for indentation and guide-line checks.
  - A sibling item that should retain the same indentation.
- A longer item that wraps naturally when the editor becomes narrow. Its continuation should align with the text rather than the bullet marker.

1. Read the canonical palette.
2. Apply semantic roles.
   1. Map text to the correct surface.
   2. Map active and focus states.
3. Review the resulting native components.

- [ ] Unchecked task: inspect the checkbox boundary and label.
- [x] Completed task: inspect the filled checkbox, check mark, and completed text.
- [ ] Parent task with children.
  - [x] Completed child task.
  - [ ] Pending child task with a long label that wraps onto another line at a narrow editor width.

Select a list item, collapse/expand a parent if available, and inspect the block handle and task hover state. Leave the tasks in their original states after testing.

---

The horizontal rule above should separate sections without becoming a dominant accent stripe.

## S04 — Tables

Inspect header/body contrast, alternate rows, cell boundaries, inline code, links, wrapping, text selection, and row/column hover controls. The alignment markers below intentionally differ by column.

| File or item | Lifecycle | Count | Purpose |
| :--- | :---: | ---: | :--- |
| `Workspace-Governance-Standard.md` | Active | 32 | Primary specification |
| `Manifest-Conventions.md` | Review | 7 | Machine-readable metadata and provenance |
| [SiYuan reference](https://github.com/siyuan-note/siyuan) | Active | 128 | A link inside an ordinary table cell |
| A longer descriptive item that should wrap without hiding its contents | Draft | 2,048 | Check narrow-width wrapping and resize behavior |
| **Strong text**, *emphasis*, and `inline_code` | Archived | -4.5 | Mixed inline formatting |
| Empty-value specimen | — | 0 | The dash and zero must remain distinguishable |
| Warning fixture | Needs attention | 3 | Status is ordinary text here, not a native status pill |
| Last row | Complete | 1 | Footer edge and alternating-row consistency |

Small table:

| Key | Value |
| :--- | :--- |
| Palette | Canonical 32 |
| Variant | Dark |

After import, resize one column, select a range of cells, and open the table's native controls. Check that the theme preserves right/center alignment, resize handles, and selection visibility. Undo any content changes before moving on.

## S05 — Code and syntax

Inspect the code surface, language label, line-number/copy controls where enabled, horizontal scrolling, selection, and syntax roles. Colors should remain readable on the code surface, including comments, strings, numbers, types, functions, attributes, and punctuation.

```python
from dataclasses import dataclass

@dataclass
class ThemeRecord:
    name: str
    canonical_count: int = 32
    enabled: bool = True

def describe(theme: ThemeRecord) -> str:
    # Comments should remain legible without competing with code.
    ratio = 4.5
    return f"{theme.name}: {theme.canonical_count} colors; ratio={ratio:.1f}"

sample = ThemeRecord("Codex")
print(describe(sample))
```

```javascript
// Compare keyword, function, literal, string, number, and operator roles.
const validateTheme = (record) => {
  const pattern = /canonical-\d+/gi;
  return record.enabled === true && record.count === 32
    ? { status: "ready", ratio: 4.5, match: pattern.test(record.id) }
    : { status: "review", ratio: null };
};
```

```json
{
  "name": "Visual test specimen",
  "canonicalCount": 32,
  "enabled": true,
  "optional": null,
  "roles": ["body", "metadata", "link", "reference"]
}
```

```css
.example-component:hover {
  color: var(--semantic-link);
  background: var(--semantic-raised);
  border: 1px solid var(--semantic-border);
}
```

```sql
SELECT 'BlackGold' AS theme, 32 AS canonical_colors
UNION ALL SELECT 'BlueSlate', 32
UNION ALL SELECT 'Codex', 32;
```

```diff
- warning and error share one visual role
+ warning and error use distinct readable treatments when the palette permits
  canonical palette values remain unchanged
```

```text
Plain text: no syntax-color assumptions.
0 O o | 1 I l | [] {} () | < > & " ' | / \ | _ - = +
one_intentionally_long_unbroken_identifier_for_testing_code_scrolling_without_forcing_the_entire_document_to_scroll_horizontally_01234567890123456789012345678901234567890123456789
```

These examples are display fixtures. They are not commands to execute or SQL block queries to run against your notebook.

## S06 — Quotes and callouts

> Ordinary quotation: a distinct surface and restrained indicator should separate this block from body text.
>
> A second paragraph contains **emphasis**, `inline code`, and a [link](https://github.com/siyuan-note/siyuan).
>
> > Nested quotation: inspect indentation and the second border.

> [!NOTE]
> Note callout: check title, icon, body text, surface, and indicator.

> [!TIP]
> Tip callout: useful guidance should remain distinguishable from a warning without relying on text color alone.

> [!IMPORTANT]
> Important callout: emphasis should not make the body harder to read.

> [!WARNING]
> Warning callout: inspect its boundary, label, and contrast alongside the other callouts.

> [!CAUTION]
> Caution callout: compare with Warning and record any unresolved visual collision.

The callout syntax above is recognized by the installed SiYuan 3.8.9 Lute parser when callouts are enabled. If your importer leaves it as quoted text, use the native callout conversion or mark **Import/setup needed**. Equal-looking callout types are a finding to record, not a reason to invent colors outside the palette.

## S07 — Mathematical expressions

Inline math: $E = mc^2$, $a^2 + b^2 = c^2$, and $\alpha + \beta = \gamma$. Check the baseline and the transition back to ordinary prose.

Display equation:

$$
\int_{-\infty}^{\infty} e^{-x^2}\,dx = \sqrt{\pi}
$$

Matrix and vector:

$$
\begin{bmatrix}
1 & 2 & 3 \\
4 & 5 & 6 \\
7 & 8 & 9
\end{bmatrix}
\begin{bmatrix}x \\ y \\ z\end{bmatrix}
=
\begin{bmatrix}r_1 \\ r_2 \\ r_3\end{bmatrix}
$$

Aligned expressions:

$$
\begin{aligned}
L_{\mathrm{lighter}} &\geq L_{\mathrm{darker}} \\
C &= \frac{L_{\mathrm{lighter}} + 0.05}{L_{\mathrm{darker}} + 0.05}
\end{aligned}
$$

Inspect the rendered expression, edit popup, source selection, and overflow at a narrow width. Math font and glyph layout belong to the native math renderer; record its rendering separately from the surrounding theme surface.

## S08 — Diagrams and images

```mermaid
flowchart LR
    A[Canonical 32] --> B[Semantic roles]
    B --> C[Shared SiYuan mappings]
    C --> D[Theme package]
    D --> E[Native visual review]
```

The diagram contains no authored color directives. Check text, arrows, node surfaces, outer background, and the edit/preview controls. A diagram's renderer may choose its own colors; do not assume a surrounding CSS rule recolors its internals.

PNG fixture with transparent regions:

![Neutral PNG fixture: opaque grayscale tiles, thin lines, text, and a transparent window.](assets/neutral-fixture.png)

SVG fixture with the same neutral geometry:

![Neutral SVG fixture: grayscale geometry and a transparent window.](assets/neutral-fixture.svg)

These diagnostic images intentionally keep their own grayscale artwork. Switching themes should change the surface visible through transparency, not recolor the opaque image. If the SVG is not supported by your importer/frontend, record that limitation and retain the PNG comparison.

Inspect image hover controls, resize handles, caption/alt text, and image zoom. Return both images to the same width after testing.

## S09 — Reference and embedded-block source

**Reference source paragraph.** This paragraph is the stable source for the native block reference and block embed created in S11. It includes **bold text**, `inline code`, and ordinary body text so the embedded rendering can be compared with its source.

Native-reference slot: add a native reference to the paragraph above here after import.

Native-embed slot: add a native block embed of that paragraph here after import. Embed only the paragraph, not this entire specimen document, to avoid recursive page embedding.

A plain Markdown link is not a substitute for a native block reference. A quotation is not a substitute for a native block embed.

## S10 — Database seed data

This table supplies the seed data for a native database in S11. It is still an ordinary Markdown table until you create or convert the database.

| Item | Version | Lifecycle | Priority | Count | Review date | Tags |
| :--- | :--- | :--- | :--- | ---: | :--- | :--- |
| Workspace Governance | v0.2.7 | Active | High | 32 | 2026-11-02 | standard, core |
| Theme Pipeline | v0.1.0 | Review | Medium | 15 | 2026-11-02 | tool, palette |
| Visual Specimen | v1 | Draft | Low | 1 | 2026-11-02 | fixture, visual-test |
| Archived Example | v0 | Archived | Low | 0 | 2026-11-01 | reference |

Native-database slot: put the resulting database here. Keep its Table and Gallery/Card views on this same page.

## S11 — One-time native setup

Do these once after import. Keep all specimen objects on this page; no particular notebook hierarchy is required.

- [ ] **Native reference:** reference the S09 source paragraph in the reference slot. Check its normal/hover state and reference popup.
- [ ] **Native block embed:** embed the same source paragraph in the embed slot. Verify that it resolves and does not embed the whole page.
- [ ] **Native database:** create a database from the four S10 rows. Use text, select/status, multi-select/tag, number, and date fields where available. Create both Table and Gallery/Card views. Inspect headers, cells, status chips, tags, card surfaces, row hover, selection, filter/sort controls, and the new-row control. Preserve the displayed status/tag colors during theme comparisons.
- [ ] **Native metadata:** add document tags `visual-test` and `theme-fixture`, a bookmark, and a short memo or attribute if supported. Inspect their actual native controls rather than counting the prose metadata line in S02.
- [ ] **Explicit formatting:** select a short phrase in S02 and give it a deliberate native text color and highlight. Record the selected values; verify that switching themes does not overwrite them.
- [ ] **Collapsed structure:** collapse a heading or list using native controls. Compare the collapsed indicator and then restore the original state.
- [ ] **Media, if used:** drag `assets/quiet-tone.wav` into the media slot below and use a native audio block if available. It is a quiet, one-second diagnostic tone; play only when you intend to. Inspect controls, focus, progress, and the surrounding surface. Add one existing local video/PDF through the native attachment/embed UI only if those features are part of your workflow; record the attachment name and use the same file for every theme.
- [ ] **Plugin/HTML embed, if used:** insert a native HTML/embed/plugin block only if supported in your setup. Record the host/plugin version and whether its interior is isolated in an iframe. Inspect the outer container separately from plugin-owned content. Do not mark this covered until a real embedded object is present.
- [ ] **Comments and references:** add one test comment to the S09 source paragraph. Inspect its marker and comment/reference panel. Keep the annotation as part of the reusable fixture.

Native-media slot: insert the audio or your chosen attachment here. An ordinary file link does not test native media controls.

Optional attachment link: [Quiet one-second tone](assets/quiet-tone.wav).

## S12 — Repeatable content checks

- [ ] C01: H1–H6 have a clear hierarchy and do not collapse into the link role.
- [ ] C02: body text, emphasis, metadata, tags, links, references, and inline code remain distinguishable.
- [ ] C03: all intended text remains readable on document, panel, raised, code, table, card, and selected surfaces.
- [ ] C04: lists, task states, nested indentation, collapsed indicators, and the horizontal rule remain usable.
- [ ] C05: tables retain alignment, wrapping, alternating rows, headers, selection, and resize controls.
- [ ] C06: syntax classes are legible; code does not force the entire document to scroll horizontally.
- [ ] C07: quotes and callouts show appropriate surface/border/title distinctions; warning/caution collisions are recorded.
- [ ] C08: inline/display math and Mermaid render, with readable labels and appropriate surrounding surfaces.
- [ ] C09: opaque image colors stay unchanged; transparent areas reveal the current surface; image controls remain visible.
- [ ] C10: native reference and block embed resolve and remain readable in their popups/containers.
- [ ] C11: database Table and Gallery/Card views retain readable fields, selected rows, chips, tags, and controls.
- [ ] C12: explicit user text colors/highlights remain intact; comments and native metadata remain usable.
- [ ] C13: enabled media/embed/plugin fixtures have usable outer surfaces and controls; isolated renderer content is assessed separately.

## S13 — UI checklist

Use the same page while checking the surrounding interface. These components cannot be exercised by static document content alone. Prefer non-destructive actions and cancel dialogs after inspection.

| ID | Surface | States or action to inspect | What to look for |
| :--- | :--- | :--- | :--- |
| U01 | Notebook and document tree | Notebook, parent document, leaf, expanded/collapsed | Hierarchy without coloring every label; clear disclosure indicators |
| U02 | Tree selection | Ordinary row, hover, selected row, selected-row hover | Tinted surface, readable label/count, restrained active indicator |
| U03 | Tree drag state | Begin a drag, inspect target, cancel before dropping | Visible insertion/drop indicator without changing the hierarchy |
| U04 | Tabs | Active/inactive, hover, modified indicator if available, close button | Distinct active surface, muted inactive text, visible focus and close affordance |
| U05 | Top toolbar and side rails | Ordinary, hovered, pressed, active, keyboard focus | Consistent accents and sufficient control separation |
| U06 | Breadcrumb and document title area | Breadcrumb hover, parent popup, title edit | Readable metadata and clear navigation focus |
| U07 | Context menus | Document-tree menu and editor-block menu | Readable text, icons, separators, shortcut hints, hover, disabled entries |
| U08 | Nested menus | Open a submenu and move between parent/child | Clear submenu boundary and persistent selected/hovered state |
| U09 | Search and replace | Empty input, typed query, results, highlighted match | Field boundary, caret, selection, result text, active result |
| U10 | Command palette or document switcher | Type a query and move selection with the keyboard | Distinct selected result and readable secondary descriptions |
| U11 | Dialogs | Open a settings or rename dialog, inspect, then cancel | Raised surface, title/body separation, backdrop, close/cancel controls |
| U12 | Inputs | Empty/populated, placeholder, focus, selection, validation state where available | Readable text, caret, field boundary, visible focus; error not conveyed by color alone |
| U13 | Buttons | Primary, secondary/outline, text, hover, pressed, focus, disabled | Label contrast, interaction hierarchy, understandable disabled state |
| U14 | Selects and toggles | Open a select; inspect checkbox/radio/switch on and off | Option selection, check mark, focus, disabled state |
| U15 | Tooltips and popovers | Toolbar tooltip, link/reference popup | Readable small text and clear boundary against underlying content |
| U16 | Editor block controls | Block handle/menu, selected block, drag indicator | Affordances visible on every block surface |
| U17 | Table controls | Cell selection, row/column handles, native menu, resize | Selection does not erase text or alignment; handles remain visible |
| U18 | Database controls | Filter/sort, view tabs, new row, select/tag/date editor | Consistent raised surfaces and readable status/tag text |
| U19 | Panels | Outline, backlinks, references, comments, search, attributes | Readable headings, metadata, selected entries, and empty states |
| U20 | Scrollbars and splitters | Long document, panel scrollbar, pane divider hover | Visible thumb and resize affordance without dominating the layout |
| U21 | Status and notifications | Status bar and a harmless native notification if available | Readable counters and distinct success/warning/error treatment |
| U22 | Image and math dialogs | Image zoom, equation editing, code language menu | Appropriate surrounding surface, focus, and dismissal controls |
| U23 | Narrow layout and zoom | Repeat at a narrow editor width and 125% zoom | No clipped labels, inaccessible controls, or page-wide overflow |
| U24 | Keyboard navigation | Tab through available controls and use Escape to dismiss | Visible focus ring and sensible focus restoration |
| U25 | Plugin panes | Inspect only the plugins you use | Theme coverage of outer chrome distinguished from plugin-owned or iframe content |

For each UI row, use the results log below rather than treating the presence of this checklist as coverage evidence.

## S14 — Test record and screenshots

| Environment field | Record before comparing themes |
| :--- | :--- |
| Date and tester | Not recorded |
| SiYuan version/frontend | Not recorded |
| Workspace and specimen document ID | Not recorded |
| Theme file/package identity and generation prefix | Not recorded |
| Font family, editor font size, line height | Not recorded |
| Zoom and editor width | Not recorded |
| Window size and display scaling | Not recorded |
| Plugins and versions affecting rendering | Not recorded |
| Fixture version/native setup complete | v1 / Not recorded |

These are distinct generation identities. Keep the prefix and theme name when recording results; a different BlackGold or BlueSlate generation gets its own row.

| Theme identity | Content C01–C13 | UI U01–U25 | Native setup complete | Evidence or findings |
| :--- | :--- | :--- | :--- | :--- |
| `rpm-BlackGold` | Not tested | Not tested | Not recorded | — |
| `apt-BlueSlate` | Not tested | Not tested | Not recorded | — |
| `apt-Codex` | Not tested | Not tested | Not recorded | — |
| Other: record exact identity | Not tested | Not tested | Not recorded | — |

Use these fixed screenshot checkpoints:

1. **Content A:** S01–S04, with document tree, active/inactive tabs, and the same table rows visible.
2. **Content B:** S05–S07, showing code, callouts, and math.
3. **Content C:** S08–S10, showing diagram/images and the completed native reference/embed/database fixtures.
4. **UI A:** the same context menu with one submenu open.
5. **UI B:** the same populated dialog with a focused input.
6. **UI C:** a narrow-width view with the same table or code block visible.

Example filename: `apt-Codex-content-a-100pct.png`. Record any different crop, width, zoom, or temporary plugin state rather than comparing unlike screenshots.

| Theme | Check ID | Result | Observation | Screenshot or reference |
| :--- | :--- | :--- | :--- | :--- |
| — | — | Not tested | Replace this row with the first observation | — |

## S15 — Shared styling and future coverage reports

Keep refinements in the generator's shared SiYuan mapping/template, driven by semantic tokens. In this project, that shared layer is `apt_theme/siyuan.py`; palette adaptation is separate. Avoid hand-editing one generated `theme.css` per palette.

A shared refinement benefits every future export. Existing packages and installed themes keep their existing bytes until an explicitly selected regeneration/update; changing the shared layer does not silently rewrite them.

For a future small validation report beside each generated theme, use this specimen's S/C/U IDs to link coverage to evidence. Keep these distinctions visible:

| Report field | Meaning |
| :--- | :--- |
| Fixture available | This specimen actually contains the relevant content, or native setup has created it |
| Mapping emitted | A recorded shared CSS selector/variable maps the component to semantic tokens |
| Automated check | A stated parser, selector, contrast, or browser check ran on the named artifact |
| Native result | Pass/fail/not-tested for the exact application version, frontend, theme, and component |
| Evidence | Screenshot, observation, or check receipt associated with that result |

Chromatic Atlas can eventually surface those report links for explicitly selected runs. Recorded token lineage alone does not establish selector use, native rendering, or visual acceptance. This page defines the repeatable manual fixture; it does not claim that Atlas already performs native SiYuan tests.
