"""Build a standalone two-slide PowerPoint test fixture from an exported clrScheme."""

import argparse
from io import BytesIO
from pathlib import Path
import zipfile

from lxml import etree
from pptx import Presentation
from pptx.enum.dml import MSO_THEME_COLOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.opc.constants import RELATIONSHIP_TYPE
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt


A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
R = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'


def label(slide, left, top, width, text, size, color=MSO_THEME_COLOR.LIGHT_1):
    shape = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(.55))
    run = shape.text_frame.paragraphs[0].add_run()
    run.text = text
    run.font.name = 'Aptos'
    run.font.size = Pt(size)
    run.font.color.theme_color = color
    return run


def fixture(scheme_path, output):
    scheme = etree.parse(str(scheme_path)).getroot()
    expected = ('dk1', 'lt1', 'dk2', 'lt2', *(f'accent{i}' for i in range(1, 7)), 'hlink', 'folHlink')
    if scheme.tag != A + 'clrScheme' or tuple(child.tag for child in scheme) != tuple(A + field for field in expected):
        raise ValueError('Expected the exported Office clrScheme with twelve ordered color slots')

    deck = Presentation()
    deck.slide_width, deck.slide_height = Inches(13 + 1 / 3), Inches(7.5)
    swatches, destination = [deck.slides.add_slide(deck.slide_layouts[6]) for _ in range(2)]
    for slide in (swatches, destination):
        slide.background.fill.solid()
        slide.background.fill.fore_color.theme_color = MSO_THEME_COLOR.DARK_1

    label(swatches, .75, .55, 11.5, 'PowerPoint theme colors', 32)
    for i in range(6):
        x = .85 + i * 2.0
        shape = swatches.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(1.95), Inches(1.65), Inches(1.4))
        shape.fill.solid()
        shape.fill.fore_color.theme_color = MSO_THEME_COLOR[f'ACCENT_{i + 1}']
        shape.line.fill.background()
        label(swatches, x - .08, 3.43, 1.85, f'Accent {i + 1}', 18)

    label(swatches, .75, 4.65, 11, 'Link states', 24)
    link = label(swatches, .75, 5.32, 5.6, 'Open the next slide', 21, MSO_THEME_COLOR.HYPERLINK)
    link.font.underline = True
    action = OxmlElement('a:hlinkClick')
    action.set(R + 'id', swatches.part.relate_to(destination.part, RELATIONSHIP_TYPE.SLIDE))
    action.set('action', 'ppaction://hlinksldjump')
    link._r.get_or_add_rPr().append(action)
    followed = label(swatches, 6.45, 5.32, 5.7, 'Followed hyperlink color', 21, MSO_THEME_COLOR.FOLLOWED_HYPERLINK)
    followed.font.underline = True
    label(destination, .75, .55, 11.5, 'Link destination', 32)
    label(destination, .75, 1.45, 11.5, 'The hyperlink on slide 1 opens this slide.', 21)

    buffer = BytesIO()
    deck.save(buffer)
    with zipfile.ZipFile(buffer) as source, zipfile.ZipFile(output, 'x', zipfile.ZIP_DEFLATED) as target:
        for name in source.namelist():
            data = source.read(name)
            if name == 'ppt/theme/theme1.xml':
                theme = etree.fromstring(data)
                old = theme.find(f'{A}themeElements/{A}clrScheme')
                old.getparent().replace(old, scheme)
                data = etree.tostring(theme, encoding='UTF-8', xml_declaration=True, standalone=True)
            info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            target.writestr(info, data)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scheme', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    fixture(args.scheme, args.output)
