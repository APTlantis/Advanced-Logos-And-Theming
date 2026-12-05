"""Offline Prism pages from preserved source text and pinned vendor resources."""
import hashlib
import base64
import html
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).parent
SOURCES = ROOT / "examples/syntax"
VENDOR = ROOT / "vendor/prism"

PRISM_COLOR_CLASSES = {
    'comment prolog doctype cdata': 'comment', 'punctuation operator interpolation-punctuation': 'operator',
    'boolean constant symbol': 'constant', 'number': 'number', 'selector builtin class-name namespace': 'type',
    'tag': 'tag', 'attr-name property': 'attribute', 'string char attr-value': 'string',
    'keyword atrule': 'keyword', 'function annotation decorator': 'function', 'regex important url': 'primary',
    'entity escape': 'escape', 'inserted': 'diff_added', 'deleted': 'diff_deleted',
    'parameter variable': 'foreground',
}
PRISM_FALLBACKS = {'tag':'keyword', 'attribute':'type', 'escape':'constant',
                   'diff_added':'success', 'diff_deleted':'error'}


def syntax_bindings(tokens, aliases=None):
    aliases = aliases or {}
    bindings = {}
    for classes, role in PRISM_COLOR_CLASSES.items():
        token = aliases.get(role, role)
        if token not in tokens:
            token = PRISM_FALLBACKS[token]
        for cls in classes.split():
            bindings[cls] = token
    return bindings


def verify_vendor(directory=VENDOR):
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    for record in manifest["files"]:
        actual = hashlib.sha256((directory / record["file"]).read_bytes()).hexdigest()
        if actual != record["sha256"]:
            raise ValueError(f"Prism asset hash mismatch: {record['file']}")
    return manifest


def page(title, body, scripts="", artifact=lambda value: value):
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>' + html.escape(title) + f'</title><link rel="stylesheet" href="{artifact('prism.css')}">'
            f'<link rel="stylesheet" href="{artifact('examples.css')}"></head><body><main>' + body +
            '</main>' + scripts + '</body></html>')


def syntax(tokens, directory, artifact=lambda value: value):
    from .targets import css_tokens
    manifest = verify_vendor()
    shutil.copytree(VENDOR, directory / "vendor/prism")
    shutil.copytree(SOURCES, directory / "sources", ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '*.pyo'))
    css = css_tokens(tokens) + """
pre[class*='language-'], code[class*='language-'] {
 color:var(--apt-foreground); background:var(--apt-panel);
 font-family:Consolas, monospace; text-shadow:none; line-height:1.65;
 white-space:pre; tab-size:4;
}
pre[class*='language-'] { padding:24px; overflow:auto; }
pre[class*='language-'] ::selection, code[class*='language-']::selection {
 background:var(--apt-selection); color:var(--apt-selection-text);
}
.token.bold, .token.important { font-weight:bold; }
.token.italic { font-style:italic; }
"""
    for cls, token in syntax_bindings(tokens).items():
        css += f".token.{cls} {{ color:var(--apt-{token.replace('_', '-')}); }}\n"
    (directory / artifact('prism.css')).write_text(css, encoding="utf-8")
    (directory / artifact('examples.css')).write_text("""
*{box-sizing:border-box} body{margin:0;background:var(--apt-background);color:var(--apt-foreground);font:17px/1.6 Arial,sans-serif}
main{max-width:1100px;margin:auto;padding:clamp(16px,4vw,40px);min-width:0}
h1{line-height:1.2} a{color:var(--apt-primary)} a:focus-visible,pre:focus-visible{outline:3px solid var(--apt-primary);outline-offset:4px}
nav{display:flex;gap:12px;flex-wrap:wrap} pre{max-width:100%;border:1px solid var(--apt-border);border-radius:8px;font-size:15px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr));gap:16px;padding:0;list-style:none}
.cards li{background:var(--apt-panel);padding:20px;border:1px solid var(--apt-border);border-radius:8px}
.cards a{font-size:21px} .note{color:var(--apt-muted)}
""", encoding="utf-8")
    examples = json.loads((SOURCES / "manifest.json").read_text(encoding="utf-8"))
    scripts = ''.join(f'<script defer src="vendor/prism/{file}"></script>' for file in manifest["load_order"])
    pages = []
    cards = []
    for index, example in enumerate(examples):
        language = example["language"]
        filename = artifact(f"syntax-{language}.html")
        previous = examples[(index - 1) % len(examples)]["language"]
        following = examples[(index + 1) % len(examples)]["language"]
        source = (SOURCES / example["file"]).read_text(encoding="utf-8")
        download = base64.b64encode((SOURCES / example["file"]).read_bytes()).decode("ascii")
        body = (f'<nav aria-label="Example navigation"><a href="{artifact('examples.html')}">All languages</a>'
                f'<a href="{artifact(f'syntax-{previous}.html')}">Previous</a><a href="{artifact(f'syntax-{following}.html')}">Next</a></nav>'
                f'<h1>{html.escape(example["title"])} / syntax review</h1>'
                f'<p>{html.escape(example["description"])}</p>'
                '<p class="note">Prism 1.30.0 highlights this source locally. Example code is never executed.</p>'
                f'<a download="{example["file"]}" href="data:text/plain;base64,{download}">Download source</a>'
                f'<pre tabindex="0" aria-label="{example["title"]} source" class="language-{language}">'
                f'<code data-source="sources/{example["file"]}" class="language-{language}">{html.escape(source)}</code></pre>')
        rendered = page(example["title"] + " syntax review", body, scripts, artifact)
        (directory / filename).write_text(rendered, encoding="utf-8")
        if language == "javascript" and not hasattr(artifact, "identity"):
            (directory / artifact('syntax-example.html')).write_text(rendered, encoding="utf-8")
        pages.append(filename)
        cards.append(f'<li><a href="{filename}">{example["title"]}</a><p>{example["description"]}</p></li>')
    (directory / artifact('examples.html')).write_text(page("Syntax examples", '<h1>Syntax highlighting</h1>'
        '<p>Twelve language examples with bundled offline Prism grammars and downloadable source.</p>'
        '<p class="note">Illustrative code; host integration and native editor behavior require separate review.</p>'
        '<ul class="cards">' + ''.join(cards) + '</ul>', artifact=artifact), encoding="utf-8")
    return pages
