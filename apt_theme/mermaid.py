"""Image-derived Mermaid base configuration; no renderer or network at generation."""
import html
import json

from .output_names import artifact_names

# Native Mermaid themeVariables, separate from canonical colors and token IDs.
# Explicit surfaces/text/borders avoid Mermaid's automatic contrasting hue choices
# for these properties. Unmapped properties remain renderer-controlled.
VARIABLE_TOKENS = {
    "background": "background", "primaryColor": "panel",
    "primaryTextColor": "foreground", "primaryBorderColor": "primary",
    "secondaryColor": "elevated", "secondaryTextColor": "foreground",
    "secondaryBorderColor": "secondary", "tertiaryColor": "background",
    "tertiaryTextColor": "foreground", "tertiaryBorderColor": "border",
    "lineColor": "muted", "edgeLabelBackground": "background",
    "actorLineColor": "muted", "signalColor": "muted",
    "labelBoxBorderColor": "border",
    "noteBkgColor": "elevated", "noteBorderColor": "secondary",
    "noteTextColor": "foreground",
    "activationBorderColor": "secondary", "sequenceNumberColor": "background",
    "labelColor": "foreground", "altBackground": "elevated",
    "errorBkgColor": "panel",
}

DELEGATED_VARIABLES = {
    "textColor": "primaryTextColor", "mainBkg": "primaryColor",
    "nodeBorder": "primaryBorderColor", "nodeTextColor": "primaryTextColor",
    "clusterBkg": "tertiaryColor", "clusterBorder": "tertiaryBorderColor",
    "titleColor": "tertiaryTextColor", "actorBkg": "mainBkg",
    "actorBorder": "primaryBorderColor", "actorTextColor": "primaryTextColor",
    "signalTextColor": "textColor", "labelBoxBkgColor": "actorBkg",
    "labelTextColor": "actorTextColor", "loopTextColor": "actorTextColor",
    "activationBkgColor": "secondaryColor", "classText": "textColor",
    "errorTextColor": "tertiaryTextColor", "transitionColor": "lineColor",
    "transitionLabelColor": "textColor",
}

# Color pairs are distinct from Mermaid settings such as darkMode, fonts and sizing.
CONTRAST_PAIRS = (
    ("primaryTextColor", "primaryColor", 4.5), ("secondaryTextColor", "secondaryColor", 4.5),
    ("tertiaryTextColor", "tertiaryColor", 4.5), ("noteTextColor", "noteBkgColor", 4.5),
    ("actorTextColor", "actorBkg", 4.5), ("signalTextColor", "background", 4.5),
    ("sequenceNumberColor", "signalColor", 4.5), ("primaryBorderColor", "primaryColor", 3),
    ("secondaryBorderColor", "secondaryColor", 3), ("tertiaryBorderColor", "tertiaryColor", 3),
    ("noteBorderColor", "noteBkgColor", 3), ("lineColor", "background", 3),
)


def binding_token(variable):
    while variable in DELEGATED_VARIABLES:
        variable = DELEGATED_VARIABLES[variable]
    return VARIABLE_TOKENS[variable]


def adapt_mermaid(tokens, add, check):
    lightness = tokens["background"]["oklch"][0]
    add("panel", "background", "diagram node and participant fill", lightness=max(.18, min(.35, lightness + .04)), chroma=.7)
    add("elevated", "background", "note and secondary diagram fill", lightness=max(.24, min(.40, lightness + .08)), chroma=.7)
    add("foreground", "foreground", "diagram labels", minimum=4.5)
    add("muted", "muted", "connectors, lifelines and sequence-number badges", minimum=4.5)
    add("primary", "primary", "primary outline", minimum=3)
    add("secondary", "secondary", "note and secondary outline", minimum=3)
    add("border", "muted", "group and label outline", minimum=3)
    for fg, bg, minimum in CONTRAST_PAIRS:
        check(binding_token(fg), binding_token(bg), minimum)

FIXTURES = {
    "flowchart": 'flowchart LR\n    A[Input] --> B{Validate}\n    B -->|Valid| C[Export]\n    B -->|Invalid| D[Review]\n',
    "sequence": 'sequenceDiagram\n    autonumber\n    participant User\n    participant Pipeline\n    User->>Pipeline: Import palette\n    Note over Pipeline: Preserve canonical colors\n    Pipeline-->>User: Theme files\n',
    "class": 'classDiagram\n    class Palette {\n        +colors\n    }\n    class Theme {\n        +tokens\n    }\n    Palette --> Theme : adapts\n',
    "state": 'stateDiagram-v2\n    [*] --> Draft\n    Draft --> Validated : check\n    Validated --> Exported : export\n    Exported --> [*]\n',
    "er": 'erDiagram\n    PALETTE ||--o{ TOKEN : supplies\n    PALETTE {\n        string identity\n    }\n    TOKEN {\n        string source\n    }\n',
}

CAVEATS = (
    "Reference contract: Mermaid base theme, Classic appearance, JSON initialize/CLI config; "
    "frontmatter requires Mermaid 10.5+. Init directives are a legacy compatibility format. "
    "Generation writes source only and performs no Mermaid rendering. "
    "Flowchart, sequence, class, state and ER examples exercise a bounded subset; "
    "other properties and diagram families can use renderer-derived colors. "
    "GitHub/GitLab/Obsidian use host-managed versions and may filter configuration. "
    "Notion and Confluence/plugin support is partial and requires testing in the host. "
    "No CSS injection, downloaded fonts, Neo or hand-drawn appearance is requested. "
    "Native application import/rendering and visual acceptance remain pending."
)


def configuration(tokens):
    variables = {key: tokens[token]["hex"] for key, token in VARIABLE_TOKENS.items()}
    variables.update(darkMode=True, fontFamily="system-ui, sans-serif", fontSize="16px")
    # Mermaid's site font setting can override its theme variable default.
    return {"theme": "base", "fontFamily": variables["fontFamily"], "themeVariables": variables}


def frontmatter(config):
    # JSON scalars are also valid YAML scalars; quote hex values and font strings.
    lines = ["---", "config:", "  theme: base", "  fontFamily: " + json.dumps(config["fontFamily"]), "  themeVariables:"]
    lines.extend("    " + key + ": " + json.dumps(value) for key, value in config["themeVariables"].items())
    return "\n".join([*lines, "---", ""])


def export_mermaid(result, directory, name):
    artifact = artifact_names(result)
    config = configuration(result["tokens"])
    config_file = artifact("config.json")
    (directory / config_file).write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    init = "%%{init: " + json.dumps(config) + "}%%\n"
    (directory / artifact("init.mmd")).write_text(init, encoding="utf-8")
    (directory / artifact("frontmatter.mmd")).write_text(frontmatter(config), encoding="utf-8")
    sections, registry = [], ["# Mermaid specimens", "", "Audience: Technical. Illustrative fixtures, not a business process specification.", "", "| Family | File | Purpose |", "| --- | --- | --- |"]
    for family, source in FIXTURES.items():
        filename = artifact(family + ".mmd")
        themed = frontmatter(config) + source
        (directory / filename).write_text(themed, encoding="utf-8")
        registry.append(f"| {family} | [{filename}]({filename}) | Theme integration fixture |")
        sections.append('<section><h2>' + family + '</h2><a download href="' + filename + '">Download source</a><pre>' + html.escape(themed) + '</pre></section>')
    (directory / artifact("DIAGRAMS.md")).write_text("\n".join(registry) + "\n", encoding="utf-8")
    guide = (f"# {name} / Mermaid\n\n{CAVEATS}\n\n"
             f"Pass `{config_file}` to `mmdc -c`, or parse it and pass the object to `mermaid.initialize(config)` in your application. "
             "The host owns startOnLoad and security policy. For Markdown, paste a complete `.mmd` specimen into a Mermaid fence. "
             "For an existing diagram, prepend the frontmatter fragment or the init fragment after removing its previous theme configuration; use one format at a time. "
             "The two fragments are configuration only and need a diagram body.\n\n"
             "The canvas background is also a host responsibility: apply themeVariables.background to the containing element or the CLI background option. "
             "The standalone JSON is a Mermaid configuration object, not a named built-in theme or an application installation package.\n")
    (directory / artifact("README.md")).write_text(guide, encoding="utf-8")
    preview = ('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
               '<title>Mermaid source review</title><style>body{font:16px/1.5 system-ui;max-width:1000px;margin:auto;padding:24px;background:#101820;color:#e8edf3}a{color:#a4ccdf}pre{white-space:pre-wrap;overflow-wrap:anywhere}</style>'
               '<h1>' + html.escape(name) + ' / Mermaid source review</h1><p>' + html.escape(CAVEATS) + '</p><p><a download href="' + config_file + '">Download Mermaid JSON config</a></p>' + ''.join(sections) + '</html>')
    (directory / artifact("examples.html")).write_text(preview, encoding="utf-8")
    result["mermaid"] = {"config": config_file, "theme": "base", "variable_tokens": dict(VARIABLE_TOKENS),
                         "delegated_variables": dict(DELEGATED_VARIABLES),
                         "contrast_pairs": CONTRAST_PAIRS,
                         "families": list(FIXTURES), "rendering": "not performed during generation",
                         "native_visual_acceptance": "pending", "caveats": CAVEATS}
