import tkinter as tk
from tkinter import messagebox
import math

# ======================================
# WINDOW
# ======================================
root = tk.Tk()
root.title("Evacuation CAD Assistant — US (IBC) | UK | RU")
root.geometry("1400x900")

canvas = tk.Canvas(root, bg="white")
canvas.pack(fill=tk.BOTH, expand=True)

# ======================================
# CONSTANTS
# ======================================
SCALE = 10  # 1 m = 10 pixels

# ======================================
# USER INPUTS
# ======================================
floor_w = tk.DoubleVar(value=60)   # meters
floor_h = tk.DoubleVar(value=40)   # meters
occupants = tk.IntVar(value=120)
country = tk.StringVar(value="US")
sprinklered = tk.BooleanVar(value=True)

# store last analysis for popup
last_analysis = {}

# ======================================
# BUILD FLOOR FROM WIDTH/HEIGHT
# ======================================
def build_floor():
    w_px = floor_w.get() * SCALE
    h_px = floor_h.get() * SCALE
    return [
        (50, 50),
        (50 + w_px, 50),
        (50 + w_px, 50 + h_px),
        (50, 50 + h_px),
    ]

# ======================================
# STAIRS
# ======================================
stairs = [
    [200, 200, 240, 240],
    [600, 300, 640, 340],
]
dragging = None
selected = None

# ======================================
# EXIT COUNT (SIMPLIFIED, PER COUNTRY)
# ======================================
def required_exits(country_code, occ):
    if country_code == "US":
        if occ <= 50:
            return 1
        elif occ <= 500:
            return 2
        else:
            return 3
    if country_code == "UK":
        if occ <= 60:
            return 1
        elif occ <= 600:
            return 2
        else:
            return 3
    if country_code == "RU":
        if occ <= 20:
            return 1
        else:
            return 2

# ======================================
# GEOMETRY HELPERS
# ======================================
def dist(a, b):
    return math.dist(a, b)

def stair_centers():
    return [((s[0] + s[2]) / 2, (s[1] + s[3]) / 2) for s in stairs]

def floor_diag_pixels(poly):
    return max(dist(a, b) for a in poly for b in poly)

def generate_grid(floor_poly, step=SCALE):  # 1 m grid
    xs = [p[0] for p in floor_poly]
    ys = [p[1] for p in floor_poly]
    pts = []
    x = min(xs)
    while x <= max(xs):
        y = min(ys)
        while y <= max(ys):
            pts.append((x, y))
            y += step
        x += step
    return pts

# ======================================
# TRAVEL LIMITS (METERS → PIXELS)
# ======================================
def travel_limit_pixels(country_code):
    # simplified design-aid values in meters
    if country_code == "US":
        # exit access travel distance: approx 60m / 90m
        limit_m = 90 if sprinklered.get() else 60
    elif country_code == "UK":
        # typical office-like limit ~45m
        limit_m = 45
    elif country_code == "RU":
        # use 45m radius for dual-route coverage
        limit_m = 45
    else:
        limit_m = 60
    return limit_m * SCALE

# ======================================
# TRAVEL CHECK (ALL COUNTRIES)
# ======================================
def travel_check(floor_poly):
    grid = generate_grid(floor_poly)
    centers = stair_centers()
    limit_px = travel_limit_pixels(country.get())

    worst_pt = None
    worst_val = 0
    fail_pts = []

    for g in grid:
        dmin = min(dist(g, c) for c in centers)
        if dmin > worst_val:
            worst_val = dmin
            worst_pt = g
        if dmin > limit_px:
            fail_pts.append(g)

    travel_ok = (len(fail_pts) == 0)
    return travel_ok, worst_pt, worst_val, fail_pts

# ======================================
# US (IBC) REMOTENESS CHECK
# ======================================
def ibc_check(floor_poly):
    if len(stairs) < 2:
        return None, None, None, True  # no remoteness check if only one stair
    centers = stair_centers()
    diag = floor_diag_pixels(floor_poly)
    required = 0.5 * diag  # abstracted IBC remoteness
    best = 1e9
    pair = None
    for i in range(len(centers)):
        for j in range(i + 1, len(centers)):
            d = dist(centers[i], centers[j])
            if d < best:
                best = d
                pair = (centers[i], centers[j])
    remoteness_ok = (best is None) or (best >= required)
    return pair, best, required, remoteness_ok

# ======================================
# RU DUAL-ROUTE FIELD
# ======================================
def ru_dual_field(floor_poly):
    grid = generate_grid(floor_poly)
    centers = stair_centers()
    limit_px = travel_limit_pixels("RU")

    green = []
    yellow = []
    red = []

    for g in grid:
        count = sum(1 for c in centers if dist(g, c) <= limit_px)
        if count >= 2:
            green.append(g)
        elif count == 1:
            yellow.append(g)
            continue
        else:
            red.append(g)

    worst = red[0] if red else (yellow[0] if yellow else None)
    independence_ok = (len(red) == 0 and len(yellow) == 0)
    return green, yellow, red, worst, independence_ok

# ======================================
# DRAW GRID
# ======================================
def draw_grid(floor_poly):
    xs = [p[0] for p in floor_poly]
    ys = [p[1] for p in floor_poly]
    x_min, x_max = min(xs), max(xs)
    y_min, y_max = min(ys), max(ys)

    step = SCALE
    x = x_min
    while x <= x_max:
        canvas.create_line(x, y_min, x, y_max, fill="#eeeeee")
        x += step
    y = y_min
    while y <= y_max:
        canvas.create_line(x_min, y, x_max, y, fill="#eeeeee")
        y += step

# ======================================
# MAIN DRAW
# ======================================
def draw():
    global last_analysis
    canvas.delete("all")
    floor_poly = build_floor()

    # 1) GRID
    draw_grid(floor_poly)

    # 2) FLOOR OUTLINE
    for i in range(len(floor_poly)):
        x1, y1 = floor_poly[i]
        x2, y2 = floor_poly[(i + 1) % len(floor_poly)]
        canvas.create_line(x1, y1, x2, y2, width=2)

    # 3) STAIRS
    for i, s in enumerate(stairs):
        x1, y1, x2, y2 = s
        outline = "blue" if i == selected else "black"
        canvas.create_rectangle(x1, y1, x2, y2, fill="lightblue", outline=outline, width=1)
        canvas.create_text((x1 + x2) / 2, y1 - 8, text=f"Stair {chr(65 + i)}", font=("Consolas", 9))

    country_code = country.get()
    occ = occupants.get()
    req = required_exits(country_code, occ)
    placed = len(stairs)
    exit_count_ok = (placed >= req)

    # Top status: line 1 (info)
    canvas.create_text(
        700,
        20,
        text=f"{country_code} | Occ: {occ} | Required exits: {req} | Provided: {placed}",
        font=("Consolas", 10)
    )

    overall_ok = True
    travel_ok = None
    remote_ok = None
    independence_ok = None
    guidance_lines = []

    # Exit count check first
    if not exit_count_ok:
        overall_ok = False
        guidance_lines.append("• Not enough stairs for this occupant load.")
        guidance_lines.append("  → Add at least one more stair.")
        status_text = "STATUS: FAIL – not enough exits"
        status_color = "red"
        travel_ok = None
    else:
        # 4) TRAVEL CHECK (ALL COUNTRIES)
        travel_ok, worst_pt, worst_val, fail_pts = travel_check(floor_poly)

        # Draw travel failures only for US & UK (RU has its own field)
        if country_code in ("US", "UK"):
            for p in fail_pts:
                x, y = p
                canvas.create_oval(x - 2, y - 2, x + 2, y + 2, fill="red", outline="")
            if worst_pt:
                xw, yw = worst_pt
                canvas.create_oval(xw - 6, yw - 6, xw + 6, yw + 6, outline="black", width=2)

        # Country-specific overlays
        if country_code == "US":
            pair, actual, required, remote_ok = ibc_check(floor_poly)

            # Draw remoteness
            if pair:
                (x1, y1), (x2, y2) = pair
                canvas.create_line(x1, y1, x2, y2, width=3, fill="red")

            # Guidance logic
            if not travel_ok:
                overall_ok = False
                guidance_lines.append("• Some areas are too far from any stair (red dots).")
                guidance_lines.append("  → Move an existing stair toward the black-ring point,")
                guidance_lines.append("    or add a new stair near that location.")
                if len(stairs) >= 4:
                    guidance_lines.append("  → Even with several stairs, deep red remains.")
                    guidance_lines.append("    Consider reducing floor depth or subdividing the plan.")
            if pair and not remote_ok:
                overall_ok = False
                guidance_lines.append("• The highlighted stair pair is too close together (red line).")
                guidance_lines.append("  → Move those stairs farther apart, toward opposite sides.")
            if travel_ok and (remote_ok or pair is None):
                guidance_lines.append("• Travel and remoteness appear acceptable in this simplified model.")

        elif country_code == "UK":
            if not travel_ok:
                overall_ok = False
                guidance_lines.append("• Red areas are too far from any stair (travel limit ~45m).")
                guidance_lines.append("  → Move or add stairs so red zones disappear.")
                guidance_lines.append("  → The black ring marks the farthest point from any exit.")
            else:
                guidance_lines.append("• All sampled points are within travel distance to at least one stair.")

        elif country_code == "RU":
            # RU dual-route field instead of simple travel dots
            green, yellow, red_pts, worst_ru, independence_ok = ru_dual_field(floor_poly)
            for p in green:
                x, y = p
                canvas.create_oval(x - 2, y - 2, x + 2, y + 2, fill="green", outline="")
            for p in yellow:
                x, y = p
                canvas.create_oval(x - 2, y - 2, x + 2, y + 2, fill="yellow", outline="")
            for p in red_pts:
                x, y = p
                canvas.create_oval(x - 2, y - 2, x + 2, y + 2, fill="red", outline="")
            if worst_ru:
                xw, yw = worst_ru
                canvas.create_rectangle(xw - 6, yw - 6, xw + 6, yw + 6, outline="black", width=2)

            if not independence_ok:
                overall_ok = False
                guidance_lines.append("• Green = 2 escape routes, Yellow = 1 route, Red = no route.")
                guidance_lines.append("  → Add or move stairs so yellow/red zones shrink and turn green.")
            else:
                guidance_lines.append("• All sampled points appear to have two independent escape routes.")

    # Overall status text line 2
    if overall_ok and exit_count_ok:
        status_text = "STATUS: PASS (within simplified limits)"
        status_color = "darkgreen"
    elif not exit_count_ok:
        status_text = "STATUS: FAIL – not enough exits"
        status_color = "red"
    else:
        status_text = "STATUS: FAIL – see guidance"
        status_color = "red"

    canvas.create_text(
        700,
        38,
        text=status_text,
        font=("Consolas", 10),
        fill=status_color
    )

    # Title per mode (thin text)
    if country_code == "US":
        title = "US (IBC) – Travel distance + exit remoteness (simplified)"
    elif country_code == "UK":
        title = "UK – Travel distance to nearest stair (simplified)"
    else:
        title = "RU – Dual escape redundancy (simplified)"
    canvas.create_text(700, 56, text=title, font=("Consolas", 9))

    # 6) GUIDANCE PANEL (BOTTOM LEFT, SMALL FONT)
    if guidance_lines:
        y0 = 760
        canvas.create_text(20, y0, text="Guidance:", anchor="nw", font=("Consolas", 10, "bold"))
        for i, line in enumerate(guidance_lines):
            canvas.create_text(20, y0 + 18 + i * 14, text=line, anchor="nw", font=("Consolas", 9))

    # 7) SIMPLE LEGEND (RIGHT SIDE)
    legend_x = 1080
    legend_y = 90
    canvas.create_rectangle(legend_x - 10, legend_y - 20, legend_x + 260, legend_y + 140,
                            outline="#cccccc", fill="white")
    canvas.create_text(legend_x + 120, legend_y - 10, text="Legend", font=("Consolas", 10, "bold"))

    if country_code in ("US", "UK"):
        canvas.create_oval(legend_x, legend_y + 10, legend_x + 10, legend_y + 20, fill="red", outline="")
        canvas.create_text(legend_x + 20, legend_y + 15,
                           text="Too far from nearest stair", anchor="w", font=("Consolas", 9))
        canvas.create_oval(legend_x, legend_y + 32, legend_x + 10, legend_y + 42, outline="black", width=2)
        canvas.create_text(legend_x + 20, legend_y + 37,
                           text="Farthest sampled point", anchor="w", font=("Consolas", 9))
        if country_code == "US":
            canvas.create_line(legend_x, legend_y + 60, legend_x + 20, legend_y + 60, fill="red", width=2)
            canvas.create_text(legend_x + 24, legend_y + 60,
                               text="Closest pair of exits (remoteness)", anchor="w", font=("Consolas", 9))

    if country_code == "RU":
        canvas.create_oval(legend_x, legend_y + 10, legend_x + 10, legend_y + 20, fill="green", outline="")
        canvas.create_text(legend_x + 20, legend_y + 15,
                           text="2+ escape routes", anchor="w", font=("Consolas", 9))
        canvas.create_oval(legend_x, legend_y + 32, legend_x + 10, legend_y + 42, fill="yellow", outline="")
        canvas.create_text(legend_x + 20, legend_y + 37,
                           text="Only 1 escape route", anchor="w", font=("Consolas", 9))
        canvas.create_oval(legend_x, legend_y + 54, legend_x + 10, legend_y + 64, fill="red", outline="")
        canvas.create_text(legend_x + 20, legend_y + 59,
                           text="No escape route", anchor="w", font=("Consolas", 9))
        canvas.create_rectangle(legend_x, legend_y + 76, legend_x + 10, legend_y + 86, outline="black", width=2)
        canvas.create_text(legend_x + 20, legend_y + 81,
                           text="Worst redundancy point", anchor="w", font=("Consolas", 9))

    # save analysis for popup
    last_analysis = {
        "country": country_code,
        "exit_count_ok": exit_count_ok,
        "travel_ok": travel_ok,
        "remote_ok": remote_ok,
        "independence_ok": independence_ok,
        "overall_ok": overall_ok,
        "guidance_lines": guidance_lines,
    }

# ======================================
# POPUP ANALYSIS
# ======================================
def show_analysis():
    if not last_analysis:
        return
    c = last_analysis["country"]
    lines = []
    lines.append(f"Country: {c}")
    if last_analysis["overall_ok"]:
        lines.append("STATUS: PASS (simplified model)")
    else:
        lines.append("STATUS: FAIL")

    if last_analysis["exit_count_ok"] is False:
        lines.append("- Not enough exits for occupant load.")
    elif last_analysis["exit_count_ok"]:
        lines.append("- Exit count: OK.")

    if c in ("US", "UK"):
        if last_analysis["travel_ok"] is False:
            lines.append("- Travel distance: some points too far from nearest stair.")
        elif last_analysis["travel_ok"]:
            lines.append("- Travel distance: OK.")

    if c == "US":
        if last_analysis["remote_ok"] is False:
            lines.append("- Exit remoteness: closest pair of exits too close.")
        elif last_analysis["remote_ok"] is True:
            lines.append("- Exit remoteness: OK.")

    if c == "RU":
        if last_analysis["independence_ok"] is False:
            lines.append("- Dual-route independence: some zones have only one/no route.")
        elif last_analysis["independence_ok"] is True:
            lines.append("- Dual-route independence: OK.")

    if last_analysis["guidance_lines"]:
        lines.append("")
        lines.append("Suggestions:")
        for g in last_analysis["guidance_lines"]:
            lines.append(g.strip())

    message = "\n".join(lines)
    messagebox.showinfo("Layout Analysis", message)

# ======================================
# CONTROLS
# ======================================
panel = tk.Frame(root)
panel.pack(fill=tk.X)

tk.Label(panel, text="Width (m)", font=("Consolas", 9)).pack(side=tk.LEFT)
tk.Entry(panel, textvariable=floor_w, width=5, font=("Consolas", 9)).pack(side=tk.LEFT)

tk.Label(panel, text="Depth (m)", font=("Consolas", 9)).pack(side=tk.LEFT)
tk.Entry(panel, textvariable=floor_h, width=5, font=("Consolas", 9)).pack(side=tk.LEFT)

tk.Label(panel, text="Occupants", font=("Consolas", 9)).pack(side=tk.LEFT)
tk.Entry(panel, textvariable=occupants, width=6, font=("Consolas", 9)).pack(side=tk.LEFT)

tk.Label(panel, text="Country", font=("Consolas", 9)).pack(side=tk.LEFT)
tk.OptionMenu(panel, country, "US", "UK", "RU", command=lambda e: draw()).pack(side=tk.LEFT)

tk.Checkbutton(panel, text="Sprinklered (US travel)", variable=sprinklered,
               command=lambda: draw(), font=("Consolas", 9)).pack(side=tk.LEFT, padx=10)

tk.Button(panel, text="Add Stair", command=lambda: add_stair(), font=("Consolas", 9)).pack(side=tk.LEFT, padx=5)
tk.Button(panel, text="Delete Stair", command=lambda: delete_stair(), font=("Consolas", 9)).pack(side=tk.LEFT, padx=5)
tk.Button(panel, text="Check Layout", command=show_analysis, font=("Consolas", 9)).pack(side=tk.LEFT, padx=10)

# ======================================
# STAIR INTERACTION
# ======================================
def add_stair():
    stairs.append([300, 300, 340, 340])
    draw()

def delete_stair():
    global selected
    if selected is not None and len(stairs) > 1:
        stairs.pop(selected)
        selected = None
    draw()

def inside(x, y, r):
    return r[0] < x < r[2] and r[1] < y < r[3]

def move(r, x, y):
    w = r[2] - r[0]
    h = r[3] - r[1]
    r[0] = x - w / 2
    r[1] = y - h / 2
    r[2] = x + w / 2
    r[3] = y + h / 2

def down(e):
    global dragging, selected
    dragging = None
    for i, r in enumerate(stairs):
        if inside(e.x, e.y, r):
            dragging = i
            selected = i
            break
    draw()

def drag(e):
    if dragging is not None:
        move(stairs[dragging], e.x, e.y)
        draw()

def up(e):
    global dragging
    dragging = None

canvas.bind("<Button-1>", down)
canvas.bind("<B1-Motion>", drag)
canvas.bind("<ButtonRelease-1>", up)

draw()
root.mainloop()
