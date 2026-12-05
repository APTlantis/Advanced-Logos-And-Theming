"""Adapt the preserved PowerPoint template without an external authoring runtime."""
import json
import hashlib
import io
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from .colors import contrast, distance, readable

C = 'http://schemas.openxmlformats.org/drawingml/2006/chart'
R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
DCTERMS = 'http://purl.org/dc/terms/'
XSI = 'http://www.w3.org/2001/XMLSchema-instance'


def validate_core_properties(data):
    """Check QName-valued types, which ElementTree and slide checks miss."""
    namespaces = {}
    for event, item in ET.iterparse(io.BytesIO(data), events=('start-ns', 'start')):
        if event == 'start-ns':
            namespaces[item[0]] = item[1]
        elif item.tag in (f'{{{DCTERMS}}}created', f'{{{DCTERMS}}}modified'):
            value = item.get(f'{{{XSI}}}type', '')
            prefix, separator, local = value.partition(':')
            if not separator or namespaces.get(prefix) != DCTERMS or local != 'W3CDTF':
                raise ValueError('PowerPoint core timestamp has an invalid or undeclared W3CDTF namespace')


def normalize_core_properties(data):
    # xsi:type is a QName in an attribute value. ElementTree does not rewrite
    # that value when changing namespace prefixes, so preserve its declaration.
    ET.register_namespace('cp', 'http://schemas.openxmlformats.org/package/2006/metadata/core-properties')
    ET.register_namespace('dc', 'http://purl.org/dc/elements/1.1/')
    ET.register_namespace('dcterms', DCTERMS)
    ET.register_namespace('xsi', XSI)
    root = ET.fromstring(data)
    for item in root:
        if item.tag in (f'{{{DCTERMS}}}created', f'{{{DCTERMS}}}modified'):
            item.text = '2026-01-01T00:00:00Z'
            item.set(f'{{{XSI}}}type', 'dcterms:W3CDTF')
    output = ET.tostring(root, encoding='utf-8', xml_declaration=True)
    validate_core_properties(output)
    return output


TEMPLATE = Path(__file__).with_name('templates') / 'aptlantis-clogure-template.pptx'
TEMPLATE_SHA256 = 'ff78bc0f960314d5301f3533a18fe65d1a45c6c24e4139ff84e52cc675b6595d'

SLOTS = {'dk1': 'background', 'lt1': 'foreground', 'dk2': 'panel', 'lt2': 'muted',
         'accent1': 'primary', 'accent2': 'secondary', 'accent3': 'accent3',
         'accent4': 'accent4', 'accent5': 'accent5', 'accent6': 'accent6',
         'hlink': 'hyperlink', 'folHlink': 'followed_hyperlink'}


def map_colors(colors, tokens, add, check, lightness_delta):
    """Choose Office text/surface pairs, object accents and independent link assignments."""
    background = tokens['background']['oklch'][0]
    add('panel', 'background', 'alternate slide or chart background',
        lightness=max(.18, min(.35, background + .04)), chroma=.7)
    bright_surface = max(('background', 'panel'), key=lambda key: contrast(tokens[key], {'hex': '#000000'}))
    other_surface = 'background' if bright_surface == 'panel' else 'panel'
    add('foreground', 'foreground', 'primary slide and chart text', minimum=4.5, bg=bright_surface)
    check('foreground', other_surface, 4.5)
    add('muted', 'muted', 'secondary slide and chart text', minimum=4.5, bg=bright_surface)
    check('muted', other_surface, 4.5)
    for key in ('primary', 'secondary'):
        add(key, key, f'{key} accent for objects and data series', minimum=4.5, bg=bright_surface)

    # Rank the RGB values that will be exported, after applying the same gamut and
    # readability policy as add(). Ties follow canonical ID order.
    candidates = {key: readable(source, tokens[bright_surface], 4.5, min_lightness_delta=lightness_delta)
                  for key, source in sorted(colors.items())}
    eligible = {key: value for key, value in candidates.items() if contrast(value, tokens[bright_surface]) >= 4.5}
    candidates = eligible or candidates
    accents = ['primary', 'secondary']
    for key in ('accent3', 'accent4', 'accent5', 'accent6'):
        source_id = max(candidates, key=lambda candidate: min(
            distance(candidates[candidate], tokens[previous]) for previous in accents))
        add(key, None, 'categorical accent for objects and data series',
            minimum=4.5, bg=bright_surface, source_id=source_id)
        accents.append(key)

    for key, role, purpose in (('hyperlink', 'primary', 'unfollowed hyperlink text'),
                               ('followed_hyperlink', 'secondary', 'followed hyperlink text')):
        add(key, role, purpose, minimum=4.5, bg=bright_surface)
        check(key, other_surface, 4.5)

    findings = []
    for fields in ([f'accent{index}' for index in range(1, 7)], ['hlink', 'folHlink']):
        groups = {}
        for field in fields:
            groups.setdefault(tokens[SLOTS[field]]['hex'], []).append(field)
        for hex_value, names in groups.items():
            if len(names) > 1:
                findings.append({'kind': 'office_color_collision', 'fields': names, 'hex': hex_value,
                                 'sources': {field: tokens[SLOTS[field]]['origin']['source'] for field in names}})
    return {'native_slots': dict(SLOTS), 'semantic_findings': findings}
A = 'http://schemas.openxmlformats.org/drawingml/2006/main'
PRESENTATION_TYPE = b'application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml'
TEMPLATE_TYPE = b'application/vnd.openxmlformats-officedocument.presentationml.template.main+xml'


def template_parts():
    """Fail closed if the packaged reference is missing or changed."""
    if not TEMPLATE.is_file():
        raise ValueError('PowerPoint template is missing; reinstall the pipeline package')
    data = TEMPLATE.read_bytes()
    if hashlib.sha256(data).hexdigest() != TEMPLATE_SHA256:
        raise ValueError('PowerPoint template hash mismatch; restore the preserved reference')
    with zipfile.ZipFile(io.BytesIO(data)) as source:
        return {n: source.read(n) for n in source.namelist()}


def write_package(path, parts):
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as output:
        for filename, data in sorted(parts.items()):
            info = zipfile.ZipInfo(filename, (2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            output.writestr(info, data)


def sample_deck(result, directory, name, stem):
    """Keep all native layouts, objects and workbooks; adapt color definitions only.

    Byte substitutions preserve namespace declarations, including markup
    compatibility prefixes that generic XML serializers can silently discard.
    The fixed input hash makes the deliberately narrow substitutions auditable.
    """
    from .output_names import artifact_names
    artifact = artifact_names(result)
    parts = template_parts()
    slots = {slot: result['tokens'][token]['hex'][1:]
             for slot, token in result['native_slots'].items()}
    changed = []
    for filename, original in list(parts.items()):
        data = original
        if filename.startswith('ppt/') and filename.endswith('.xml'):
            if filename.startswith('ppt/theme/'):
                def scheme(match):
                    slot = match[1].decode()
                    return (b'<a:' + match[1] + b'><a:srgbClr val="' +
                            slots[slot].encode() + b'"/></a:' + match[1] + b'>')
                data, count = re.subn(
                    rb'<a:(dk1|lt1|dk2|lt2|accent[1-6]|hlink|folHlink)>.*?</a:\1>',
                    scheme, data, flags=re.DOTALL)
                if count != 12:
                    raise ValueError('PowerPoint template must define all twelve Office color slots')
            # Explicit black shadows and pale chart borders also follow the
            # generated palette. Keep alpha/effect transforms and all geometry.
            data = data.replace(b'<a:srgbClr val="000000"/>', b'<a:schemeClr val="dk1"/>')
            data = data.replace(b'<a:srgbClr val="F9F9F9"/>', b'<a:schemeClr val="lt1"/>')
            root = ET.fromstring(data)
            if not filename.startswith('ppt/theme/') and root.findall(f'.//{{{A}}}srgbClr'):
                raise ValueError('Unmapped explicit color in PowerPoint template: ' + filename)
        if data != original:
            changed.append(filename)
        parts[filename] = data
    validate_core_properties(parts['docProps/core.xml'])
    slides = sum(bool(re.fullmatch(r'ppt/slides/slide\d+\.xml', n)) for n in parts)
    layouts = sum(bool(re.fullmatch(r'ppt/slideLayouts/slideLayout\d+\.xml', n)) for n in parts)
    deck_file, template_file = artifact(stem + '-sample.pptx'), artifact(stem + '-template.potx')
    write_package(directory / deck_file, parts)
    template = dict(parts)
    if template['[Content_Types].xml'].count(PRESENTATION_TYPE) != 1:
        raise ValueError('PowerPoint template has an unexpected main content type')
    template['[Content_Types].xml'] = template['[Content_Types].xml'].replace(PRESENTATION_TYPE, TEMPLATE_TYPE)
    write_package(directory / template_file, template)
    result['sample_deck'] = {
        'file': deck_file, 'template_file': template_file, 'slides': slides,
        'layouts': layouts, 'editable': ['text', 'placeholders', 'tables', 'charts'],
        'chart_data': 'illustrative template values',
        'native_application_acceptance': 'pending',
        'source_template': TEMPLATE.name, 'source_sha256': TEMPLATE_SHA256,
        'modified_parts': changed,
        'preserved_parts': len(parts) - len(changed),
    }
    (directory / artifact('template-provenance.json')).write_text(
        json.dumps(result['sample_deck'], indent=2) + '\n', encoding='utf-8')
