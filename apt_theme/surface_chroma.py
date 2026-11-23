"""Opt-in SiYuan surface experiment, after adaptation and before serialization."""
import copy
import math
from itertools import combinations

from .colors import contrast, derive, distance
from .semantics import hue_distance
from .siyuan import SURFACE_ROLES, role_tokens, validate
from .targets import SYNTAX

VARIANTS = {'original': 1.0, 'surface-c75': .75, 'surface-c50': .5, 'surface-c25': .25}


def validate_multiplier(value):
    value = float(value)
    if not math.isfinite(value) or not 0 <= value <= 1:
        raise ValueError('Surface chroma multiplier must be finite and in 0..1')
    return value


def validate_threshold(value):
    if value is None:
        return None
    value = float(value)
    if not math.isfinite(value) or value < 0:
        raise ValueError('Surface chroma threshold must be finite and nonnegative')
    return value


def conditioned_chroma(chroma, multiplier, threshold=None):
    """Uniform scaling, or compress only chroma above an illustrative threshold."""
    if threshold is None:
        return chroma * multiplier
    return chroma if chroma <= threshold else threshold + (chroma - threshold) * multiplier


def eligible(tokens):
    aliases = role_tokens(tokens)
    return {role: aliases[alias] for role, alias in SURFACE_ROLES.items()}


def measurements(original, result, multiplier, roles=None, *, threshold=None):
    before, after = original['tokens'], result['tokens']
    roles = eligible(before) if roles is None else roles
    surfaces = []
    for key in dict.fromkeys(roles.values()):
        a, b = before[key], after[key]
        requested = [a['oklch'][0], conditioned_chroma(a['oklch'][1], multiplier, threshold), a['oklch'][2]]
        surfaces.append({'token': key, 'roles': [r for r, t in roles.items() if t == key],
            'original_hex': a['hex'], 'original_oklch': a['oklch'],
            'requested_oklch': requested, 'output_hex': b['hex'], 'output_oklch': b['oklch'],
            'output_lightness_delta': b['oklch'][0] - a['oklch'][0],
            'output_hue_delta_degrees': hue_distance(a['oklch'][2], b['oklch'][2])
                if min(a['oklch'][1], b['oklch'][1]) >= .002 else None,
            'gamut_mapped': b.get('gamut_mapped', False)})
    checks = []
    def identity(check):
        return (check['foreground'], check['background'], check.get('selector'), check['required'])
    baseline = {identity(c): c for c in original['checks']}
    for check in result['checks']:
        old = baseline.get(identity(check))
        checks.append({**check, 'original_ratio': old['ratio'] if old else None,
            'new_failure': not check['pass'] and (old is None or old['pass'])})
    hierarchy = []
    for a, b in combinations(dict.fromkeys(roles.values()), 2):
        delta_before = before[b]['oklch'][0] - before[a]['oklch'][0]
        delta_after = after[b]['oklch'][0] - after[a]['oklch'][0]
        hierarchy.append({'tokens': [a, b], 'original_oklab_distance': distance(before[a], before[b]),
            'output_oklab_distance': distance(after[a], after[b]),
            'original_lightness_delta': delta_before, 'output_lightness_delta': delta_after,
            'surface_contrast': contrast(after[a], after[b]),
            'collapsed_to_same_hex': after[a]['hex'] == after[b]['hex'],
            'lightness_order_preserved': delta_before * delta_after > 0 or delta_before == delta_after == 0})
    report = {'schema': 'aptlantis.surface-chroma.v1', 'multiplier': multiplier,
        'surfaces': surfaces, 'contrast_checks': checks,
        'new_contrast_failures': [c for c in checks if c['new_failure']],
        'contrast_failures': sum(not c['pass'] for c in checks), 'hierarchy': hierarchy,
        'visual_distinguishability': 'manual review required; distances and ordering are diagnostics, not perceptual acceptance',
        'hue_limit': 'Fixed requested L/H; exported byte quantization can shift L/H, and near-neutral hue is unstable',
        'shared_token_limit': 'Table/embed/card panel uses share conditioned surfaces; foreground, state, code and feedback uses retain original colors',
        'native_application_acceptance': 'pending'}
    if threshold is not None:
        report['transformation'] = {'mode': 'illustrative_soft_ceiling', 'threshold': threshold,
            'multiplier': multiplier, 'formula': 'C if C <= T else T + k * (C - T)',
            'limit': 'Soft compression above T, not a hard maximum or an optimization target'}
    return report


def condition(result, multiplier=1.0, *, threshold=None):
    multiplier = validate_multiplier(multiplier)
    threshold = validate_threshold(threshold)
    # Exact bypass, including metadata and quantization, preserves default bytes.
    if multiplier == 1:
        return result
    if result['target'] != 'siyuan':
        raise ValueError('Surface conditioning is limited to SiYuan')
    updated = copy.deepcopy(result)
    for key in set(eligible(result['tokens']).values()):
        original = result['tokens'][key]
        chroma = original['oklch'][1]
        if threshold is not None and chroma <= threshold:
            # Exact preservation below/at T, including neutral hue and metadata.
            continue
        new_chroma = conditioned_chroma(chroma, multiplier, threshold)
        color = derive(original, chroma_scale=multiplier if threshold is None else new_chroma / chroma)
        token = updated['tokens'][key]
        token.update(color)
        token['origin'].update(requested_oklch=color['requested_oklch'],
                               gamut_mapped=color['gamut_mapped'], derived=True)
        token['origin']['surface_conditioning'] = {'multiplier': multiplier,
            'original': copy.deepcopy(original)}
        if threshold is not None:
            token['origin']['surface_conditioning'].update(mode='illustrative_soft_ceiling', threshold=threshold)
    # Preserve each check's contract and recompute against the quantized output.
    # Rebuild native checks so computed aliases (on-primary) are current too.
    updated['checks'] = [c for c in updated['checks'] if 'selector' not in c]
    for check in updated['checks']:
        background = updated['tokens'][check['background']]
        if check['foreground'].partition('_on_')[0] in SYNTAX:
            background = result['tokens'][check['background']]
            if background['hex'] != updated['tokens'][check['background']]['hex']:
                check['background_hex'] = background['hex']
        check['ratio'] = contrast(updated['tokens'][check['foreground']], background)
        check['pass'] = check['ratio'] + 1e-9 >= check['required']
    validate(updated)
    aliases = {}
    for key, token in updated['tokens'].items():
        aliases.setdefault(token['hex'], []).append(key)
    updated['unique_count'] = len(aliases)
    updated['aliases'] = [keys for keys in aliases.values() if len(keys) > 1]
    updated['surface_conditioning'] = measurements(result, updated, multiplier, threshold=threshold)
    return updated
