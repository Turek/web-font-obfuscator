# web-font-obfuscator

A standalone Python CLI tool that scrambles a font's character map (cmap) for web-based text obfuscation. By remapping glyphs to random ASCII codepoints, the DOM contains garbage characters while the browser renders the intended text—effectively defeating automated scrapers and email harvesters.

![Web Font Obfuscation Concept Diagram](images/sample.png)

This diagram effectively demonstrates that bots get garbage data while human accessibility is maintained.

## Features

* **Cmap Scrambling**: Maps sensitive strings to randomized character codes at the font level.
* **OTS Compliance**: Automatically repairs hmtx, gvar, and table checksums to prevent browser OpenType Sanitizer (OTS) from rejecting the modified binary.
* **Variable Font Handling**: Strips complex variation and layout tables to ensure the font remains stable across all browsers.
* **SVG Fallback**: Extracts glyph outlines as SVG path data for environments where custom fonts are blocked or fail to load.

## Prerequisites

Python 3.8+ is required. It is recommended to use a virtual environment:

```bash
python3 -m venv font-env
source font-env/bin/activate
pip install fonttools brotli
```

*Note: The brotli library is necessary for WOFF2 compression and decompression.*

## Usage

### Basic Usage
Pass a font file and the strings you wish to obfuscate. The tool will output the scrambled strings to be used in your HTML and save the modified font.

```bash
python3 web-font-obfuscator.py --font ./Inter-Regular.woff2 "user@example.com" "Secret Message"
```

### Advanced Options
```bash
# Custom output path and SVG fallback generation
python3 web-font-obfuscator.py --font ./Inter-Regular.woff2 \
  --output ./assets/secure-font.woff2 \
  --svg --svg-output ./assets/fallback.json \
  "user@example.com"

# JSON output for automation pipelines
python3 web-font-obfuscator.py --font ./Inter-Regular.woff2 --json "user@example.com"
```

### Arguments

| Argument | Required | Description |
| :--- | :--- | :--- |
| `--font` | Yes | Path to input font file (.woff2, .otf, or .ttf). |
| `--output` | No | Path to save the scrambled font (default: `{name}-Secure.woff2`). |
| `--svg` | No | Flag to enable SVG path extraction. |
| `--svg-output` | No | Path for SVG JSON data (default: `secure-text-fallback.json`). |
| `--json` | No | Output all results as a JSON object to stdout. |
| `positional` | Yes | One or more strings to be scrambled. |

## How It Works (Bypassing OTS)

Directly modifying a font's character map usually causes the browser's **OpenType Sanitizer (OTS)** to reject the file due to internal checksum mismatches or broken table dependencies. This tool ensures a valid binary by:

1. **Mapping**: Each unique character in your input is assigned a random ASCII substitute from a safe pool (ASCII 33–126, excluding special HTML characters).
2. **Table Stripping**: It removes tables that cause validation errors after remapping, specifically:
    * **Layout**: GSUB, GPOS, GDEF, BASE, JSTF
    * **Variable Data**: STAT, HVAR, MVAR, VVAR, fvar, cvar, gvar
    * **Signatures**: DSIG, hdmx, LTSH, VDMX
3. **Metric Preservation**: It maintains hmtx (horizontal metrics) to ensure characters don't overlap, as these are keyed by glyph name rather than codepoint.
4. **Checksum Recalculation**: It forces a full recalculation of all table checksums and lengths using fontTools, creating a "clean" WOFF2 file.

## Web Implementation

1. **Upload**: Host the generated .woff2 file on your server.
2. **CSS**: Add the @font-face definition provided by the script:
```css
@font-face {
  font-family: 'SecureFont';
  src: url('Inter-Secure.woff2') format('woff2');
}
.secure-text {
  font-family: 'SecureFont', sans-serif;
  user-select: none; /* Prevents accidental copying of garbage text */
}
```
3. **HTML**: Insert the scrambled string into your page:
```html
<p>Contact: <span class="secure-text">Md=7:o MBDSoXx:Ot</span></p>
```

## Limitations

* **Accessibility**: Screen readers will read the scrambled characters. This tool should not be used for content critical to accessibility.
* **No Kerning**: Since GPOS tables are stripped to ensure OTS compatibility, advanced kerning is unavailable; spacing relies strictly on character widths.
* **Searchability**: Obfuscated text is invisible to search engine crawlers.
* **Copy-Paste**: Users copying the text will only receive the "garbage" characters.

## License

MIT - (c) 2026 Tomasz Turczynski.
