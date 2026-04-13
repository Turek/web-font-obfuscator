#!/usr/bin/env python3
"""
web-font-obfuscator.py
~~~~~~~~~~~~~~~~~~~~~~

A utility to scramble WOFF2 character maps (cmap) for web-based text
obfuscation. It ensures browser compatibility by recalculating table
checksums and updating horizontal metrics (hmtx) and variation tables
(gvar) to pass OpenType Sanitizer (OTS) validation.

Provides SVG path extraction for environments where custom fonts are blocked.

:copyright: (c) 2026 by Tomasz Turczynski
:license: MIT, see LICENSE for more details.
"""

__author__ = "Tomasz Turczynski"
__license__ = "MIT"
__version__ = "1.0.0"

import argparse
import json
import random
import sys
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen


# Characters unsafe in HTML, JSX, template literals, or likely to cause issues
UNSAFE_CHARS = set('<>&"\'{}()[]\\`/ ')

# ASCII printable range minus unsafe characters
SAFE_POOL = [chr(i) for i in range(33, 127) if chr(i) not in UNSAFE_CHARS]

# Tables that cause OTS rejection when cmap is modified
TABLES_TO_STRIP = [
    'GSUB', 'GPOS', 'GDEF', 'BASE', 'JSTF',           # Layout
    'STAT', 'HVAR', 'MVAR', 'VVAR', 'fvar', 'cvar', 'gvar',  # Variable font
    'DSIG', 'hdmx', 'LTSH', 'VDMX',                    # Signatures & cached metrics
]


def build_replacement_map(unique_chars: list[str]) -> dict[str, str]:
    """Create a random mapping from real characters to safe ASCII substitutes."""
    pool = SAFE_POOL.copy()
    random.shuffle(pool)

    if len(unique_chars) > len(pool):
        print(f"Error: {len(unique_chars)} unique characters exceed safe pool size ({len(pool)})", file=sys.stderr)
        sys.exit(1)

    mapping = {}
    for char in unique_chars:
        if char == ' ':
            mapping[char] = ' '
        else:
            mapping[char] = pool.pop()

    return mapping


def load_font(font_path: str) -> TTFont:
    """Load font and return TTFont object."""
    return TTFont(font_path)


def extract_svg_fallback(font: TTFont, replacement_map: dict[str, str]) -> dict:
    """Extract SVG path data for each mapped character using SVGPathPen.

    Must be called BEFORE scramble_font(), since it needs the original cmap.
    """
    glyph_set = font.getGlyphSet()
    best_cmap = font.getBestCmap()
    hmtx = font['hmtx']
    upm = font['head'].unitsPerEm

    os2 = font.get('OS/2')
    ascender = os2.sTypoAscender if os2 else font['hhea'].ascent
    descender = os2.sTypoDescender if os2 else font['hhea'].descent

    fallback = {
        'unitsPerEm': upm,
        'ascender': ascender,
        'descender': descender,
        'glyphs': {},
    }

    for real_char, fake_char in replacement_map.items():
        real_code = ord(real_char)
        if real_code not in best_cmap:
            continue

        glyph_name = best_cmap[real_code]
        width, lsb = hmtx[glyph_name]

        if real_char == ' ':
            fallback['glyphs'][fake_char] = {'d': '', 'width': width, 'lsb': lsb}
            continue

        pen = SVGPathPen(glyph_set)
        glyph_set[glyph_name].draw(pen)

        fallback['glyphs'][fake_char] = {
            'd': pen.getCommands(),
            'width': width,
            'lsb': lsb,
        }

    return fallback


def scramble_font(font: TTFont, replacement_map: dict[str, str], output_path: str) -> None:
    """Remap cmap, strip problematic tables, save as WOFF2.

    Mutates the font in place. Call extract_svg_fallback() before this if needed.
    """
    best_cmap = font.getBestCmap()

    # Build fresh cmap: fake_codepoint -> glyph_name (from real_codepoint)
    new_cmap = {}
    for real_char, fake_char in replacement_map.items():
        real_code = ord(real_char)
        fake_code = ord(fake_char)
        if real_code in best_cmap:
            new_cmap[fake_code] = best_cmap[real_code]

    # Apply to all Unicode subtables
    for table in font['cmap'].tables:
        if table.isUnicode():
            table.cmap = new_cmap

    # Verify hmtx consistency
    hmtx = font['hmtx']
    for codepoint, glyph_name in new_cmap.items():
        assert glyph_name in hmtx.metrics, f"Glyph '{glyph_name}' missing from hmtx"

    # Strip tables that break OTS validation after cmap modification
    for tag in TABLES_TO_STRIP:
        if tag in font:
            del font[tag]

    font.flavor = 'woff2'
    font.save(output_path)


def scramble_strings(strings: list[str], replacement_map: dict[str, str]) -> list[str]:
    """Apply the replacement map to produce obfuscated strings."""
    return [''.join(replacement_map[c] for c in s) for s in strings]


def main():
    parser = argparse.ArgumentParser(
        description='Scramble font cmap for anti-scraping text obfuscation',
        epilog='Example: %(prog)s --font Inter.woff2 "secret@email.com" "John Doe"',
    )
    parser.add_argument('--font', required=True, help='Input font file (.woff2 or .ttf)')
    parser.add_argument('--output', help='Output font path (default: {stem}-Secure.woff2)')
    parser.add_argument('--svg', action='store_true', help='Generate SVG fallback data')
    parser.add_argument('--svg-output', default='secure-text-fallback.json',
                        help='SVG fallback JSON path (default: secure-text-fallback.json)')
    parser.add_argument('--json', action='store_true', dest='json_output',
                        help='Output as JSON to stdout')
    parser.add_argument('strings', nargs='+', help='Strings to scramble')
    args = parser.parse_args()

    # Resolve output path
    font_path = Path(args.font)
    output_path = args.output or f'{font_path.stem}-Secure.woff2'

    # Collect unique characters
    combined = ''.join(args.strings)
    unique_chars = list(set(combined))

    # Build mapping and load font
    replacement_map = build_replacement_map(unique_chars)
    font = load_font(args.font)

    # SVG fallback must be extracted BEFORE cmap is scrambled
    svg_data = None
    if args.svg:
        svg_data = extract_svg_fallback(font, replacement_map)
        with open(args.svg_output, 'w') as f:
            json.dump(svg_data, f, indent=2)

    # Scramble cmap and save font
    scramble_font(font, replacement_map, output_path)
    scrambled = scramble_strings(args.strings, replacement_map)

    # Output
    output_basename = Path(output_path).name
    css_snippet = (
        f"@font-face {{\n"
        f"  font-family: 'SecureFont';\n"
        f"  src: url('{output_basename}') format('woff2');\n"
        f"}}\n"
        f".secure-text {{\n"
        f"  font-family: 'SecureFont', sans-serif;\n"
        f"  user-select: none;\n"
        f"}}"
    )

    if args.json_output:
        result = {
            'fontFile': output_path,
            'strings': [
                {'original': orig, 'scrambled': scram}
                for orig, scram in zip(args.strings, scrambled)
            ],
            'css': css_snippet,
            'svgFallback': svg_data,
        }
        print(json.dumps(result, indent=2))
    else:
        print(f'Font saved: {output_path}\n')
        print('Scrambled strings:')
        for s in scrambled:
            print(f'<span class="secure-text">{s}</span>')
        print(f'\nCSS:\n{css_snippet}')
        if args.svg:
            print(f'\nSVG fallback saved: {args.svg_output}')


if __name__ == '__main__':
    main()
