#!/usr/bin/env python3
"""
Add hover tooltips to HTML table cells by merging action descriptions.

For each table cell containing action links (href="*_action_*.html"), this script
reads the referenced action pages and builds a multi-line tooltip that is
attached to the cell as a title attribute.

Usage:
  python3 prettyfy_tables.py <input_dir> [--output-dir <dir>]

Notes:
- Processes all .html files in the given directory that contain a <table> tag.
- Writes in-place unless --output-dir is provided.
"""

import argparse
import html
import os
import re
import sys
from html.parser import HTMLParser
from pathlib import Path


ACTION_HREF_RE = re.compile(r"action_([^/.]+)\.html", re.IGNORECASE)
TABLE_RE = re.compile(r"<\s*table\b", re.IGNORECASE)


def normalize_whitespace(text: str) -> str:
    return " ".join(text.replace("\xa0", " ").split())


def strip_tags(raw_html: str) -> str:
    return re.sub(r"<[^>]+>", " ", raw_html)


def read_action_description(action_path: Path) -> str:
    try:
        raw = action_path.read_text(encoding="utf-8", errors="ignore")
    except FileNotFoundError:
        return ""

    text = normalize_whitespace(strip_tags(raw))
    if not text:
        return ""

    # Remove leading "Action:" if present
    if text.lower().startswith("action:"):
        text = text[len("action:") :].strip()

    return text


def extract_action_id(href: str) -> str | None:
    match = ACTION_HREF_RE.search(href or "")
    return match.group(1) if match else None


def serialize_attrs(attrs: list[tuple[str, str]]) -> str:
    if not attrs:
        return ""
    parts = []
    for key, value in attrs:
        if value is None:
            parts.append(key)
        else:
            parts.append(f"{key}=\"{html.escape(value, quote=True)}\"")
    return " " + " ".join(parts)


class TableTooltipParser(HTMLParser):
    def __init__(self, base_dir: Path, output_dir: Path | None = None):
        super().__init__(convert_charrefs=False)
        self.base_dir = base_dir
        self.output_dir = output_dir
        self.output: list[str] = []
        self._in_cell = False
        self._cell_tag: str | None = None
        self._cell_attrs: list[tuple[str, str]] = []
        self._cell_parts: list[str] = []
        self._cell_action_hrefs: list[str] = []
        self._action_cache: dict[str, str] = {}

    def handle_starttag(self, tag, attrs):
        if tag.lower() in ("td", "th"):
            self._in_cell = True
            self._cell_tag = tag
            self._cell_attrs = attrs[:]
            self._cell_parts = []
            self._cell_action_hrefs = []
            return

        serialized = f"<{tag}{serialize_attrs(attrs)}>"
        if self._in_cell:
            self._cell_parts.append(serialized)
        else:
            self.output.append(serialized)

        if tag.lower() == "a" and self._in_cell:
            href = dict(attrs).get("href")
            if href:
                self._cell_action_hrefs.append(href)

    def handle_startendtag(self, tag, attrs):
        serialized = f"<{tag}{serialize_attrs(attrs)}/>"
        if self._in_cell:
            self._cell_parts.append(serialized)
        else:
            self.output.append(serialized)

    def handle_endtag(self, tag):
        if tag.lower() in ("td", "th") and self._in_cell:
            tooltip = self._build_tooltip()
            attrs = self._cell_attrs
            if tooltip:
                # remove existing title, then add new
                attrs = [(k, v) for (k, v) in attrs if k.lower() != "title"]
                attrs.append(("title", tooltip))

            start_tag = f"<{self._cell_tag}{serialize_attrs(attrs)}>"
            end_tag = f"</{tag}>"
            self.output.append(start_tag + "".join(self._cell_parts) + end_tag)

            self._in_cell = False
            self._cell_tag = None
            self._cell_attrs = []
            self._cell_parts = []
            self._cell_action_hrefs = []
            return

        serialized = f"</{tag}>"
        if self._in_cell:
            self._cell_parts.append(serialized)
        else:
            self.output.append(serialized)

    def handle_data(self, data):
        if self._in_cell:
            self._cell_parts.append(data)
        else:
            self.output.append(data)

    def handle_comment(self, data):
        text = f"<!--{data}-->"
        if self._in_cell:
            self._cell_parts.append(text)
        else:
            self.output.append(text)

    def _build_tooltip(self) -> str:
        if not self._cell_action_hrefs:
            return ""

        lines: list[str] = []
        seen: set[str] = set()
        for href in self._cell_action_hrefs:
            action_id = extract_action_id(href)
            if not action_id:
                continue

            action_file = self.base_dir / os.path.basename(href)
            if action_file.name in self._action_cache:
                desc = self._action_cache[action_file.name]
            else:
                desc = read_action_description(action_file)
                self._action_cache[action_file.name] = desc

            if not desc:
                continue

            line = desc
            if line not in seen:
                lines.append(line)
                seen.add(line)

        return "\n".join(lines)


def process_file(path: Path, output_dir: Path | None = None) -> bool:
    raw = path.read_text(encoding="utf-8", errors="ignore")
    if not TABLE_RE.search(raw):
        return False

    parser = TableTooltipParser(base_dir=path.parent, output_dir=output_dir)
    parser.feed(raw)
    output_html = "".join(parser.output)

    if output_dir:
        output_dir.mkdir(parents=True, exist_ok=True)
        out_path = output_dir / path.name
    else:
        out_path = path

    out_path.write_text(output_html, encoding="utf-8")
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description="Add hover tooltips to HTML tables")
    parser.add_argument("input_dir", help="Directory containing HTML tables")
    parser.add_argument("--output-dir", help="Optional output directory")
    args = parser.parse_args()

    input_dir = Path(args.input_dir)
    if not input_dir.is_dir():
        print(f"Error: input directory not found: {input_dir}")
        sys.exit(1)

    output_dir = Path(args.output_dir) if args.output_dir else None

    files = sorted(p for p in input_dir.iterdir() if p.suffix.lower() == ".html")
    if not files:
        print("No HTML files found.")
        return

    updated = 0
    for path in files:
        if process_file(path, output_dir=output_dir):
            updated += 1

    print(f"Updated {updated} file(s).")


if __name__ == "__main__":
    main()
