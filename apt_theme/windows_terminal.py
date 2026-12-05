"""Windows Terminal scheme bindings and ANSI differentiation."""

from .colors import contrast, derive
from .targets import ANSI


ANSI_PAIRS = tuple((color, 'bright' + color.title()) for color in ANSI)
SLOTS = {'background': 'background', 'foreground': 'foreground',
         'cursorColor': 'cursor', 'selectionBackground': 'selection',
         **{key: key for pair in ANSI_PAIRS for key in pair}}
BRIGHT_STEP = .08
ANSI_CONTRAST = 4.5


def refine(colors, tokens, checks, record):
    background = tokens['background']
    used = set()
    findings = []
    for normal_key, bright_key in ANSI_PAIRS:
        normal, bright = tokens[normal_key], tokens[bright_key]
        source_id = normal['origin']['source']
        source = colors[source_id]
        if bright['oklch'][0] <= normal['oklch'][0]:
            # Keep a readable near-white anchor above derive()'s lightness cap.
            lighter = max((normal, bright), key=lambda color: color['oklch'][0])
            regular = derive(source, lighter['oklch'][0] - BRIGHT_STEP)
            if contrast(regular, background) >= ANSI_CONTRAST:
                normal, bright = regular, lighter
            else:
                # At the readability ceiling equal colors are preferable to a reversal.
                normal = bright = lighter

        if {normal['hex'], bright['hex']} & used:
            lightness = normal['oklch'][0]
            # Reuse the bright-variant step so a correction is more than a one-byte RGB change.
            offsets = (sign * step * BRIGHT_STEP for step in range(1, 13) for sign in (1, -1))
            for offset in offsets:
                level = lightness + offset
                if not .01 <= level < .99:
                    continue
                candidate = derive(source, level)
                highlight = derive(source, level + BRIGHT_STEP)
                if (highlight['oklch'][0] > candidate['oklch'][0]
                        and not {candidate['hex'], highlight['hex']} & used
                        and min(contrast(candidate, background), contrast(highlight, background)) >= ANSI_CONTRAST):
                    normal, bright = candidate, highlight
                    break

        for key, color, purpose in ((normal_key, normal, 'regular ANSI color'),
                                    (bright_key, bright, 'bright ANSI color')):
            record(key, source_id, purpose, dict(color))
            used.add(color['hex'])
        if bright['oklch'][0] <= normal['oklch'][0]:
            findings.append({'kind': 'ansi_bright_indistinguishable', 'fields': [normal_key, bright_key],
                             'source': source_id})

    groups = {}
    for pair in ANSI_PAIRS:
        for key in pair:
            groups.setdefault(tokens[key]['hex'], []).append(key)
    for hex_value, names in groups.items():
        if len(names) > 1:
            findings.append({'kind': 'ansi_color_collision', 'fields': names, 'hex': hex_value,
                             'sources': {key: tokens[key]['origin']['source'] for key in names}})
    for check in checks:
        if check['foreground'] in SLOTS and check['background'] == 'background':
            ratio = contrast(tokens[check['foreground']], background)
            check['ratio'] = ratio
            check['pass'] = ratio + 1e-9 >= check['required']

    diagnostic_contrast = []
    for foreground, surface in (('black', 'brightWhite'), ('brightWhite', 'black'),
                                ('foreground', 'blue'), ('background', 'brightYellow')):
        ratio = contrast(tokens[foreground], tokens[surface])
        diagnostic_contrast.append({'foreground': foreground, 'background': surface, 'ratio': ratio,
                                    'reference': ANSI_CONTRAST, 'meets_reference': ratio >= ANSI_CONTRAST})
    return {'native_slots': dict(SLOTS), 'semantic_findings': findings,
            'diagnostic_contrast': diagnostic_contrast}
