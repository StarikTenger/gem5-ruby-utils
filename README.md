# CSV State Machine Graphs

Convert CSV state-machine tables into Graphviz DOT files and rendered images (PNG/SVG).
Also convert gem5 HTML state-machine tables to CSV format, and prettify HTML tables with action tooltips.

## Overview
This repo includes several scripts:
- `csv_to_dot.py`: Convert a single CSV state machine into a DOT graph.
- `csv-graphs`: Batch-convert all CSV files in a directory into DOT + PNG/SVG graphs.
- `html_table_to_csv.py`: Convert gem5-style HTML tables (e.g., `L1Cache_table.html`) to CSV format.
- `html_to_dot_svg.sh`: Convert a single HTML table to DOT and SVG in one step.
- `prettyfy_tables.py`: Add hover tooltips to HTML tables by merging action descriptions.

## Requirements
- Python 3
- Graphviz (`dot` command) for image rendering

If you are using VS Code, [Graphviz Interactive Preview](https://marketplace.visualstudio.com/items?itemName=tintinweb.graphviz-interactive-preview) can be helpful: it allows to search for edges and nodes with given pattern.


## Usage

### Convert a single CSV to DOT
```
python3 csv_to_dot.py [FLAGS] <input.csv> [output.dot]
```

**Flags:**
- `--html`: Use HTML labels with formatting (superscript for `A_B` and `A^B` states). It also shows tansition signals in bold, making them to stand out from the actions
- `--color`: Assign colors to nodes and their incoming edges
- `--merge-edges`: Enable edge concentrating for cleaner layouts (`concentrate=true`)
- `--events-only`: Show only event names without action details on transitions. Useful when action descriptions are to massive

**Examples:**
```
python3 csv_to_dot.py dir-MSI-cache.csv output/dir-MSI-cache.dot
python3 csv_to_dot.py --html dir-MOSI-cache.csv output/dir-MOSI-cache-html.dot
python3 csv_to_dot.py --html --color --merge-edges dir-MESI-cache.csv output/dir-MESI-cache.dot
python3 csv_to_dot.py --events-only dir-MSI-cache.csv output/dir-MSI-simple.dot
```

If `output.dot` is omitted, the DOT text is printed to stdout.

### Batch convert all CSVs in a directory
```
./csv-graphs [FLAGS] [input_dir] [output_dir]
```

**Flags:**
- `--html`: Use HTML labels
- `--color`: Use colors
- `--merge-edges`: Enable edge concentrating
- `--svg`: Output SVG instead of PNG (default: PNG)

**Examples:**
```
./csv-graphs
./csv-graphs --html
./csv-graphs --color --svg . output/
./csv-graphs --html --color --merge-edges --svg . output/
```

If the script is not executable, run:
```
chmod +x csv-graphs
```

### Convert HTML table to CSV
To generate a graph from CSV table you need first to convert it to .csv
```
python3 html_table_to_csv.py <input.html> [output.csv]
```

**Examples:**
```
python3 html_table_to_csv.py html-example/MSI/L1Cache_table.html output/L1Cache.csv
python3 html_table_to_csv.py html-example/MESI_Two_Level/L1Cache_table.html
```

If `output.csv` is omitted, the CSV is written next to the HTML file with a `.csv` extension.

### Convert HTML table to DOT and SVG
If you want to directly transform html table to SVG:

```
./html_to_dot_svg.sh <input.html>
```

Generates `name.dot` (with `--html --color` formatting) and `name.svg` in the [output/](output/) directory.

**Example:**
```
./html_to_dot_svg.sh html-example/MSI/L1Cache_table.html
```

### Prettify HTML tables with action tooltips
Since the graphs of real state machines can be too complex to comprehend them visually, *.html* tables provided by RUBY may be useful. See [here](https://www.gem5.org/documentation/learning_gem5/part3/MSIbuilding/) how to generate them from SLICC.

The problem with those .html files is that it is hard to read action lists associated to transition: the shortened action names appear which are inconvinient to read if you do not remember them. Therefore is the script that adds action lists as tooltips that are displayed on hover.

```
python3 prettyfy_tables.py <input_dir> [--output-dir <dir>]
```

Scans all `.html` files in the directory for tables and adds hover tooltips that merge linked action descriptions.

**Examples:**
```
python3 prettyfy_tables.py html-example/MSI/
python3 prettyfy_tables.py html-example/MESI_Two_Level/ --output-dir output/
```

## Output
Generated files are placed in the output directory:
- `*.dot` or `*-html.dot`: DOT graph description
- `*.png` or `*.svg`: Rendered graph images

## State Notation
- **Stable states**: States without `^` or `_` characters (larger, bold font)
- **Transient states**: States with `A^B` or `A_B` notation (smaller font, superscript formatting in HTML mode)
  - `A^B` renders with caret superscript
  - `A_B` renders with underscore as superscript

## CSV Format
- First column: State names
- Header row: Event names
- Cells: Actions in the form `action/next-state` (or `-/next-state`), or `Hit`, `Stall`, or empty for no transition

## Planned features
- [ ] Search gem5 directory automatically to prettify tables and generate dot graphs.
- [ ] Integrate this to slicc compiler