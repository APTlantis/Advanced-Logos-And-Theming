"""Typora native CSS and paired offline Markdown/browser specimens.

No Markdown parser or browser framework is used: the paired specimens are
authored together, and the HTML is a simulation, not Typora's live renderer.
"""
import html

HOST_COLOR_PROPERTIES = ('--bg-color', '--text-color', '--side-bar-bg-color', '--control-text-color',
                         '--md-char-color', '--meta-content-color')


def theme_css(tokens):
    css = """:root {
 --bg-color:var(--apt-background); --text-color:var(--apt-foreground);
 --side-bar-bg-color:var(--apt-panel); --control-text-color:var(--apt-foreground);
 --md-char-color:var(--apt-muted); --meta-content-color:var(--apt-muted);
 --monospace: Consolas, 'Liberation Mono', monospace;
 --mermaid-theme: dark;
 --sequence-theme: simple;
 --mermaid-font-family: "trebuchet ms", verdana, arial, sans-serif;
 --mermaid-sequence-numbers: off;
 --mermaid-flowchart-curve: linear;
 --mermaid--gantt-left-padding: 75;
}
html, body { background:var(--apt-background); color:var(--apt-foreground); }
#write { box-sizing:border-box; max-width:900px; margin:auto; padding:2rem;
 line-height:1.65; overflow-wrap:anywhere; }
#typora-sidebar { background:var(--apt-panel); color:var(--apt-foreground); }
.modal-content, .dropdown-menu { background:var(--apt-elevated); color:var(--apt-foreground); }
#write h1, #write h2, #write h3, #write h4, #write h5, #write h6 {
 color:var(--apt-primary); line-height:1.3; margin:1.6em 0 .65em; font-weight:600; }
#write h1 { font-size:2rem; } #write h2 { font-size:1.65rem; }
#write h3 { font-size:1.35rem; } #write h4 { font-size:1.15rem; }
#write h5 { font-size:1rem; } #write h6 { font-size:.95rem; }
#write p { margin:.8em 0; }
#write ul, #write ol { padding-left:1.8em; margin:.8em 0; }
#write li > ul, #write li > ol { margin:.25em 0; }
#write li > p { margin:.35em 0; }
#write .task-list-item { list-style:none; }
#write .task-list-item input { accent-color:var(--apt-primary); margin-right:.5em; }
#write blockquote { margin:1em 0; padding:.25em 1em; background:var(--apt-panel);
 border-left:3px solid var(--apt-primary); color:var(--apt-foreground); }
#write hr { border:0; border-top:1px solid var(--apt-border); margin:1.8em 0; }
#write table { border-collapse:collapse; width:100%; margin:1.2em 0;
 background:var(--apt-background); color:var(--apt-foreground); }
#write th, #write td { border:1px solid var(--apt-border); padding:.55em .7em;
 vertical-align:top; overflow-wrap:anywhere; }
#write thead th { background:var(--apt-elevated); font-weight:600; }
#write tbody tr:nth-child(even) { background:var(--apt-panel); }
#write tbody tr:nth-child(odd) { background:var(--apt-background); }
#write code { font-family:var(--monospace); font-size:.92em;
 background:var(--apt-panel); color:var(--apt-foreground); padding:.12em .3em; border-radius:.2em; }
#write pre, #write .md-fences { background:var(--apt-panel); color:var(--apt-foreground);
 padding:1em; border-radius:.3em; overflow-x:auto; }
#write pre code { padding:0; border-radius:0; }
#write .CodeMirror { background:var(--apt-panel); color:var(--apt-foreground); }
#typora-source .cm-s-typora-default.CodeMirror,
#typora-source :is(.CodeMirror-scroll, .CodeMirror-sizer) { background:var(--apt-background); color:var(--apt-foreground); }
#typora-source .CodeMirror-gutters { background:var(--apt-panel); border-color:var(--apt-border); }
#typora-source .CodeMirror-linenumber { color:var(--apt-muted); }
#typora-source .CodeMirror-cursor { border-left-color:var(--apt-primary); }
#typora-source .CodeMirror-selected,
#typora-source .CodeMirror-focused .CodeMirror-selected { background:var(--apt-selection); }
#typora-source .CodeMirror-selectedtext { color:var(--apt-selection-text); }
#write a { color:var(--apt-primary); text-decoration:underline; text-underline-offset:.15em; }
#write a:focus-visible { outline:2px solid var(--apt-primary); outline-offset:2px; }
#write strong { font-weight:700; } #write em { font-style:italic; }
#write mark { background:var(--apt-selection); color:var(--apt-selection-text); padding:.1em .2em; }
#write .md-def-footnote, #write .footnotes { font-size:.9em; color:var(--apt-muted); }
#write .md-toc { padding:.7em 1em; background:var(--apt-panel); }
#write img { max-width:100%; height:auto; }
#write ::selection { background:var(--apt-selection); color:var(--apt-selection-text); }
@media screen and (max-width:600px) { #write { padding:1rem; }
 #write th, #write td { padding:.35em .2em; } }
"""
    mapping = {'keyword': 'keyword', 'string': 'string', 'number': 'number',
               'comment': 'comment', 'def': 'function', 'operator': 'operator',
               'variable-2': 'type', 'atom': 'constant'}
    for cls, role in mapping.items():
        css += f"#write .cm-s-inner .cm-{cls}, #typora-source .cm-s-typora-default .cm-{cls} {{ color:var(--apt-{role}); }}\n"
    for role in ('keyword', 'string', 'number', 'function', 'type', 'operator', 'constant', 'comment'):
        css += f"#write .hljs-{role} {{ color:var(--apt-{role}); }}\n"
    for state, pseudo in (('hover', ':hover'), ('pressed', ':active')):
        key = 'primary_' + state
        if key in tokens:
            css += f"#write a{pseudo} {{ color:var(--apt-{key.replace('_', '-')}); }}\n"
    return css


def specimens(name, artifact=lambda value: value):
    md, body = [], []
    def add(markdown, markup):
        md.append(markdown)
        body.append(markup)
    add('# Markdown stress test', '<h1>Markdown stress test</h1>')
    add(f'{name}: illustrative fixtures. Native Typora review remains pending.',
        f'<p>{html.escape(name)}: browser simulation using exported CSS. Native Typora review remains pending.</p>')
    add('[TOC]', '<nav class="md-toc" aria-label="Table of contents"><a href="#tables">Tables</a> · <a href="#structures">Structures</a></nav>')
    add('## Tables', '<h2 id="tables">Tables</h2>')
    def table(label, headers, rows, align=None, table_id=''):
        align = align or ['left'] * len(headers)
        separator = {'left': ':---', 'center': ':---:', 'right': '---:'}
        source = ['| ' + ' | '.join(headers) + ' |', '| ' + ' | '.join(separator[a] for a in align) + ' |']
        source += ['| ' + ' | '.join(row) + ' |' for row in rows]
        def cells(row, tag):
            return ''.join(f'<{tag} style="text-align:{a}">{value}</{tag}>' for a, value in zip(align, row))
        rendered = f'<h3>{label}</h3><table id="{table_id}"><thead><tr>{cells(headers, "th")}</tr></thead><tbody>'
        rendered += ''.join('<tr>' + cells(row, 'td') + '</tr>' for row in rows) + '</tbody></table>'
        add('### ' + label + '\n\n' + '\n'.join(source), rendered)
    table('Alignment', ['Left', 'Center', 'Right'], [['Alpha', 'Beta', '123'], ['Gamma', 'Delta', '456']],
          ['left', 'center', 'right'], 'alignment')
    long_url = 'https://example.invalid/' + 'long-reference-' * 12
    table('Long content', ['Item', 'Description'], [['URL', long_url], ['Formatting', '**Bold**, *italic*, `code`']], table_id='long-content')
    # HTML inline formatting corresponds to the authored Markdown fixture.
    body[-1] = body[-1].replace('**Bold**, *italic*, `code`', '<strong>Bold</strong>, <em>italic</em>, <code>code</code>')
    table('Tall table: 100 rows', ['Row', 'Name', 'Value'],
          [[str(i), f'Sample {i:03}', str(i * 7)] for i in range(1, 101)], table_id='tall')
    table('Wide table: 12 columns', [f'C{i}' for i in range(1, 13)],
          [[str(i * j) for j in range(1, 13)] for i in range(1, 9)], table_id='wide')
    add('## Structures', '<h2 id="structures">Structures</h2>')
    for level in range(3, 7):
        add('#' * level + f' Heading level {level}', f'<h{level}>Heading level {level}</h{level}>')
    add('Paragraph with **strong**, *emphasis*, ~~deleted~~, ==highlight== and `inline code`.\n\nA second paragraph with a [local link](#tables) and footnote.[^1]',
        '<p>Paragraph with <strong>strong</strong>, <em>emphasis</em>, <del>deleted</del>, <mark>highlight</mark> and <code>inline code</code>.</p><p>A second paragraph with a <a href="#tables">local link</a> and footnote.<sup><a href="#footnote-1">1</a></sup></p>')
    add('- First item\n  - Nested item\n    1. Ordered child\n- Second item\n\n1. Ordered item\n2. Another item',
        '<ul><li>First item<ul><li>Nested item<ol><li>Ordered child</li></ol></li></ul></li><li>Second item</li></ul><ol><li>Ordered item</li><li>Another item</li></ol>')
    add('- [ ] Pending task\n- [x] Completed task', '<ul class="task-list"><li class="task-list-item"><label><input type="checkbox">Pending task</label></li><li class="task-list-item"><label><input type="checkbox" checked>Completed task</label></li></ul>')
    add('> A quotation with a [link](#tables).\n>\n> > A nested quotation.', '<blockquote><p>A quotation with a <a href="#tables">link</a>.</p><blockquote><p>A nested quotation.</p></blockquote></blockquote>')
    add('---', '<hr>')
    add('```python\n# Example only\ndef answer():\n    return "gold", 32\n```', '<pre class="md-fences cm-s-inner"><code><span class="cm-comment"># Example only</span>\n<span class="cm-keyword">def</span> <span class="cm-def">answer</span>():\n    <span class="cm-keyword">return</span> <span class="cm-string">"gold"</span>, <span class="cm-number">32</span></code></pre>')
    add('## Diagrams', '<h2 id="diagrams">Diagrams</h2>')
    note = ('Native Typora review required: enable Diagrams in Preferences > Markdown. '
            'The browser simulation displays source only; it does not render diagrams.')
    add(note, f'<p>{html.escape(note)}</p>')
    diagrams = (
        ('Sequence: simple style', 'sequence',
         'Alice->Bob: Review theme\nBob-->Alice: Ready'),
        ('Mermaid flowchart: dark theme and linear curves', 'mermaid',
         'graph LR\n    A[Canonical palette] --> B[Typora theme]\n    B --> C{Review}\n    C -->|Pass| D[Ready]'),
        ('Mermaid sequence: per-diagram numbering override', 'mermaid',
         '%%{init: {"sequence": {"showSequenceNumbers": true}}}%%\n'
         'sequenceDiagram\n    Alice->>Bob: Review theme\n    Bob-->>Alice: Ready'),
        ('Mermaid Gantt: default left padding', 'mermaid',
         'gantt\n    title Theme review\n    dateFormat YYYY-MM-DD\n'
         '    section Validation\n    Static checks :a1, 2026-10-25, 1d\n'
         '    Native review :a2, after a1, 1d'),
    )
    for label, language, source in diagrams:
        add(f'### {label}\n\n```{language}\n{source}\n```',
            f'<h3>{html.escape(label)}</h3><pre class="diagram-source"><code>'
            f'{html.escape(source)}</code></pre>')
    add(f"![Local palette swatch]({artifact('example-image.png')})", f'<p><img src="{artifact('example-image.png')}" alt="Local palette swatch"></p>')
    add('[^1]: Footnote text with a [return link](#structures).', '<div class="md-def-footnote" id="footnote-1"><p>1: Footnote text with a <a href="#structures">return link</a>.</p></div>')
    return '\n\n'.join(md) + '\n', '\n'.join(body)


def export_examples(result, directory, name, css_filename):
    from .output_names import artifact_names
    artifact = artifact_names(result)
    from .report import swatch
    markdown, markup = specimens(name, artifact)
    (directory / artifact('examples.md')).write_text(markdown, encoding='utf-8')
    source_mode = ('<section aria-labelledby="source-mode-title" style="box-sizing:border-box;max-width:900px;margin:auto;padding:0 2rem 2rem">'
                   '<h2 id="source-mode-title">Source mode specimen</h2>'
                   '<div id="typora-source"><div class="CodeMirror cm-s-typora-default">'
                   '<div class="CodeMirror-gutters"><span class="CodeMirror-linenumber">1</span></div>'
                   '<pre class="CodeMirror-scroll"><span class="cm-comment"># Source heading</span>\n'
                   '<span class="cm-keyword">return</span> <span class="cm-number">32</span></pre>'
                   '</div></div></section>')
    document = ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
                '<meta name="viewport" content="width=device-width,initial-scale=1">'
                f'<title>{html.escape(name)} — Typora browser simulation</title>'
                f'<link rel="stylesheet" href="{html.escape(css_filename, quote=True)}">'
                '</head><body><main id="write">' + markup + '</main>' + source_mode + '</body></html>')
    (directory / artifact('examples.html')).write_text(document, encoding='utf-8')
    swatch({k: result['tokens'][k] for k in ('background', 'panel', 'elevated', 'primary')},
           directory / artifact('example-image.png'), 'Local theme surfaces and accent')
    result['examples'] = [artifact('examples.html'), artifact('examples.md')]
