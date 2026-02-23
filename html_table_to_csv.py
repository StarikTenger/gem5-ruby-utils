#!/usr/bin/env python3
"""
Convert gem5-style HTML state-machine tables (e.g., L1Cache_table.html) to CSV.

Usage:
  python3 html_table_to_csv.py <input.html> [output.csv]

Notes:
- Uses the first <table> in the HTML file.
- Extracts state names from "*_table_*.html" links when available.
- Extracts action names from "*_action_*.html" links by default.
"""

import argparse
import csv
import re
import sys
from html.parser import HTMLParser
from pathlib import Path


ACTION_HREF_RE = re.compile(r"action_([^/.]+)\.html")
STATE_HREF_RE = re.compile(r"(?:table_|State_)([^/.]+)\.html")
EVENT_HREF_RE = re.compile(r"Event_([^/.]+)\.html")


def normalize_whitespace(text: str) -> str:
    if not text:
        return ""
    text = text.replace("\xa0", " ")
    return " ".join(text.split())


def extract_base(href: str) -> str:
    if not href:
        return ""
    return href.rsplit("/", 1)[-1]


def extract_action_from_href(href: str) -> str | None:
    base = extract_base(href)
    match = ACTION_HREF_RE.search(base)
    return match.group(1) if match else None


def extract_state_from_href(href: str) -> str | None:
    base = extract_base(href)
    match = STATE_HREF_RE.search(base)
    return match.group(1) if match else None


def extract_event_from_href(href: str) -> str | None:
    base = extract_base(href)
    match = EVENT_HREF_RE.search(base)
    return match.group(1) if match else None


class Cell:
    def __init__(self) -> None:
        self.text_parts: list[str] = []
        self.hrefs: list[str] = []

    @property
    def text(self) -> str:
        return normalize_whitespace(" ".join(self.text_parts))


class TableParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.rows: list[list[Cell]] = []
        self._current_row: list[Cell] | None = None
        self._current_cell: Cell | None = None
        self._in_table = False
        self._table_depth = 0

    def handle_starttag(self, tag, attrs):
        attrs_dict = dict(attrs)
        if tag.lower() == "table":
            if not self._in_table:
                self._in_table = True
                self._table_depth = 1
            else:
                self._table_depth += 1
            return

        if not self._in_table:
            return

        if tag.lower() == "tr":
            self._current_row = []
            return

        if tag.lower() in ("th", "td"):
            if self._current_row is None:
                self._current_row = []
            self._current_cell = Cell()
            return

        if tag.lower() == "a" and self._current_cell is not None:
            href = attrs_dict.get("href")
            if href:
                self._current_cell.hrefs.append(href)

    def handle_endtag(self, tag):
        if tag.lower() == "table" and self._in_table:
            self._table_depth -= 1
            if self._table_depth <= 0:
                self._in_table = False
            return

        if not self._in_table:
            return

        if tag.lower() in ("th", "td"):
            if self._current_row is not None and self._current_cell is not None:
                self._current_row.append(self._current_cell)
            self._current_cell = None
            return

        if tag.lower() == "tr":
            if self._current_row is not None and self._current_row:
                self.rows.append(self._current_row)
            self._current_row = None
            return

    def handle_data(self, data):
        if self._in_table and self._current_cell is not None:
            self._current_cell.text_parts.append(data)


def cell_state_name(cell: Cell) -> str:
    for href in cell.hrefs:
        name = extract_state_from_href(href)
        if name:
            return name
    return cell.text


def cell_event_name(cell: Cell) -> str:
    text = cell.text
    if text:
        return text
    for href in cell.hrefs:
        name = extract_event_from_href(href)
        if name:
            return name.replace("_", " ")
    return ""


def cell_action_and_next_state(cell: Cell) -> tuple[str, str | None]:
    actions: list[str] = []
    next_state = None

    for href in cell.hrefs:
        action = extract_action_from_href(href)
        if action:
            actions.append(action)
            continue
        state = extract_state_from_href(href)
        if state:
            next_state = state

    if actions:
        action_text = " ".join(actions)
    else:
        action_text = ""

    cell_text = cell.text
    if not action_text and cell_text:
        if "/" in cell_text:
            left, right = cell_text.split("/", 1)
            left = normalize_whitespace(left)
            right = normalize_whitespace(right)
            if left:
                action_text = left
            if not next_state and right:
                next_state = right
        else:
            action_text = cell_text

    return action_text, next_state


def html_table_to_csv(input_path: Path, output_path: Path | None = None) -> None:
    html_text = input_path.read_text(encoding="utf-8", errors="ignore")
    parser = TableParser()
    parser.feed(html_text)

    if not parser.rows:
        print(f"Error: no table rows found in {input_path}")
        sys.exit(1)

    header = parser.rows[0]
    if len(header) < 2:
        print("Error: table header row is too short")
        sys.exit(1)

    events = [cell_event_name(c) for c in header[1:]]

    rows_out: list[list[str]] = []
    rows_out.append(["State", *events])

    for row in parser.rows[1:]:
        if not row:
            continue

        # drop trailing repeated state header if present
        if len(row) >= 2:
            first_state = cell_state_name(row[0])
            last_state = cell_state_name(row[-1])
            if first_state and last_state and first_state == last_state:
                row = row[:-1]

        state = cell_state_name(row[0])
        if not state:
            continue

        data_cells = row[1:]
        if len(data_cells) < len(events):
            data_cells = data_cells + [Cell() for _ in range(len(events) - len(data_cells))]
        elif len(data_cells) > len(events):
            data_cells = data_cells[:len(events)]

        row_values = [state]
        for cell in data_cells:
            action_text, next_state = cell_action_and_next_state(cell)
            if next_state:
                action_text = action_text if action_text else "-"
                value = f"{action_text}/{next_state}"
            else:
                value = action_text
            row_values.append(value)

        rows_out.append(row_values)

    if output_path is None:
        output_path = input_path.with_suffix(".csv")

    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerows(rows_out)

    print(f"Wrote CSV: {output_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Convert gem5 HTML tables to CSV")
    parser.add_argument("input_html", help="Path to L1Cache_table.html")
    parser.add_argument("output_csv", nargs="?", help="Optional output CSV path")
    args = parser.parse_args()

    input_path = Path(args.input_html)
    if not input_path.exists():
        print(f"Error: input file not found: {input_path}")
        sys.exit(1)

    output_path = Path(args.output_csv) if args.output_csv else None
    html_table_to_csv(input_path, output_path)


if __name__ == "__main__":
    main()
