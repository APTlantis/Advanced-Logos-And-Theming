# Mermaid output contract

Authorized addition: **2026-11-21**. `mermaid` is the sixteenth default target for future image generation and palette import. This is a bounded exception to the exporter-expansion pause; existing output collections are not regenerated. Implementation: [writer](../apt_theme/mermaid.py), [tests](../tests/test_mermaid.py).

## Native interface and files

The primary `<prefix>-<theme>-mermaid.json` is a native Mermaid configuration object with `theme: "base"` and `themeVariables`. Parse it and pass the object to `mermaid.initialize(config)`, or supply the file through Mermaid CLI's `-c` option. It contains no wrapper schema, plugin, installation instructions or application-specific package. The host retains responsibility for security settings, startup and canvas background.

Logical names resolve through the ordinary v2 artifact manifest:

| Logical artifact | Contract |
| --- | --- |
| `config.json` | Primary JSON configuration for initialize / CLI |
| `frontmatter.mmd` | Configuration fragment; append a diagram body; Mermaid 10.5+ |
| `init.mmd` | Legacy `%%{init: {...}}%%` fragment; append a diagram body |
| `flowchart.mmd`, `sequence.mmd`, `class.mmd`, `state.mmd`, `er.mmd` | Complete illustrative technical fixtures using frontmatter |
| `DIAGRAMS.md` | Generated specimen registry |
| `examples.html` | Escaped offline source preview and downloads; no rendering runtime |
| `README.md` | Integration instructions and renderer limits |
| `palette.toml`, `swatch.png`, `tokens.json`, `validation.json` | Standard target palette, provenance and static validation |

The default budget remains 24 and the adapter emits eight named tokens used by the configuration. `tokens.json` records exact color fields, the native fields delegated through the base theme, and contrast pairs. The overrides keep secondary and tertiary surfaces in the image-derived palette, set note and connector colors, and use the canvas color for digits on sequence-number badges. Node, actor, and label fields inherit from their documented base-theme inputs wherever the fallback matches. `darkMode`, fonts, and sizes are settings outside the color inventory. [Base theme source](https://github.com/mermaid-js/mermaid/blob/develop/packages/mermaid/src/themes/theme-base.js) · [Sequence styles](https://github.com/mermaid-js/mermaid/blob/develop/packages/mermaid/src/diagrams/sequence/styles.js)

Use either frontmatter or the legacy init fragment when theming an existing diagram, removing its prior configuration first. Fragments alone are not diagrams. Complete specimens can be pasted into a Mermaid Markdown fence. Configure the containing canvas background separately, or supply the CLI background option using the exported background hex.

## Acceptance limits

The native contract follows [Mermaid theming](https://mermaid.js.org/config/theming.html) and [configuration](https://mermaid.js.org/config/configuration.html). Current upstream guidance prefers frontmatter and deprecates init directives. The exporter requests the base theme and omits optional appearance keys for older integrations; it does not guarantee identical geometry across Mermaid versions.

The five specimen families exercise a bounded subset. Unmapped properties and other diagram families can use Mermaid-derived colors; exact 32-color coverage or complete native property coverage is not claimed. No new hue family is introduced by this exporter, but host-derived/unmapped colors require application review. GitHub, GitLab and Obsidian use host-managed versions and may restrict configuration; Notion and Confluence/plugin support is partial. Beta/experimental families are outside this acceptance scope and may not render in every environment.

Generation uses only Python and writes source; it never renders, fetches dependencies or calls a hosted editor. Static config/contrast checks, local Mermaid rendering, and native host application import/rendering are separate evidence. See [validation](VALIDATION.md) for performed checks. No theme is installed, activated or published.

```powershell
.\Invoke-AptTheme.ps1 generate artwork.png --name dnf-Example --targets mermaid --output output\example-mermaid-new --strict
.\Invoke-AptTheme.ps1 import palette.toml --theme-version 2 --targets mermaid --output output\example-mermaid-import --json
```
