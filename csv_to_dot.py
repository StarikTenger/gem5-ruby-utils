#!/usr/bin/env python3
"""
Convert CSV state machine description to DOT graph format.

CSV Format:
- First column: State names
- Header row: Event names
- Cells: Actions (format: "action/next-state", "Hit", "Stall", or empty)
"""

import csv
import sys
import re
import textwrap

# Maximum line length for label text before wrapping
MAX_LABEL_LINE_LENGTH = 30

# Color palette for nodes (hex colors)
COLOR_PALETTE = [
    "#FF6B6B",  # Red
    "#4ECDC4",  # Teal
    "#45B7D1",  # Blue
    "#FFA07A",  # Light Salmon
    "#98D8C8",  # Mint
    "#F7DC6F",  # Yellow
    "#BB8FCE",  # Purple
    "#85C1E2",  # Light Blue
    "#F8B88B",  # Peach
    "#A9DFBF",  # Light Green
    "#F5B7B1",  # Pink
    "#D7BDE2",  # Lavender
]

# Node styling configuration
# Stable nodes (states without ^ character)
STABLE_NODE_SHAPE = "ellipse"
STABLE_NODE_STYLE = "filled"
STABLE_NODE_FONTSIZE = "14" 
STABLE_NODE_FONTNAME = "bold" 
STABLE_NODE_WIDTH = 1  # None = auto, or specify like "1.0"
STABLE_NODE_HEIGHT = 1  # None = auto, or specify like "0.8"

# Transient nodes (states with ^ character, e.g., IS^D)
TRANSIENT_NODE_SHAPE = "ellipse"
TRANSIENT_NODE_STYLE = "filled"
TRANSIENT_NODE_FONTSIZE = "12" 
TRANSIENT_NODE_FONTNAME = None  
TRANSIENT_NODE_WIDTH = None
TRANSIENT_NODE_HEIGHT = None

# Edge color saturation coefficient (1.0 = original, >1.0 = more saturated, <1.0 = less saturated)
EDGE_COLOR_SATURATION = 1.0
# Edge color lightness coefficient (1.0 = original, <1.0 = darker, >1.0 = lighter)
EDGE_COLOR_LIGHTNESS = 0.5


def adjust_color(hex_color, saturation_factor=1.0, lightness_factor=1.0):
    """Adjust the saturation and lightness of a hex color.
    
    Args:
        hex_color: Color in hex format (e.g., "#FF6B6B")
        saturation_factor: Multiplier for saturation (1.0 = no change, >1.0 = more saturated)
        lightness_factor: Multiplier for lightness (1.0 = no change, <1.0 = darker, >1.0 = lighter)
    
    Returns:
        Adjusted color in hex format
    """
    if saturation_factor == 1.0 and lightness_factor == 1.0:
        return hex_color
    
    # Remove # if present
    hex_color = hex_color.lstrip('#')
    
    # Convert hex to RGB
    r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
    
    # Convert RGB to HSL
    r, g, b = r / 255.0, g / 255.0, b / 255.0
    max_c = max(r, g, b)
    min_c = min(r, g, b)
    l = (max_c + min_c) / 2.0
    
    if max_c == min_c:
        h = s = 0.0
    else:
        d = max_c - min_c
        s = d / (2.0 - max_c - min_c) if l > 0.5 else d / (max_c + min_c)
        
        if max_c == r:
            h = (g - b) / d + (6 if g < b else 0)
        elif max_c == g:
            h = (b - r) / d + 2
        else:
            h = (r - g) / d + 4
        h /= 6.0
    
    # Adjust saturation and lightness
    s = min(1.0, s * saturation_factor)
    l = max(0.0, min(1.0, l * lightness_factor))
    
    # Convert HSL back to RGB
    def hue_to_rgb(p, q, t):
        if t < 0: t += 1
        if t > 1: t -= 1
        if t < 1/6: return p + (q - p) * 6 * t
        if t < 1/2: return q
        if t < 2/3: return p + (q - p) * (2/3 - t) * 6
        return p
    
    if s == 0:
        r = g = b = l
    else:
        q = l * (1 + s) if l < 0.5 else l + s - l * s
        p = 2 * l - q
        r = hue_to_rgb(p, q, h + 1/3)
        g = hue_to_rgb(p, q, h)
        b = hue_to_rgb(p, q, h - 1/3)
    
    # Convert back to hex
    r, g, b = int(r * 255), int(g * 255), int(b * 255)
    return f"#{r:02x}{g:02x}{b:02x}"


def parse_transition(cell_value):
    """
    Parse a cell value into action and next state.
    Returns: (action, next_state) or None if empty/stall/hit
    """
    if not cell_value or cell_value.strip() in ['', 'Stall', 'Hit']:
        return None
    
    # Format: "action/next-state" or "-/next-state"
    if '/' in cell_value:
        parts = cell_value.split('/', 1)
        action = parts[0].strip()
        next_state = parts[1].strip()
        return (action, next_state)
    
    return None


def normalize_state_name(state):
    """Convert state name to valid DOT identifier (sanitize to alnum/underscore)"""
    sanitized = state.replace('^', '_').replace(' ', '_').replace('/', '_')
    # Fallback: replace any other non-alnum/underscore chars with _
    sanitized = re.sub(r'[^A-Za-z0-9_]', '_', sanitized)
    return sanitized


def wrap_text(text, max_length=MAX_LABEL_LINE_LENGTH):
    """Wrap text to fit within max_length, respecting word boundaries"""
    if len(text) <= max_length:
        return text
    
    # Use textwrap to break long lines intelligently
    wrapped_lines = textwrap.wrap(text, width=max_length, break_long_words=False, break_on_hyphens=False)
    return '\\n'.join(wrapped_lines)


def escape_html(text):
    """Escape HTML special characters"""
    return (text.replace('&', '&amp;')
                .replace('<', '&lt;')
                .replace('>', '&gt;')
                .replace('"', '&quot;'))


def format_state_html(state):
    """Convert state name to HTML with superscript formatting for ^ or _ notation."""
    # Prefer ^ notation if present
    if '^' in state:
        return re.sub(r'\^([^\^]+)', r'<sup>\1</sup>', state)

    # Otherwise, treat A_B as A<sup>B</sup>
    match = re.match(r'^(.*?)_(.+)$', state)
    if match:
        base, sup = match.groups()
        return f"{base}<sup>{sup}</sup>"

    return state


def format_label_html(event, action, max_length=MAX_LABEL_LINE_LENGTH):
    """Format label as HTML with bold event and wrapped lines"""
    # Escape event name and bold it
    escaped_event = escape_html(event)
    bold_event = f'<b>{escaped_event}</b>'
    
    if action == '-':
        return f'{bold_event}:<br/>-'
    
    # Escape action text and wrap it
    escaped_action = escape_html(action)
    wrapped_action = wrap_text(escaped_action, max_length).replace('\\n', '<br/>')
    return f'{bold_event}:<br/>{wrapped_action}'


def format_label(event, action, max_length=MAX_LABEL_LINE_LENGTH, use_html=False):
    """Format the edge label with event and action, wrapping long lines"""
    if use_html:
        return format_label_html(event, action, max_length)
    
    wrapped_event = wrap_text(event, max_length)
    
    if action == '-':
        return f'{wrapped_event}:\n -'
    
    wrapped_action = wrap_text(action, max_length)
    return f'{wrapped_event}:\n{wrapped_action}'


def is_stable(state):
    """Return True if state is stable (no transient markers)."""
    return '^' not in state and '_' not in state


def csv_to_dot(csv_file, output_file=None, graph_name="State_Machine", use_html=False, use_color=False, merge_edges=False, events_only=False):
    """
    Convert CSV state machine to DOT format.
    
    Args:
        csv_file: Path to input CSV file
        output_file: Path to output .dot file (optional)
        graph_name: Name of the digraph
        use_html: If True, use HTML labels with formatting
        use_color: If True, color nodes and their incoming edges
        merge_edges: If True, enable edge concentrating
        events_only: If True, show only event names without action details
    """
    # Read CSV
    with open(csv_file, 'r') as f:
        reader = csv.reader(f)
        rows = list(reader)
    
    if len(rows) < 2:
        print("Error: CSV must have at least a header row and one data row")
        return
    
    header = rows[0]
    state_col = header[0]  # First column is state names
    events = header[1:]    # Rest are events
    
    # Extract states and transitions
    states = []
    transitions = []
    
    for row in rows[1:]:
        if not row or not row[0].strip():
            continue
        
        current_state = row[0].strip()
        if not current_state:
            continue
            
        states.append(current_state)
        
        # Process each event for this state
        for i, event in enumerate(events):
            if i + 1 >= len(row):
                continue
                
            cell_value = row[i + 1].strip()
            parsed = parse_transition(cell_value)
            
            if parsed:
                action, next_state = parsed
                transitions.append({
                    'from': current_state,
                    'to': next_state,
                    'event': event,
                    'action': action
                })
    
    # Generate DOT file
    dot_lines = []
    dot_lines.append(f'digraph {graph_name} {{')
    dot_lines.append('    node [shape=ellipse];')
    if merge_edges:
        dot_lines.append('    concentrate=true;')
    else:
        dot_lines.append('    // concentrate=true;')
    dot_lines.append('')
    dot_lines.append('    // States')
    
    # Assign colors to states if using color mode
    state_colors = {}
    if use_color:
        for i, state in enumerate(states):
            state_colors[state] = COLOR_PALETTE[i % len(COLOR_PALETTE)]
    
    # Track incoming edges for each state (for coloring)
    incoming_edges = {state: [] for state in states}
    for trans in transitions:
        incoming_edges[trans['to']].append(trans)
    
    # Add states
    stable_states = []  # Stable states
    for state in states:
        norm_state = normalize_state_name(state)
        state_attrs = []
        stable = is_stable(state)
        
        # Apply node style based on stable vs transient
        if stable:
            stable_states.append(state)
            if STABLE_NODE_STYLE:
                state_attrs.append(f'style="{STABLE_NODE_STYLE}"')
            if STABLE_NODE_SHAPE:
                state_attrs.append(f'shape="{STABLE_NODE_SHAPE}"')
            if STABLE_NODE_FONTSIZE:
                state_attrs.append(f'fontsize="{STABLE_NODE_FONTSIZE}"')
            if STABLE_NODE_FONTNAME:
                state_attrs.append(f'fontname="{STABLE_NODE_FONTNAME}"')
            if STABLE_NODE_WIDTH:
                state_attrs.append(f'width="{STABLE_NODE_WIDTH}"')
            if STABLE_NODE_HEIGHT:
                state_attrs.append(f'height="{STABLE_NODE_HEIGHT}"')
        else:
            # Transient node
            if TRANSIENT_NODE_STYLE:
                state_attrs.append(f'style="{TRANSIENT_NODE_STYLE}"')
            if TRANSIENT_NODE_SHAPE:
                state_attrs.append(f'shape="{TRANSIENT_NODE_SHAPE}"')
            if TRANSIENT_NODE_FONTSIZE:
                state_attrs.append(f'fontsize="{TRANSIENT_NODE_FONTSIZE}"')
            if TRANSIENT_NODE_FONTNAME:
                state_attrs.append(f'fontname="{TRANSIENT_NODE_FONTNAME}"')
            if TRANSIENT_NODE_WIDTH:
                state_attrs.append(f'width="{TRANSIENT_NODE_WIDTH}"')
            if TRANSIENT_NODE_HEIGHT:
                state_attrs.append(f'height="{TRANSIENT_NODE_HEIGHT}"')
        
        # Add color if enabled
        if use_color and state in state_colors:
            state_attrs.append(f'fillcolor="{state_colors[state]}"')
            # Ensure style includes filled for color to show
            if 'style="filled"' not in ', '.join(state_attrs):
                state_attrs.append('style="filled"')
        
        # Render state label for states with special characters
        if '^' in state:
            # Add label for states with special characters
            if use_html:
                html_label = format_state_html(state)
                state_attrs.append(f'label=<{html_label}>')
            else:
                state_attrs.append(f'label="{state}"')
        
        if state_attrs:
            attrs_str = ', '.join(state_attrs)
            dot_lines.append(f'    {norm_state} [{attrs_str}];')
        else:
            dot_lines.append(f'    {norm_state};')
    
    dot_lines.append('')
    dot_lines.append('    // Transitions')
    
    # Add transitions
    for trans in transitions:
        from_state = normalize_state_name(trans['from'])
        to_state = normalize_state_name(trans['to'])
        
        if events_only:
            label = trans['event']
        else:
            label = format_label(trans['event'], trans['action'], use_html=use_html)
        
        edge_attrs = []
        if use_html and not events_only:
            edge_attrs.append(f'label=<{label}>')
        else:
            edge_attrs.append(f'label="{label}"')
        
        # Add edge color if enabled
        if use_color and trans['to'] in state_colors:
            edge_color = adjust_color(state_colors[trans["to"]], EDGE_COLOR_SATURATION, EDGE_COLOR_LIGHTNESS)
            edge_attrs.append(f'color="{edge_color}"')
        
        attrs_str = ', '.join(edge_attrs)
        dot_lines.append(f'    {from_state} -> {to_state} [{attrs_str}];')
    
    dot_lines.append('}')
    
    # Output
    dot_content = '\n'.join(dot_lines)
    
    if output_file:
        with open(output_file, 'w') as f:
            f.write(dot_content)
        print(f"Generated DOT file: {output_file}")
    else:
        print(dot_content)
    
    return dot_content


def main():
    if len(sys.argv) < 2:
        print("Usage: python csv_to_dot.py [--html] [--color] [--merge-edges] [--events-only] <input.csv> [output.dot]")
        print("\nExample:")
        print("  python csv_to_dot.py input.csv output.dot")
        print("  python csv_to_dot.py --html input.csv output.dot")
        print("  python csv_to_dot.py --color input.csv output.dot")
        print("  python csv_to_dot.py --merge-edges input.csv output.dot")
        print("  python csv_to_dot.py --events-only input.csv output.dot")
        print("  python csv_to_dot.py --html --color input.csv output.dot")
        print("  python csv_to_dot.py --html --color --merge-edges input.csv output.dot")
        print("  python csv_to_dot.py input.csv  # prints to stdout")
        sys.exit(1)
    
    use_html = False
    use_color = False
    merge_edges = False
    events_only = False
    args = sys.argv[1:]
    
    # Check for --html flag
    if '--html' in args:
        use_html = True
        args.remove('--html')
    
    # Check for --color flag
    if '--color' in args:
        use_color = True
        args.remove('--color')

    # Check for --merge-edges flag
    if '--merge-edges' in args:
        merge_edges = True
        args.remove('--merge-edges')

    # Check for --events-only flag
    if '--events-only' in args:
        events_only = True
        args.remove('--events-only')
    
    if len(args) < 1:
        print("Error: input.csv file required")
        sys.exit(1)
    
    input_file = args[0]
    output_file = args[1] if len(args) > 1 else None
    
    # Extract graph name from input filename
    graph_name = input_file.split('/')[-1].split('.')[0]
    graph_name = graph_name.replace('-', '_').replace(' ', '_')
    
    csv_to_dot(input_file, output_file, graph_name, use_html, use_color, merge_edges, events_only)


if __name__ == '__main__':
    main()
