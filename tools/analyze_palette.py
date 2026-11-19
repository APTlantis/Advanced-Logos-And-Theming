#!/usr/bin/env python3
"""
analyze_palette.py - Automated analysis and semantic role recommender for palette.toml manifests.
Part of the pipeline-brand-generator skill.

Save either or both reports (parent directories are created as needed):
    python tools/analyze_palette.py palette.toml --output-json reports/audit.json
    python tools/analyze_palette.py palette.toml --output-markdown reports/audit.md
    python tools/analyze_palette.py palette.toml --output-json reports/audit.json --output-markdown reports/audit.md
Existing console output and --json behavior are preserved.
Report filenames are prefixed with the manifest's parent directory name:
    output/dnf-Zig/palette.toml + reports/audit.json -> reports/dnf-Zig-audit.json
Named palettes use their filename without '-palette.toml' as the prefix.
Quoted glob patterns are supported; use ** to search nested directories:
    python tools/analyze_palette.py "output/*/siyuan/*siyuan-palette.toml" --output-json reports/audit.json

Every token group under [palette] is read ([palette.canonical], [palette.derived], ...).
Analysis modes (--mode):
    auto       declared mode when the manifest has [roles.tokens], otherwise recommend mode
    declared   audit the manifest's own role assignments; contrast pairs come from
               [validation].checks and are recomputed from hex values
    recommend  heuristic semantic role recommendations (intended for 32-color source palettes)
When several palettes match, unreadable or colorless files are skipped with a warning and a
batch summary is printed; with --output-json/--output-markdown it is also saved as
<name>-summary.<ext> next to the per-palette reports (audit.json -> audit-summary.json).
"""

import sys
import math
import json
import argparse
import glob
from pathlib import Path

try:
    import tomllib
except ImportError:
    try:
        import tomli as tomllib
    except ImportError:
        sys.exit("Error: Python 3.11+ tomllib or tomli package required to parse TOML.")

HEX_DIGITS = set("0123456789ABCDEF")
# Fallback pairs for declared-role palettes without recorded [validation].checks.
DEFAULT_TEXT_ROLES = ["foreground", "muted", "comment", "primary", "secondary", "keyword", "string", "number",
                      "function", "type", "operator", "constant", "warning", "error", "success", "info"]
DEFAULT_SURFACE_ROLES = ["background", "panel", "elevated"]


def srgb_to_linear(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def normalize_hex(value):
    text = str(value).strip().lstrip('#').upper()
    if len(text) == 3:
        text = ''.join(c * 2 for c in text)
    if len(text) == 8:
        text = text[:6]  # ignore alpha
    if len(text) != 6 or not set(text) <= HEX_DIGITS:
        raise ValueError(f"invalid hex color {value!r}")
    return "#" + text

def hex_to_rgb(hex_str):
    hex_str = normalize_hex(hex_str)[1:]
    return [int(hex_str[i:i + 2], 16) for i in (0, 2, 4)]

def get_luminance(hex_str):
    r, g, b = hex_to_rgb(hex_str)
    return 0.2126 * srgb_to_linear(r) + 0.7152 * srgb_to_linear(g) + 0.0722 * srgb_to_linear(b)

def get_contrast_ratio(hex1, hex2):
    l1 = get_luminance(hex1)
    l2 = get_luminance(hex2)
    lighter = max(l1, l2)
    darker = min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)

def oklch_from_hex(hex_str):
    """Compute OKLCH for tokens that do not record it."""
    r, g, b = (srgb_to_linear(v) for v in hex_to_rgb(hex_str))
    l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    big_l = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s
    a = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s
    bb = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s
    return big_l, math.hypot(a, bb), math.degrees(math.atan2(bb, a)) % 360.0

def get_hue_category(hue):
    """Categorize hue in degrees (0 - 360)."""
    h = hue % 360.0
    if 15 <= h < 50:
        return "orange"
    elif 50 <= h < 95:
        return "amber_yellow"
    elif 95 <= h < 135:
        return "lime_olive"
    elif 135 <= h < 165:
        return "green_emerald"
    elif 165 <= h < 205:
        return "cyan_teal"
    elif 205 <= h < 265:
        return "blue"
    elif 265 <= h < 315:
        return "violet_purple"
    elif 315 <= h < 345:
        return "magenta_pink"
    else:
        return "red"

def hue_spread(hues):
    """Smallest arc (degrees) containing every hue, accounting for wrap-around at 360."""
    ordered = sorted(h % 360.0 for h in hues)
    if len(ordered) < 2:
        return 0.0
    gaps = [b - a for a, b in zip(ordered, ordered[1:])] + [ordered[0] + 360.0 - ordered[-1]]
    return 360.0 - max(gaps)

def token_groups(palette):
    """Return [(group_name, {token: entry})] for every token table under [palette]."""
    groups = []
    direct = {k: v for k, v in palette.items() if isinstance(v, dict) and "hex" in v}
    if direct:
        groups.append(("palette", direct))
    for name, table in palette.items():
        if isinstance(table, dict) and "hex" not in table and any(
                isinstance(v, dict) and "hex" in v for v in table.values()):
            groups.append((name, table))
    return groups

def parse_color(key, val, group):
    hex_code = normalize_hex(val["hex"])
    oklch = val.get("oklch")
    if isinstance(oklch, dict) and {"l", "c", "h"} <= set(oklch):
        l_val, c_val, h_val = (float(oklch[k]) for k in ("l", "c", "h"))
    elif isinstance(oklch, (list, tuple)) and len(oklch) == 3:
        l_val, c_val, h_val = (float(v) for v in oklch)
    else:
        l_val, c_val, h_val = oklch_from_hex(hex_code)
    origin = val.get("origin", {}) if isinstance(val.get("origin"), dict) else {}
    return {
        "id": key,
        "group": group,
        "hex": hex_code,
        "l": l_val,
        "c": c_val,
        "h": h_val,
        "weight": float(val.get("weight", 1.0)),
        "rgb": val.get("rgb", hex_to_rgb(hex_code)),
        "origin_source": origin.get("source"),
        "gamut_mapped": bool(origin.get("gamut_mapped", False)),
        "hue_cat": get_hue_category(h_val) if c_val >= 0.025 else "neutral",
    }

def parse_palette_toml(file_path):
    with open(file_path, "rb") as f:
        data = tomllib.load(f)

    theme = data.get("theme", {})
    name = theme.get("name", "Unknown-Theme")
    variant = str(theme.get("variant", "dark")).lower()
    prefix = theme.get("prefix") or theme.get("theme_identity", {}).get("prefix", "brand")
    slug = theme.get("slug") or theme.get("theme_identity", {}).get("slug", "default")
    transformation = data.get("transformation", {})

    colors = []
    seen = set()
    group_counts = {}
    for group, table in token_groups(data.get("palette", {})):
        for key, val in table.items():
            if not isinstance(val, dict) or "hex" not in val:
                continue
            color = parse_color(key, val, group)
            if key in seen:
                color["id"] = f"{group}.{key}"
            seen.add(color["id"])
            colors.append(color)
            group_counts[group] = group_counts.get(group, 0) + 1

    roles = data.get("roles", {}).get("tokens", {})
    checks = data.get("validation", {}).get("checks", [])
    return {
        "name": name,
        "variant": variant,
        "prefix": prefix,
        "slug": slug,
        "profile": transformation.get("profile"),
        "declared_count": transformation.get("actual_count", theme.get("final_colors")),
        "declared_unique_hex": transformation.get("unique_hex_count"),
        "group_counts": group_counts,
        "roles": {str(k): str(v) for k, v in roles.items()} if isinstance(roles, dict) else {},
        "recorded_checks": [c for c in checks if isinstance(c, dict)] if isinstance(checks, list) else [],
        "colors": colors,
    }

def common_edge_cases(palette_info, colors):
    edge_cases = []
    declared_count = palette_info.get("declared_count")
    if declared_count is not None and declared_count != len(colors):
        edge_cases.append(f"token_count_mismatch: Manifest declares {declared_count} tokens but contains {len(colors)} palette entries.")
    unique_hex = len({c["hex"] for c in colors})
    declared_unique = palette_info.get("declared_unique_hex")
    if declared_unique is not None and declared_unique != unique_hex:
        edge_cases.append(f"unique_hex_mismatch: Manifest declares {declared_unique} unique hex values but contains {unique_hex}.")
    max_c = max(c["c"] for c in colors)
    if max_c < 0.04:
        edge_cases.append("near_monochrome_achromatic: Palette lacks saturated accents (max chroma < 0.04).")
    chromatic = [c["h"] for c in colors if c["c"] >= 0.04]
    if chromatic:
        spread = hue_spread(chromatic)
        if spread < 30:
            edge_cases.append(f"single_narrow_hue: Chromatic colors span only {spread:.1f}° of hue.")
    by_l = sorted(colors, key=lambda x: x["l"])
    max_contrast = get_contrast_ratio(by_l[-1]["hex"], by_l[0]["hex"])
    if max_contrast < 4.5:
        edge_cases.append(f"insufficient_overall_contrast: Maximum palette contrast ratio is only {max_contrast:.2f}:1 (fails WCAG AA 4.5:1).")
    mapped = [c["id"] for c in colors if c["gamut_mapped"]]
    if mapped:
        edge_cases.append(f"gamut_mapped_tokens: {len(mapped)} token(s) were gamut mapped: {', '.join(mapped)}.")
    return edge_cases, unique_hex

def role_color(c):
    return {"id": c["id"], "group": c["group"], "hex": c["hex"], "l": c["l"], "c": c["c"], "h": c["h"],
            "origin": c["origin_source"]}

def contrast_entry(text_role, text, surface_role, surface, required=4.5, recorded=None):
    ratio = get_contrast_ratio(text["hex"], surface["hex"])
    entry = {
        "surface_role": surface_role,
        "surface_token": surface["id"],
        "surface_hex": surface["hex"],
        "text_role": text_role,
        "text_token": text["id"],
        "text_hex": text["hex"],
        "ratio": round(ratio, 2),
        "required": required,
        "passes": ratio >= required,
        "passes_aa": ratio >= 4.5,
        "passes_aa_large": ratio >= 3.0,
    }
    if recorded is not None:
        entry["recorded_ratio"] = None if recorded.get("ratio") is None else round(float(recorded["ratio"]), 2)
        entry["recorded_pass"] = recorded.get("pass")
    return entry

def analyze_declared(palette_info, colors, edge_cases):
    by_id = {c["id"]: c for c in colors}
    roles = palette_info["roles"]
    declared, missing = {}, []
    for role, token in roles.items():
        if token in by_id:
            declared[role] = by_id[token]
        else:
            missing.append(f"{role}->{token}")
    if missing:
        edge_cases.append(f"missing_role_token: Roles reference absent tokens: {', '.join(missing)}.")
    assigned = set(roles.values())
    unassigned = [c["id"] for c in colors if c["id"] not in assigned]

    def resolve(name):
        if name in declared:
            return name, declared[name]
        if name in by_id:
            return name, by_id[name]
        return name, None

    checks, unresolved = [], []
    recorded = palette_info["recorded_checks"]
    if recorded:
        for rec in recorded:
            (t_role, text), (s_role, surface) = resolve(str(rec.get("foreground"))), resolve(str(rec.get("background")))
            if text is None or surface is None:
                unresolved.append(f"{t_role} on {s_role}")
                continue
            checks.append(contrast_entry(t_role, text, s_role, surface, float(rec.get("required", 4.5)), rec))
    else:
        pairs = [(t, s) for s in DEFAULT_SURFACE_ROLES for t in DEFAULT_TEXT_ROLES] + [("selection_text", "selection")]
        for t, s in pairs:
            (t_role, text), (s_role, surface) = resolve(t), resolve(s)
            if text is not None and surface is not None:
                checks.append(contrast_entry(t_role, text, s_role, surface))
    if unresolved:
        edge_cases.append(f"unresolved_contrast_pairs: {', '.join(unresolved)}.")
    failures = [c for c in checks if not c["passes"]]
    if failures:
        edge_cases.append(f"contrast_failures: {len(failures)} of {len(checks)} contrast checks fall below their required ratio.")
    disagreements = [c for c in checks if "recorded_ratio" in c and (
        (c["recorded_ratio"] is not None and abs(c["recorded_ratio"] - c["ratio"]) > 0.01)
        or (c["recorded_pass"] is not None and bool(c["recorded_pass"]) != c["passes"]))]
    if disagreements:
        edge_cases.append(f"recorded_contrast_mismatch: {len(disagreements)} recorded check(s) disagree with recomputed values.")
    return {
        "declared_roles": {role: role_color(c) for role, c in declared.items()},
        "unassigned_tokens": unassigned,
        "contrast_checks": checks,
        "contrast_source": "recorded validation pairs" if recorded else "default pairs",
    }

def analyze_recommend(palette_info, colors):
    variant = palette_info["variant"]
    # Sort colors by lightness
    by_l = sorted(colors, key=lambda x: x["l"])
    # Sort colors by chroma (descending)
    by_chroma = sorted(colors, key=lambda x: x["c"], reverse=True)

    # Semantic Role Recommendations
    mappings = {}
    if variant == "dark":
        # Void / Canvas: lowest lightness, prioritizing high weight if available
        # Highest weight among the bottom 3 lightness colors
        bottom_3 = by_l[:min(3, len(by_l))]
        canvas_candidates = sorted(bottom_3, key=lambda x: x["weight"], reverse=True)
        void_color = by_l[0]
        canvas_color = canvas_candidates[0] if canvas_candidates[0]["id"] != void_color["id"] else (by_l[1] if len(by_l) > 1 else void_color)

        mappings["surface-void"] = void_color
        mappings["surface-canvas"] = canvas_color

        # Surfaces: subsequent lightness steps
        surfaces = [c for c in by_l if c["l"] > canvas_color["l"] and c["l"] < 0.32]
        mappings["surface-base"] = surfaces[0] if len(surfaces) > 0 else (by_l[2] if len(by_l) > 2 else canvas_color)
        mappings["surface-raised"] = surfaces[1] if len(surfaces) > 1 else (by_l[3] if len(by_l) > 3 else mappings["surface-base"])
        mappings["surface-overlay"] = surfaces[2] if len(surfaces) > 2 else (by_l[4] if len(by_l) > 4 else mappings["surface-raised"])

        # Borders: mid-low lightness (0.30 to 0.45)
        border_pool = [c for c in by_l if 0.28 <= c["l"] <= 0.48]
        if not border_pool:
            border_pool = [c for c in by_l if c["l"] < 0.50][3:]
        mappings["border-subtle"] = border_pool[0] if len(border_pool) > 0 else mappings["surface-raised"]
        mappings["border-default"] = border_pool[1] if len(border_pool) > 1 else mappings["border-subtle"]
        mappings["border-strong"] = border_pool[2] if len(border_pool) > 2 else mappings["border-default"]
        mappings["border-interactive"] = border_pool[3] if len(border_pool) > 3 else mappings["border-strong"]

        # Text: highest lightness
        text_pool = [c for c in by_l if c["l"] >= 0.60]
        if not text_pool:
            text_pool = by_l[-4:]
        mappings["text-display"] = by_l[-1]
        mappings["text-primary"] = by_l[-2] if len(by_l) > 1 else by_l[-1]
        mappings["text-secondary"] = text_pool[-3] if len(text_pool) >= 3 else text_pool[0]
        mappings["text-muted"] = text_pool[-4] if len(text_pool) >= 4 else text_pool[0]
        mappings["text-disabled"] = [c for c in by_l if 0.50 <= c["l"] <= 0.65][0] if any(0.50 <= c["l"] <= 0.65 for c in by_l) else by_l[len(by_l)//2]
        mappings["text-inverse"] = void_color

        # Primary Brand & Accents: high chroma colors
        high_chroma = [c for c in by_chroma if c["c"] >= 0.05 and c["l"] >= 0.40]
        if not high_chroma:
            high_chroma = by_chroma[:4]

        # Categorize by hue
        hue_groups = {}
        for c in high_chroma:
            cat = c["hue_cat"]
            hue_groups.setdefault(cat, []).append(c)

        # Assign brand primary (preferring teal/cyan, blue, or highest chroma)
        primary_candidates = hue_groups.get("cyan_teal", []) or hue_groups.get("blue", []) or hue_groups.get("green_emerald", []) or high_chroma
        brand_primary = primary_candidates[0] if primary_candidates else by_chroma[0]
        mappings["brand-primary"] = brand_primary

        # Brand hover & active
        same_hue_pool = [c for c in colors if c["hue_cat"] == brand_primary["hue_cat"] and c["id"] != brand_primary["id"]]
        if same_hue_pool:
            # Hover: slightly lighter or darker with high chroma
            hover = sorted(same_hue_pool, key=lambda x: abs(x["l"] - (brand_primary["l"] - 0.05)))[0]
            press = sorted(same_hue_pool, key=lambda x: abs(x["l"] - (brand_primary["l"] - 0.20)))[0]
            mappings["brand-primary-hover"] = hover
            mappings["brand-primary-press"] = press
        else:
            mappings["brand-primary-hover"] = brand_primary
            mappings["brand-primary-press"] = brand_primary

        # Secondary / Solar Accent: look for yellow/amber or complementary hue
        accent_candidates = hue_groups.get("amber_yellow", []) or hue_groups.get("orange", []) or [c for c in high_chroma if c["hue_cat"] != brand_primary["hue_cat"]]
        mappings["accent-solar"] = accent_candidates[0] if accent_candidates else by_chroma[min(1, len(by_chroma) - 1)]
        mappings["accent-solar-bright"] = accent_candidates[1] if len(accent_candidates) > 1 else mappings["accent-solar"]

    else:
        # Light variant logic
        mappings["surface-canvas"] = by_l[-1]
        mappings["surface-base"] = by_l[-2] if len(by_l) > 1 else by_l[-1]
        mappings["surface-raised"] = by_l[-3] if len(by_l) > 2 else by_l[-1]
        mappings["border-subtle"] = by_l[-4] if len(by_l) > 3 else by_l[0]
        mappings["text-primary"] = by_l[0]
        mappings["text-secondary"] = by_l[1] if len(by_l) > 1 else by_l[0]
        mappings["brand-primary"] = by_chroma[0]
        mappings["accent-solar"] = by_chroma[1] if len(by_chroma) > 1 else by_chroma[0]

    # Verify contrast matrix against primary surfaces; label rows by the role tested,
    # not by the first role that happens to share the same token.
    contrast_report = []
    for s_role in ("surface-canvas", "surface-base"):
        s = mappings.get(s_role)
        if not s:
            continue
        for t_role in ("text-display", "text-primary", "text-secondary", "text-muted"):
            t = mappings.get(t_role)
            if t:
                contrast_report.append(contrast_entry(t_role, t, s_role, s))

    return {
        "recommended_roles": {role: role_color(c) for role, c in mappings.items()},
        "contrast_checks": contrast_report,
    }

def analyze_palette(palette_info, mode="auto"):
    colors = palette_info["colors"]
    if not colors:
        return {"error": "No colors found in palette."}
    if mode == "auto":
        mode = "declared" if palette_info.get("roles") else "recommend"
    if mode == "declared" and not palette_info.get("roles"):
        return {"error": "No [roles.tokens] table; declared mode is unavailable (use --mode recommend)."}

    edge_cases, unique_hex = common_edge_cases(palette_info, colors)
    result = {
        "theme": palette_info["name"],
        "variant": palette_info["variant"],
        "prefix": palette_info["prefix"],
        "slug": palette_info["slug"],
        "profile": palette_info.get("profile"),
        "mode": mode,
        "total_colors": len(colors),
        "token_groups": palette_info.get("group_counts", {}),
        "unique_hex_count": unique_hex,
        "edge_cases": edge_cases,
    }
    if mode == "declared":
        result.update(analyze_declared(palette_info, colors, edge_cases))
    else:
        result.update(analyze_recommend(palette_info, colors))
    return result

def status_label(check):
    if check["passes"]:
        return "PASS (Normal & Large)" if check["passes_aa"] else ("PASS (Large Only)" if check["passes_aa_large"] else "PASS")
    return "FAIL (Large Only)" if check["required"] > 3.0 and check["passes_aa_large"] else "FAIL"

def token_summary(result):
    groups = ", ".join(f"{n} {g}" for g, n in result.get("token_groups", {}).items())
    return f"{result['total_colors']} ({groups}; {result.get('unique_hex_count', '?')} unique hex)"

def render_markdown(result):
    """Render the same analysis as a portable Markdown report."""
    def cell(value):
        return str(value).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("|", "&#124;").replace("\r", " ").replace("\n", " ")

    if "error" in result:
        return f"# Palette audit\n\n{cell(result['error'])}\n"

    declared = result.get("mode") == "declared"
    lines = [f"# Theme audit: {cell(result['theme'])}", ""]
    if result.get("source_file"):
        lines.append(f"Source: `{result['source_file']}`  ")
    lines.extend([
        f"Mode: {'declared target roles' if declared else 'heuristic recommendations'}  ",
        f"Variant: {cell(result['variant'])}  ",
        f"Prefix: {cell(result['prefix'])} | Slug: {cell(result['slug'])}"
        + (f" | Profile: {cell(result['profile'])}" if result.get("profile") else "") + "  ",
        f"Palette tokens: {result['total_colors']}  ",
        f"Token groups: {cell(token_summary(result))}",
        "",
        "## Detected edge cases / warnings",
        "",
    ])
    lines.extend(f"- {cell(warning)}" for warning in result["edge_cases"])
    if not result["edge_cases"]:
        lines.append("None detected.")
    roles = result["declared_roles"] if declared else result["recommended_roles"]
    lines.extend([
        "", "## Declared roles" if declared else "## Recommended semantic roles", "",
        "| Role | Token | Group | Hex | L | C | H | Origin |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ])
    for role, color in roles.items():
        lines.append(f"| {cell(role)} | {cell(color['id'])} | {cell(color['group'])} | {cell(color['hex'])} | {color['l']:.3f} | {color['c']:.4f} | {color['h']:.1f} | {cell(color.get('origin') or '')} |")
    if declared and result.get("unassigned_tokens"):
        lines.extend(["", f"Tokens without a declared role: {cell(', '.join(result['unassigned_tokens']))}"])
    lines.extend(["", "## WCAG accessibility and contrast ratios", ""])
    if declared:
        lines.extend([
            f"Pairs: {cell(result['contrast_source'])}. Ratios are recomputed from palette hex values; they do not "
            "establish native application rendering or property usage.", "",
            "| Text role | Surface role | Ratio | Required | Result | Recorded |",
            "| --- | --- | --- | --- | --- | --- |",
        ])
        for check in result["contrast_checks"]:
            recorded = check.get("recorded_ratio")
            recorded = "" if recorded is None else f"{recorded:.2f}:1"
            lines.append(f"| {cell(check['text_role'])} | {cell(check['surface_role'])} | {check['ratio']:.2f}:1 | {check['required']:g}:1 | {status_label(check)} | {recorded} |")
    else:
        lines.extend([
            "| Text role | Surface role | Ratio | WCAG AA |",
            "| --- | --- | --- | --- |",
        ])
        for check in result["contrast_checks"]:
            lines.append(f"| {cell(check['text_role'])} | {cell(check['surface_role'])} | {check['ratio']:.2f}:1 | {status_label(check)} |")
    return "\n".join(lines) + "\n"


def summary_row(result):
    checks = result.get("contrast_checks", [])
    worst = min(checks, key=lambda c: c["ratio"]) if checks else None
    return {
        "report": result.get("report_prefix"),
        "source_file": result.get("source_file"),
        "theme": result["theme"],
        "prefix": result["prefix"],
        "slug": result["slug"],
        "mode": result["mode"],
        "total_colors": result["total_colors"],
        "token_groups": result.get("token_groups", {}),
        "unique_hex_count": result.get("unique_hex_count"),
        "contrast_checks": len(checks),
        "contrast_failures": sum(1 for c in checks if not c["passes"]),
        "min_ratio": worst["ratio"] if worst else None,
        "min_pair": f"{worst['text_role']} on {worst['surface_role']}" if worst else None,
        "warnings": len(result["edge_cases"]),
    }

def render_summary_markdown(rows, skipped):
    lines = ["# Palette audit summary", "", f"Palettes analyzed: {len(rows)}  ", f"Skipped: {len(skipped)}", "",
             "| Report | Theme | Mode | Tokens | Unique hex | Checks | Failures | Lowest ratio | Warnings |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in rows:
        low = "" if r["min_ratio"] is None else f"{r['min_ratio']:.2f}:1 ({r['min_pair']})"
        lines.append(f"| {r['report']} | {r['theme']} | {r['mode']} | {r['total_colors']} | {r['unique_hex_count']} | "
                     f"{r['contrast_checks']} | {r['contrast_failures']} | {low} | {r['warnings']} |")
    if skipped:
        lines.extend(["", "## Skipped", ""])
        lines.extend(f"- `{s['source_file']}`: {s['reason']}" for s in skipped)
    return "\n".join(lines) + "\n"

def print_summary(rows, skipped):
    print("=" * 100)
    print(f"BATCH SUMMARY: {len(rows)} palette(s) analyzed, {len(skipped)} skipped")
    print("=" * 100)
    width = max([len("Report")] + [len(str(r["report"])) for r in rows])
    print(f"{'Report':<{width}} | {'Mode':<9} | {'Tokens':>6} | {'Uniq':>4} | {'Checks':>6} | {'Fail':>4} | {'Lowest':<8} | Warn")
    print("-" * (width + 66))
    for r in rows:
        low = "" if r["min_ratio"] is None else f"{r['min_ratio']:.2f}:1"
        print(f"{str(r['report']):<{width}} | {r['mode']:<9} | {r['total_colors']:>6} | {r['unique_hex_count']:>4} | "
              f"{r['contrast_checks']:>6} | {r['contrast_failures']:>4} | {low:<8} | {r['warnings']}")


def report_prefix(manifest_path):
    if manifest_path.name.lower() == "palette.toml":
        return manifest_path.parent.resolve().name
    prefix = manifest_path.stem
    if prefix.lower().endswith("-palette"):
        prefix = prefix[:-len("-palette")]
    return prefix


def report_path(manifest_path, destination):
    """Keep root palette naming and identify named target palettes independently."""
    if destination is None:
        return None
    return destination.with_name(f"{report_prefix(manifest_path)}-{destination.name}")


def summary_path(destination):
    if destination is None:
        return None
    return destination.with_name(f"{destination.stem}-summary{destination.suffix}")


def main():
    parser = argparse.ArgumentParser(description="Analyze palette.toml and generate semantic roles with accessibility checks.")
    parser.add_argument("manifest", help="Palette TOML path or quoted glob pattern; ** searches nested directories")
    parser.add_argument("--json", action="store_true", help="Output pure JSON report")
    parser.add_argument("--output-json", type=Path, metavar="PATH", help="Save UTF-8 JSON per palette with an input-specific filename prefix")
    parser.add_argument("--output-markdown", type=Path, metavar="PATH", help="Save UTF-8 Markdown per palette with an input-specific filename prefix")
    parser.add_argument("--mode", choices=("auto", "declared", "recommend"), default="auto",
                        help="auto (default): audit declared [roles.tokens] when present, else recommend roles heuristically")
    parser.add_argument("--summary-only", action="store_true", help="Print only the batch summary table to the console")
    args = parser.parse_args()

    literal = Path(args.manifest)
    if literal.is_file():
        manifests = [literal]
    else:
        manifests = sorted({Path(path) for path in glob.glob(args.manifest, recursive=True) if Path(path).is_file()})
    if not manifests:
        parser.error(f"No palette files matched: {args.manifest}")
    batch = len(manifests) > 1

    results, skipped = [], []
    for manifest_path in manifests:
        try:
            result = analyze_palette(parse_palette_toml(manifest_path), args.mode)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            result = {"error": f"Cannot analyze: {exc}"}
        if "error" in result:
            if not batch:
                parser.error(f"{manifest_path}: {result['error']}")
            skipped.append({"source_file": str(manifest_path), "reason": result["error"]})
            print(f"Skipped {manifest_path}: {result['error']}", file=sys.stderr)
            continue
        result["source_file"] = str(manifest_path)
        result["report_prefix"] = report_prefix(manifest_path)
        results.append((manifest_path, result))
    if not results:
        parser.error("No analyzable palettes among the matched files.")

    jobs = [(result, report_path(path, args.output_json), report_path(path, args.output_markdown)) for path, result in results]
    summaries = []
    if batch:
        summaries = [(p, kind) for p, kind in ((summary_path(args.output_json), "json"), (summary_path(args.output_markdown), "md")) if p is not None]
    destinations = [path for _, json_path, markdown_path in jobs for path in (json_path, markdown_path) if path is not None]
    destinations += [p for p, _ in summaries]
    resolved = [path.resolve() for path in destinations]
    if {path.resolve() for path in manifests}.intersection(resolved):
        parser.error("Report destinations must not overwrite the input manifest.")
    if len(set(resolved)) != len(resolved):
        parser.error("Report filenames collide; select more specific inputs or different JSON/Markdown destinations.")

    rows = [summary_row(result) for result, _, _ in jobs]
    reports = []
    for result, json_path, markdown_path in jobs:
        if json_path is not None:
            reports.append((json_path, json.dumps(result, indent=2) + "\n"))
        if markdown_path is not None:
            reports.append((markdown_path, render_markdown(result)))
    for path, kind in summaries:
        if kind == "json":
            reports.append((path, json.dumps({"palettes": rows, "skipped": skipped}, indent=2) + "\n"))
        else:
            reports.append((path, render_summary_markdown(rows, skipped)))
    try:
        for path, report in reports:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(report, encoding="utf-8")
    except OSError as exc:
        sys.exit(f"Error saving report: {exc}")

    plain = [result for result, _, _ in jobs]
    if args.json:
        print(json.dumps(plain[0] if len(plain) == 1 else plain, indent=2))
        return

    if not args.summary_only:
        for result in plain:
            print_console_report(result)
    if batch or args.summary_only:
        print_summary(rows, skipped)


def print_console_report(result):
    declared = result.get("mode") == "declared"
    print("=" * 70)
    print(f"THEME AUDIT: {result['theme']} ({result['variant'].upper()})")
    print(f"Prefix: {result['prefix']} | Slug: {result['slug']} | Palette Tokens: {result['total_colors']}")
    print(f"Source: {result.get('source_file', '')}")
    print(f"Mode: {'declared target roles' if declared else 'heuristic recommendations'} | Tokens: {token_summary(result)}")
    print("=" * 70)

    if result["edge_cases"]:
        print("\n[!] DETECTED EDGE CASES / WARNINGS:")
        for ec in result["edge_cases"]:
            print(f"  - {ec}")

    roles = result["declared_roles"] if declared else result["recommended_roles"]
    role_w = max([len("Role")] + [len(r) for r in roles])
    tok_w = max([len("Token")] + [len(c["id"]) for c in roles.values()])
    print("\n[+] DECLARED ROLES:" if declared else "\n[+] RECOMMENDED SEMANTIC ROLES:")
    print(f"{'Role':<{role_w}} | {'Token':<{tok_w}} | {'Group':<9} | {'Hex':<7} | {'L':<5} | {'C':<6} | {'H':<6}")
    print("-" * (role_w + tok_w + 51))
    for role, c in roles.items():
        print(f"{role:<{role_w}} | {c['id']:<{tok_w}} | {c['group']:<9} | {c['hex']:<7} | {c['l']:<5.3f} | {c['c']:<6.4f} | {c['h']:<6.1f}")

    checks = result["contrast_checks"]
    print("\n[+] WCAG ACCESSIBILITY & CONTRAST RATIOS:")
    if declared:
        failing = [c for c in checks if not c["passes"]]
        lowest = sorted((c for c in checks if c["passes"]), key=lambda c: c["ratio"])[:5]
        print(f"{len(checks)} checks ({result['contrast_source']}), {len(failing)} failing. "
              "Showing failures and the 5 lowest passing ratios; saved reports list every pair.")
        checks = failing + lowest
    t_w = max([len("Text Role")] + [len(c["text_role"]) for c in checks])
    s_w = max([len("Surface Role")] + [len(c["surface_role"]) for c in checks])
    print(f"{'Text Role':<{t_w}} on {'Surface Role':<{s_w}} | {'Ratio':<8} | {'Req':<5} | {'WCAG AA'}")
    print("-" * (t_w + s_w + 48))
    for cr in checks:
        print(f"{cr['text_role']:<{t_w}} on {cr['surface_role']:<{s_w}} | {cr['ratio']:<5.2f}:1  | {cr['required']:<5g} | {status_label(cr)}")

if __name__ == "__main__":
    main()
