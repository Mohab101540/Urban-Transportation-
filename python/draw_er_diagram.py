"""Draw the entity relationship diagram from the live MySQL database.

Tables, columns, types and keys are read from MySQL itself, so the diagram always
matches the real schema. Only the positions are chosen by hand.
Writes outputs/database/er_diagram.png. Usage: python python/draw_er_diagram.py
"""
import re

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

from common import OUTPUTS
from load_database import TABLES, connect

# Left to right, then top to bottom, so that related tables are neighbors.
LAYOUT = [
    ["bus_clusters", "bus_hourly_share", "bus_route_profile", "bus_segment_speeds"],
    ["bus_routes", "bus_segments"],
    ["bus_ridership", "express_load", "bus_stops"],
    ["calendar", "site_stop_links"],
    ["subway_ridership", "traffic_counts", "count_sites"],
    ["station_hourly_share", "station_complexes", "station_clusters"],
]
REFERENCE = {"calendar", "bus_routes", "bus_stops", "bus_segments", "station_complexes",
             "count_sites"}
INK, SOFT, LINE = "#191919", "#666666", "#7a7a7a"
WIDTH, GAP, ROW, HEIGHT = 5.4, 1.5, 0.34, 17.5


def read_schema():
    """Read tables, columns and keys from the live database, so the diagram matches it."""
    connection = connect()
    cursor = connection.cursor()
    cursor.execute("""SELECT table_name, column_name, column_type, column_key = 'PRI'
                      FROM information_schema.columns WHERE table_schema = DATABASE()
                      ORDER BY table_name, ordinal_position""")
    columns = {}
    for table, name, kind, primary in cursor.fetchall():
        kind = kind.decode() if isinstance(kind, bytes) else kind
        if table in TABLES:  # views are left out
            columns.setdefault(table, []).append([name, kind, bool(primary), False])
    cursor.execute("""SELECT table_name, column_name, referenced_table_name, constraint_name
                      FROM information_schema.key_column_usage
                      WHERE table_schema = DATABASE() AND referenced_table_name IS NOT NULL
                      ORDER BY constraint_name""")
    links = cursor.fetchall()
    connection.close()
    for child, name, _, _ in links:
        next(c for c in columns[child] if c[0] == name)[3] = True
    return columns, links


def shorten(columns):
    """Show the 24 hour columns as one line."""
    kept = [c for c in columns if not re.fullmatch(r"hour_([1-9]|1\d|2[0-3])", c[0])]
    return [["hour_0 to hour_23", *c[1:]] if c[0] == "hour_0" else c for c in kept]


def draw_table(axis, name, columns, x, top):
    """Draw one table as a box and return the position of each column."""
    height = ROW * (len(columns) + 1.25)
    axis.add_patch(Rectangle((x, top - height), WIDTH, height, facecolor="white",
                             edgecolor="#b5b5b5", linewidth=1, zorder=2))
    axis.add_patch(Rectangle((x, top - ROW * 1.15), WIDTH, ROW * 1.15, zorder=2,
                             facecolor="#0e3d7e" if name in REFERENCE else "#b3470f"))
    axis.text(x + 0.12, top - ROW * 0.58, name, color="white", fontweight="bold", fontsize=11,
              va="center", zorder=3)
    rows = {}
    for i, (column, kind, primary, foreign) in enumerate(columns):
        y = top - ROW * (i + 1.7)
        rows[column] = y
        axis.text(x + 0.12, y, " ".join(["PK"] * primary + ["FK"] * foreign), color="#b3470f",
                  fontsize=7.5, fontweight="bold", va="center", zorder=3)
        axis.text(x + 1.05, y, column, color=INK, fontsize=9.5, va="center", zorder=3)
        axis.text(x + WIDTH - 0.1, y, kind.replace("tinyint(1)", "boolean"), color=SOFT,
                  fontsize=8, va="center", ha="right", zorder=3)
    return {"x": x, "top": top, "bottom": top - height, "rows": rows}


def draw_link(axis, parent, child, column, one_to_one, shift):
    """Draw a line with one bar at the parent and a crow's foot at the child."""
    if parent["x"] == child["x"]:  # one above the other
        x = parent["x"] + WIDTH / 2
        down = parent["top"] > child["top"]
        start = parent["bottom"] if down else parent["top"]
        end = child["top"] if down else child["bottom"]
        path, way = [(x, start), (x, end)], (0, -1 if down else 1)
    else:
        right = child["x"] > parent["x"]
        start_x = parent["x"] + WIDTH * right
        end_x = child["x"] + WIDTH * (not right)
        end = child["rows"][column]
        start = min(max(end, parent["bottom"] + 0.3), parent["top"] - 0.3)
        middle = (start_x + end_x) / 2 + shift
        path = [(start_x, start), (middle, start), (middle, end), (end_x, end)]
        way = (1 if right else -1, 0)
    axis.plot(*zip(*path), color=LINE, linewidth=1.3, zorder=1)

    def across(point, back, size=0.11):
        """End points of a short bar across the line, at a distance from the table."""
        x, y = point[0] + way[0] * back, point[1] + way[1] * back
        return [x - way[1] * size, x + way[1] * size], [y - way[0] * size, y + way[0] * size]

    axis.plot(*across(path[0], 0.16), color=LINE, linewidth=1.6, zorder=1)
    if one_to_one:
        axis.plot(*across(path[-1], -0.16), color=LINE, linewidth=1.6, zorder=1)
    else:
        foot_x, foot_y = across(path[-1], 0)
        tip = (path[-1][0] - way[0] * 0.26, path[-1][1] - way[1] * 0.26)
        for x, y in zip(foot_x, foot_y):
            axis.plot([tip[0], x], [tip[1], y], color=LINE, linewidth=1.3, zorder=1)


def main():
    """Place all tables, draw their links and save the diagram."""
    columns, links = read_schema()
    placed = [name for column in LAYOUT for name in column]
    if set(placed) != set(columns):
        raise SystemExit(f"Layout and database differ: {set(placed) ^ set(columns)}")
    total = len(LAYOUT) * WIDTH + (len(LAYOUT) - 1) * GAP
    figure, axis = plt.subplots(figsize=(total * 0.62, (HEIGHT + 1.8) * 0.62))
    boxes = {}
    for i, names in enumerate(LAYOUT):
        shown = {name: shorten(columns[name]) for name in names}
        used = sum(ROW * (len(c) + 1.25) for c in shown.values())
        space = (HEIGHT - used) / (len(names) + 1 if len(names) < 3 else len(names) - 1)
        y = HEIGHT - (space if len(names) < 3 else 0)
        for name in names:
            boxes[name] = draw_table(axis, name, shown[name], i * (WIDTH + GAP), y)
            y = boxes[name]["bottom"] - space
    for i, (child, column, parent, _) in enumerate(links):
        primary = [c[0] for c in columns[child] if c[2]]
        draw_link(axis, boxes[parent], boxes[child], column, primary == [column],
                  shift=(i % 3 - 1) * 0.18)
    axis.text(0, HEIGHT + 1.2, "Urban Transportation database", fontsize=17, fontweight="bold",
              color=INK)
    axis.text(0, HEIGHT + 0.65, "Blue: reference tables. Orange: measurements and links. "
              "One bar means one row, a crow's foot means many.", fontsize=11, color=SOFT)
    axis.set_xlim(-0.2, total + 0.2)
    axis.set_ylim(-0.3, HEIGHT + 1.8)
    axis.set_axis_off()
    folder = OUTPUTS / "database"
    folder.mkdir(parents=True, exist_ok=True)
    figure.savefig(folder / "er_diagram.png", dpi=150, bbox_inches="tight", facecolor="white")
    print(f"{len(columns)} tables, {len(links)} foreign keys")


if __name__ == "__main__":
    main()
