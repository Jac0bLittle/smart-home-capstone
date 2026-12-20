"""Parametric 3D-print parts for the Smart Home Model (ENEE 3850).

Run:  python3 make_parts.py [outdir]     (needs: pip install manifold3d trimesh)
Every dimension is in millimetres. Servo numbers are typical MG90S/SG90
values; test-print tracker_base first and adjust SERVO_* if the fit is off.
"""
import sys, os
import numpy as np
import trimesh
from manifold3d import Manifold, set_circular_segments

set_circular_segments(64)
OUT = sys.argv[1] if len(sys.argv) > 1 else "stl"
os.makedirs(OUT, exist_ok=True)

# ---------------- shared parameters ----------------
CLR = 0.3                      # printing clearance per side
SERVO_L, SERVO_W = 22.8, 12.4  # MG90S body length (shaft end to wire end), width
SERVO_SHAFT_FROM_END = 5.9     # shaft centre to the near end of the body
SERVO_TAB_UNDER = 15.9         # body bottom to underside of the mounting tabs
SERVO_TAB_T = 2.5              # tab thickness
SERVO_HOLE_PITCH = 27.8        # tab screw hole spacing
SERVO_HORN_FACE = 29.5         # body bottom to outer face of the horn arm
PILOT = 1.8                    # pilot hole for the servo's M2 self-tapping screws
M3 = 3.4                       # M3 clearance
HORN_W, HORN_DEPTH = 6.5, 1.8  # horn-arm pocket width / depth

# solar panel, measured Dec 17 2026: 5 3/8" x 4 5/16" (136.5 x 109.5 mm); thickness assumed 3 mm
PANEL_L, PANEL_W, PANEL_T = 136.5, 109.5, 2.5   # thickness measured ~2-3 mm
INCH = 25.4

def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])

def cyl_z(d, z0, z1, x=0, y=0):
    return Manifold.cylinder(z1 - z0, d / 2).translate([x, y, z0])

def cyl_x(d, x0, x1, y=0, z=0):
    return Manifold.cylinder(x1 - x0, d / 2).rotate([0, 90, 0]).translate([x0, y, z])

def save(m, name):
    mesh = m.to_mesh()
    t = trimesh.Trimesh(vertices=np.asarray(mesh.vert_properties)[:, :3],
                        faces=np.asarray(mesh.tri_verts), process=True)
    assert t.is_watertight, name
    t.export(os.path.join(OUT, name + ".stl"))
    print(f"{name:28s} {t.extents.round(1)}  vol {t.volume/1000:.1f} cm3")
    return t

# Servo body y-range relative to its shaft (body runs toward +y)
SY0 = -SERVO_SHAFT_FROM_END
SY1 = SERVO_L - SERVO_SHAFT_FROM_END
HOLE_Y = ((SY0 + SY1) / 2 - SERVO_HOLE_PITCH / 2, (SY0 + SY1) / 2 + SERVO_HOLE_PITCH / 2)
ABOVE_TAB = SERVO_HORN_FACE - SERVO_TAB_UNDER - SERVO_TAB_T   # tab top -> horn face

# =============== 1. tracker_base: pan servo, shaft up at (0,0) ===============
def tracker_base():
    floor_t = 3.0
    top = floor_t + SERVO_TAB_UNDER                     # tabs rest here
    m = box(-25, 25, -20, 31, 0, floor_t)
    m += box(-SERVO_W/2 - 3.5, SERVO_W/2 + 3.5, HOLE_Y[0] - 3.5, HOLE_Y[1] + 3.5, 0, top)
    m -= box(-SERVO_W/2 - CLR, SERVO_W/2 + CLR, SY0 - CLR, SY1 + CLR, floor_t, top + 1)
    for hy in HOLE_Y:
        m -= cyl_z(PILOT, top - 10, top + 1, 0, hy)
    m -= box(-4, 4, SY1 - 1, HOLE_Y[1] + 5, floor_t, floor_t + 7)   # wire exit
    for x in (-20, 20):
        for y in (-15, 26):
            m -= cyl_z(M3, -1, floor_t + 1, x, y)
    return m

# =============== 2. tracker_yoke: sits on the pan horn, carries tilt servo ===============
A = 30.0          # inner face of each yoke arm (|x|)
ARM_T = 4.0
BASE_T = 4.0
AXIS_Z = BASE_T + 25.0   # tilt axis height above the bottom of the yoke (printed Dec 17: fits, unchanged)
YK_Y0, YK_Y1 = HOLE_Y[0] - 4, HOLE_Y[1] + 4

def tracker_yoke():
    m = box(-A - ARM_T, A + ARM_T, YK_Y0, YK_Y1, 0, BASE_T)
    # left arm: tilt servo goes through it, tabs on the outer face, shaft pointing +x
    left = box(-A - ARM_T, -A, YK_Y0, YK_Y1, 0, AXIS_Z + 9)
    left -= box(-A - ARM_T - 1, -A + 1, SY0 - CLR, SY1 + CLR,
                AXIS_Z - SERVO_W/2 - CLR, AXIS_Z + SERVO_W/2 + CLR)
    for hy in HOLE_Y:
        left -= cyl_x(PILOT, -A - ARM_T - 1, -A + 1, hy, AXIS_Z)
    # right arm: M3 pivot bolt
    right = box(A, A + ARM_T, -8, 8, 0, AXIS_Z + 8)
    right += cyl_x(16, A, A + ARM_T, 0, AXIS_Z)
    right -= cyl_x(M3, A - 1, A + ARM_T + 1, 0, AXIS_Z)
    m = m + left + right
    # gussets
    m += box(-A, -A + 6, YK_Y0, YK_Y0 + 3, BASE_T, BASE_T + 6)
    m += box(A - 6, A, -8, -5, BASE_T, BASE_T + 6)
    # pan horn pocket underneath (double-arm straight horn) + screwdriver hole
    m -= box(-18, 18, -HORN_W/2, HORN_W/2, -1, HORN_DEPTH)
    m -= cyl_z(8.5, -1, HORN_DEPTH + 2)
    m -= cyl_z(6.0, -1, BASE_T + 1)
    return m

# =============== 3. tracker_panel_plate: panel tray + LDR cross divider ===============
EAR_GAP = 26.0                     # tilt axis -> underside of plate
PLATE_T = 5.0                      # Dec 17: was 3.0; thicker so the ear screw heads sit below the panel
SCREW_HEAD_D, SCREW_HEAD_H = 6.8, 3.4   # counterbore for an M3 socket/pan head (head <= 3.0 mm tall)
LDR_LEAD_D, LDR_SEAT_D = 1.4, 5.9  # Dec 17: were 1.1 / 5.4 (too small on the print)
PLATE_Y = PANEL_W / 2 + 3.0
PX0, PX1 = -(PANEL_L / 2 + 5), PANEL_L / 2 + 37    # sensor zone at +x
LDR_CX = PANEL_L / 2 + 20
HORN_FACE_X = -A - ARM_T + ABOVE_TAB              # outer face of tilt horn
L_EAR = (HORN_FACE_X - HORN_DEPTH, HORN_FACE_X - HORN_DEPTH + 5.0)
R_EAR = (A - 5.0, A - 1.0)

FOOT_W = 12.0                      # ear foot that bolts under the plate
EAR_BOLT_Y = (-5.0, 5.0)

def ear_foot_x(x0, x1, inboard):
    return (x1, x1 + FOOT_W) if inboard > 0 else (x0 - FOOT_W, x0)

def ear(x0, x1, inboard):
    """Vertical ear (tilt axis at z = 0) with a foot under the plate."""
    e = box(x0, x1, -8, 8, 0, EAR_GAP)
    e += cyl_x(16, x0, x1, 0, 0)
    f0, f1 = ear_foot_x(x0, x1, inboard)
    e += box(min(f0, x0), max(f1, x1), -8, 8, EAR_GAP - 3.5, EAR_GAP)
    fx = (f0 + f1) / 2
    for y in EAR_BOLT_Y:
        e -= cyl_z(M3, EAR_GAP - 5, EAR_GAP + 1, fx, y)
        e -= Manifold.cylinder(2.6, 3.3, circular_segments=6).translate([fx, y, EAR_GAP - 3.5 - 0.01])  # M3 nut trap
    return e

def left_ear():
    le = ear(*L_EAR, inboard=+1)
    le -= box(L_EAR[0] - 1, L_EAR[0] + HORN_DEPTH, -HORN_W/2, HORN_W/2, -1, 21)   # single-arm horn slot
    le -= cyl_x(8.0, L_EAR[0] - 1, L_EAR[0] + HORN_DEPTH, 0, 0)                   # horn hub
    le -= cyl_x(6.0, L_EAR[0] - 1, L_EAR[1] + 1, 0, 0)                            # horn screw access
    return le

def right_ear():
    return ear(*R_EAR, inboard=-1) - cyl_x(M3, R_EAR[0] - 1, R_EAR[1] + 1, 0, 0)

def tracker_panel_plate(with_ears=False):
    z0 = EAR_GAP
    m = box(PX0, PX1, -PLATE_Y, PLATE_Y, z0, z0 + PLATE_T)
    # rim around panel
    ix, iy = PANEL_L / 2 + 0.5, PANEL_W / 2 + 0.5
    rim = box(-ix - 2, ix + 2, -iy - 2, iy + 2, z0 + PLATE_T, z0 + PLATE_T + PANEL_T - 0.5)
    rim -= box(-ix, ix, -iy, iy, z0, z0 + 20)
    rim -= box(-10, 10, -iy - 3, -iy + 1, z0, z0 + 20)        # finger notch
    m += rim
    m -= box(-6, 6, -4, 4, z0 - 1, z0 + PLATE_T + 1)            # panel lead hole
    for x in (-PANEL_L * 0.3, PANEL_L * 0.3):                  # lightening / tape access
        for y in (-PANEL_W * 0.25, PANEL_W * 0.25):
            m -= box(x - 12, x + 12, y - 12, y + 12, z0 - 1, z0 + PLATE_T + 1)
    # LDR quad + cross-shaped blinder (Weissbach & Aunkst)
    wall_h, wall_t, half = 22.0, 1.6, 16.0
    m += box(LDR_CX - half, LDR_CX + half, -wall_t/2, wall_t/2, z0 + PLATE_T, z0 + PLATE_T + wall_h)
    m += box(LDR_CX - wall_t/2, LDR_CX + wall_t/2, -half, half, z0 + PLATE_T, z0 + PLATE_T + wall_h)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = LDR_CX + sx * 6.5, sy * 6.5
            for dx in (-1.7, 1.7):                  # two leads, 3.4 mm pitch
                m -= cyl_z(LDR_LEAD_D, z0 - 1, z0 + PLATE_T + 1, cx + dx, cy)
            m -= cyl_z(LDR_SEAT_D, z0 + PLATE_T - 1.0, z0 + PLATE_T + 1, cx, cy)  # seat for 5 mm head
    # M3 holes for the two ears' feet
    for (x0, x1), inb in ((L_EAR, +1), (R_EAR, -1)):
        f0, f1 = ear_foot_x(x0, x1, inb)
        for y in EAR_BOLT_Y:
            m -= cyl_z(M3, z0 - 1, z0 + PLATE_T + 1, (f0 + f1) / 2, y)
            m -= cyl_z(SCREW_HEAD_D, z0 + PLATE_T - SCREW_HEAD_H, z0 + PLATE_T + 1, (f0 + f1) / 2, y)  # head fully below the panel
    if with_ears:
        m += left_ear() + right_ear()
    return m

def tracker_tilt_ears():
    """Both ears laid flat for printing (outer face on the bed)."""
    le = left_ear().rotate([0, -90, 0])
    re = right_ear().rotate([0, 90, 0])
    def to_bed(m, dx):
        b = m.bounding_box()
        return m.translate([dx - b[0], -b[1], -b[2]])
    return to_bed(le, 0) + to_bed(re, 45)

# =============== 4. pir_wall_bezel: HC-SR501 behind a wall cut-out ===============
def pir_wall_bezel():
    t = 3.0
    m = box(-24, 24, -19, 19, 0, t)
    m -= cyl_z(24.0, -1, t + 1)                         # dome window
    for x in (-14.25, 14.25):                           # PCB holes, 28.5 mm apart
        m -= cyl_z(2.2, -1, t + 1, x, 0)
        m += cyl_z(5.0, t, t + 3, x, 0) - cyl_z(1.8, t - 1, t + 4, x, 0)  # standoffs
    for x in (-20, 20):
        for y in (-15, 15):
            m -= cyl_z(3.0, -1, t + 1, x, y)            # #4 wood screws into the wall
            m -= Manifold.cylinder(1.6, 1.5, 3.0).translate([x, y, -0.01])  # countersink
    return m

# =============== 5. climate_fan_heater_bracket + heater_backing_disc ===============
# Dec 17: the fan now mounts on the INSIDE face (the groove used to be 9 mm away and the 10 mm fan hit it).
# The heater is a 2 3/8" (60.3 mm) round adhesive film, too flimsy to stand alone, so it is stuck to a printed
# PETG disc (heater_backing_disc) whose key drops into the groove. Fan centre raised to the disc centre.
FAN_SIZE, FAN_T, FAN_PITCH = 40.0, 10.0, 32.0
HEATER_D = 2.375 * INCH            # 60.3 mm
DISC_D, DISC_T = HEATER_D + 3.0, 2.0
GROOVE_W, GROOVE_DEPTH = 2.4, 4.5
BR_T = 3.0
RAIL_Y0 = BR_T + FAN_T + 3.0       # rail starts past the fan
RAIL_LEN = 52.0
RAIL_TOP = BR_T + 6.0
FAN_Z = RAIL_TOP + DISC_D / 2 - 2.0   # fan centre = disc centre

def climate_fan_heater_bracket():
    t = BR_T
    foot = box(-25, 25, 0, RAIL_Y0 + RAIL_LEN + 4, 0, t)
    for x in (-19, 19):
        foot -= cyl_z(3.0, -1, t + 1, x, RAIL_Y0 + RAIL_LEN - 4)      # screws into the floor
    face = box(-23, 23, 0, t, 0, FAN_Z + FAN_SIZE / 2 + 3)
    face -= Manifold.cylinder(t + 2, 19).rotate([-90, 0, 0]).translate([0, -1, FAN_Z])   # airflow hole
    for x in (-FAN_PITCH / 2, FAN_PITCH / 2):
        for z in (-FAN_PITCH / 2, FAN_PITCH / 2):
            face -= Manifold.cylinder(t + 2, M3 / 2).rotate([-90, 0, 0]).translate([x, -1, FAN_Z + z])
    rail = box(-4, 4, RAIL_Y0, RAIL_Y0 + RAIL_LEN, t, RAIL_TOP)
    rail -= box(-GROOVE_W / 2, GROOVE_W / 2, RAIL_Y0 + 2, RAIL_Y0 + RAIL_LEN + 1, RAIL_TOP - GROOVE_DEPTH, RAIL_TOP + 1)
    m = foot + face + rail
    m += box(-25, -22, t, RAIL_Y0 - 1, t, FAN_Z) + box(22, 25, t, RAIL_Y0 - 1, t, FAN_Z)   # side gussets (clear of the fan)
    return m

def heater_backing_disc(placed=False):
    """PETG backing for the round film heater, D-shaped (Dec 17, Jacob): round top, square bottom whose long
    key fills the bracket groove, so it stands upright without rocking. Prints flat.
    Local frame: u (x) along the rail, v (y) up, centre of the round top at v = 0 (= fan axis when placed)."""
    r = DISC_D / 2
    v_flat = RAIL_TOP - FAN_Z                         # bottom edge of the D, level with the rail top
    key_half = (RAIL_LEN - 6) / 2                     # key runs almost the whole groove
    d = Manifold.cylinder(DISC_T, r) - box(-r - 1, r + 1, -r - 1, 0, -1, DISC_T + 1)   # round top half
    d += box(-r, r, v_flat, 0.01, 0, DISC_T)                                          # square bottom half
    d += box(-key_half, key_half, v_flat - (GROOVE_DEPTH - 0.2), v_flat + 0.01, 0, DISC_T)   # key in the groove
    d -= box(-3, 3, r - 6, r + 1, -1, DISC_T + 1)                                     # lead notch at the top
    # 0.4 mm locating ring for the heater (centred 1 mm above the axis so the film clears the rail)
    ring = Manifold.cylinder(0.5, HEATER_D / 2 + 0.8) - Manifold.cylinder(0.5, HEATER_D / 2)
    d -= ring.translate([0, 1.0, DISC_T - 0.4])
    if placed:   # stand it in the groove: disc plane = y-z, centred on the fan axis
        d = d.rotate([90, 0, 0]).rotate([0, 0, 90]).translate([-DISC_T / 2, RAIL_Y0 + RAIL_LEN / 2, FAN_Z])
    return d

# =============== 6. sensor_vent_housing: BME680 / SHT40 ===============
def sensor_vent_housing():
    iw, il, ih, w = 26.0, 32.0, 12.0, 1.8
    m = box(-iw/2 - w, iw/2 + w, -il/2 - w, il/2 + w, 0, ih + w)
    m -= box(-iw/2, iw/2, -il/2, il/2, w, ih + w + 1)          # open top = back against wall
    for i in range(5):                                          # vent slots on both long sides
        y = -il/2 + 5 + i * 5.5
        m -= box(-iw/2 - w - 1, iw/2 + w + 1, y, y + 2.5, w + 3, ih - 1)
    m -= box(-5, 5, il/2 - 1, il/2 + w + 1, ih + w - 5, ih + w + 1)  # cable notch
    m += box(-iw/2, iw/2, -il/2, -il/2 + 1.2, w, w + 4) - box(-iw/2+3, iw/2-3, -il/2-1, -il/2+2, w+1.5, w+5)
    ox = iw/2 + w                                               # wall flanges
    m += box(-ox - 6, -ox + 0.01, -8, 8, ih + w - 2.5, ih + w)
    m += box(ox - 0.01, ox + 6, -8, 8, ih + w - 2.5, ih + w)
    for x in (-iw/2 - w - 3, iw/2 + w + 3):
        m -= cyl_z(3.0, ih + w - 4, ih + w + 1, x, 0)
    return m

# Dec 17: the BME680 only fits lying flat on the closed face, and its cable needs a way out. Its socket is
# side-entry (cable leaves parallel to the board), so the box stays shallow with cable slots at board level.
# The original sensor_vent_housing stays for the SHT40 (fits on its side).
# BME680 measured Dec 17: board ~20 x 27 mm, ~7-8 mm tall with its side-entry
# cable connector (cable leaves parallel to the board, not upward).
# 28 x 34 inside fits the board plus the plugged cable whichever edge the socket is on.
BME_IW, BME_IL, BME_IH = 28.0, 34.0, 11.0

def sensor_vent_housing_bme680():
    iw, il, ih, w = BME_IW, BME_IL, BME_IH, 1.8
    m = box(-iw/2 - w, iw/2 + w, -il/2 - w, il/2 + w, 0, ih + w)
    m -= box(-iw/2, iw/2, -il/2, il/2, w, ih + w + 1)                # open top = back against wall
    for i in range(5):                                               # vent slots, both long sides
        y = -il/2 + 5 + i * 6.0
        m -= box(-iw/2 - w - 1, iw/2 + w + 1, y, y + 2.5, w + 2, ih - 1)
    for i in range(4):                                               # vent slots in the closed face (sensor side)
        x = -iw/2 + 6 + i * 6.0
        m -= box(x, x + 2.5, -il/2 + 6, il/2 - 6, -1, w + 1)
    # side cable slots at board level, open to the back so the plugged cable drops in
    m -= box(-8, 8, il/2 - 1, il/2 + w + 1, w + 1.5, ih + w + 1)      # end wall
    m -= box(iw/2 - 1, iw/2 + w + 1, il/2 - 16, il/2 - 2, w + 1.5, ih + w + 1)   # side wall
    ox = iw/2 + w                                                    # wall flanges
    m += box(-ox - 6, -ox + 0.01, -8, 8, ih + w - 2.5, ih + w)
    m += box(ox - 0.01, ox + 6, -8, 8, ih + w - 2.5, ih + w)
    for x in (-iw/2 - w - 3, iw/2 + w + 3):
        m -= cyl_z(3.0, ih + w - 4, ih + w + 1, x, 0)
    return m

parts = {
    "tracker_base": tracker_base(),
    "tracker_yoke": tracker_yoke(),
    "tracker_panel_plate": tracker_panel_plate(),
    "tracker_tilt_ears": tracker_tilt_ears(),
    "pir_wall_bezel": pir_wall_bezel(),
    "climate_fan_heater_bracket": climate_fan_heater_bracket(),
    "heater_backing_disc": heater_backing_disc(),
    "sensor_vent_housing": sensor_vent_housing(),
    "sensor_vent_housing_bme680": sensor_vent_housing_bme680(),
}
meshes = {k: save(v, k) for k, v in parts.items()}

if __name__ == "__main__" and "--check" in sys.argv:
    # Tilt sweep check: plate (axis at its z=0) placed on the yoke's tilt axis.
    yoke = parts["tracker_yoke"]
    tab_x = -A - ARM_T                                   # tab top face (outer face of arm)
    body_top = tab_x + (22.7 - SERVO_TAB_UNDER - SERVO_TAB_T)  # MG90S body height 22.7
    servo_tilt = box(tab_x - SERVO_TAB_UNDER, body_top, SY0, SY1, AXIS_Z - SERVO_W/2, AXIS_Z + SERVO_W/2)
    servo_tilt += cyl_x(5.0, body_top, HORN_FACE_X - HORN_DEPTH - 0.2, 0, AXIS_Z)   # spline under the horn
    # Below the yoke: pan base + pan servo + the roof plane the base screws to (yoke frame).
    base_z0 = HORN_DEPTH - SERVO_HORN_FACE - 3.0          # base bottom = roof surface
    below = parts["tracker_base"].translate([0, 0, base_z0])
    below += box(-SERVO_W/2, SERVO_W/2, SY0, SY1, base_z0 + 3.0, base_z0 + 3.0 + 22.7)   # pan servo body
    below += box(-300, 300, -300, 300, base_z0 - 5, base_z0)                            # roof
    ok = []
    for ang in range(-75, 80, 5):
        p = tracker_panel_plate(with_ears=True).rotate([ang, 0, 0]).translate([0, 0, AXIS_Z])
        a, b, c = (p ^ yoke).volume(), (p ^ servo_tilt).volume(), (p ^ below).volume()
        if a == b == c == 0: ok.append(ang)
        print(f"tilt {ang:+4d} deg  plate/yoke {a:7.2f}  plate/servo {b:7.2f}  plate/base+roof {c:8.2f} mm3")
    print(f"collision-free tilt (5 deg steps): {min(ok)} to {max(ok)} deg from level" if ok else "no free angle")

# =============== assemblies: everything put together as intended (python3 make_parts.py stl --assembly) ===============
# Writes assembly/*.glb (colour, opens in Windows 3D Viewer / any glTF viewer) and preview PNGs.
# Bought parts (servos, panel, fan, heater, sensors) are simple stand-in blocks, sized from the datasheets
# and Jacob's measurements; they are for looking at, not for printing.
if __name__ == "__main__" and "--assembly" in sys.argv:
    ADIR = os.path.join(os.path.dirname(os.path.abspath(OUT)), "assembly")
    os.makedirs(ADIR, exist_ok=True)
    COL = {"print": [70, 130, 200, 255], "petg": [60, 170, 150, 255], "servo": [40, 40, 45, 255],
           "panel": [25, 35, 90, 255], "ldr": [230, 120, 40, 255], "fan": [30, 30, 30, 255],
           "heater": [210, 110, 30, 255], "pcb": [30, 120, 60, 255], "metal": [170, 170, 170, 255],
           "roof": [150, 110, 80, 255], "wall": [200, 190, 170, 255], "header": [20, 20, 20, 255]}

    def tm(m):
        mesh = m.to_mesh()
        return trimesh.Trimesh(vertices=np.asarray(mesh.vert_properties)[:, :3], faces=np.asarray(mesh.tri_verts))

    ALL = []
    def scene(items, name, views, hide=()):
        ALL.append((name, items))
        sc = trimesh.Scene()
        for i, (m, c, label) in enumerate(items):
            t = tm(m); t.visual.face_colors = COL[c]
            sc.add_geometry(t, node_name=f"{i:02d}_{label}", geom_name=f"{i:02d}_{label}")
        sc.export(os.path.join(ADIR, name + ".glb"))
        import matplotlib; matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from mpl_toolkits.mplot3d.art3d import Poly3DCollection
        fig = plt.figure(figsize=(5.5 * len(views), 5.5))
        allv = np.vstack([tm(m).vertices for m, _, _ in items])
        mn, mx = allv.min(0), allv.max(0); c0 = (mn + mx) / 2; r = (mx - mn).max() / 2
        light = np.array([0.4, -0.5, 0.77])
        for k, (elev, azim, title) in enumerate(views):
            ax = fig.add_subplot(1, len(views), k + 1, projection="3d")
            tris, cols = [], []                      # one collection, so faces are depth-sorted together
            for m, c, label in items:
                if label in hide: continue
                t = tm(m); base = np.array(COL[c][:3]) / 255
                sh = 0.45 + 0.55 * np.clip(t.face_normals @ light, 0, 1)
                tris.append(t.vertices[t.faces]); cols.append(base * sh[:, None])
            ax.add_collection3d(Poly3DCollection(np.vstack(tris), facecolors=np.vstack(cols), edgecolor="none"))
            ax.set_xlim(c0[0] - r, c0[0] + r); ax.set_ylim(c0[1] - r, c0[1] + r); ax.set_zlim(c0[2] - r, c0[2] + r)
            ax.view_init(elev, azim); ax.set_axis_off(); ax.set_title(title, fontsize=10)
        plt.tight_layout(); plt.savefig(os.path.join(ADIR, name + ".png"), dpi=110); plt.close(fig)
        print("assembly", name)

    # ---- solar tracker (yoke frame: yoke bottom z = 0, tilt axis at AXIS_Z) ----
    base_z0 = HORN_DEPTH - SERVO_HORN_FACE - 3.0
    def servo_body():    # MG90S stand-in in its own frame: shaft at origin pointing +z, body bottom at z=0
        b = box(-SERVO_W/2, SERVO_W/2, SY0, SY1, 0, 22.7)
        b += box(-SERVO_W/2, SERVO_W/2, HOLE_Y[0] - 2.5, HOLE_Y[1] + 2.5, SERVO_TAB_UNDER, SERVO_TAB_UNDER + SERVO_TAB_T)
        b += cyl_z(5.0, 22.7, SERVO_HORN_FACE - HORN_DEPTH)
        return b
    def tracker(tilt):
        it = [(box(-90, 90, -90, 90, base_z0 - 4, base_z0), "roof", "roof"),
              (parts["tracker_base"].translate([0, 0, base_z0]), "print", "tracker_base"),
              (servo_body().translate([0, 0, base_z0 + 3.0]), "servo", "pan_servo"),
              (box(-16, 16, -HORN_W/2, HORN_W/2, 0, HORN_DEPTH), "metal", "pan_horn"),
              (parts["tracker_yoke"], "print", "tracker_yoke")]
        # tilt servo: body outside the left arm, shaft along +x on the tilt axis
        ts = servo_body().rotate([0, 90, 0]).translate([-A - ARM_T - SERVO_TAB_UNDER - SERVO_TAB_T, 0, AXIS_Z])
        it.append((ts, "servo", "tilt_servo"))
        it.append((cyl_x(3.0, A, A + ARM_T + 6, 0, AXIS_Z), "metal", "m3_pivot_bolt"))
        def on_plate(m):
            return m.rotate([tilt, 0, 0]).translate([0, 0, AXIS_Z])
        it.append((on_plate(tracker_panel_plate()), "print", "panel_plate"))
        it.append((on_plate(left_ear()), "print", "left_ear_horn_side"))
        it.append((on_plate(right_ear()), "print", "right_ear_pivot_side"))
        it.append((on_plate(box(-HORN_DEPTH, 0, -HORN_W/2, HORN_W/2, -3, 18).translate([L_EAR[0] + HORN_DEPTH, 0, 0])), "metal", "tilt_horn"))
        top = EAR_GAP + PLATE_T
        it.append((on_plate(box(-PANEL_L/2, PANEL_L/2, -PANEL_W/2, PANEL_W/2, top, top + PANEL_T)), "panel", "solar_panel"))
        for sx in (-1, 1):
            for sy in (-1, 1):
                it.append((on_plate(cyl_z(5.0, top - 1.0, top + 2.5, LDR_CX + sx * 6.5, sy * 6.5)), "ldr", "ldr"))
        return it
    scene(tracker(0), "solar_tracker_level", [(25, -60, "level"), (5, -90, "from the side (tilt axis)"), (60, 30, "from above")])
    scene(tracker(40), "solar_tracker_tilted_40deg", [(20, -60, "tilted 40 deg"), (0, 0, "along the tilt axis")])

    # ---- climate: fan on the inside face, heater on its disc in the groove ----
    fan = box(-FAN_SIZE/2, FAN_SIZE/2, BR_T, BR_T + FAN_T, FAN_Z - FAN_SIZE/2, FAN_Z + FAN_SIZE/2)
    fan -= Manifold.cylinder(FAN_T + 2, 18).rotate([-90, 0, 0]).translate([0, BR_T - 1, FAN_Z])
    fan += Manifold.cylinder(FAN_T, 7).rotate([-90, 0, 0]).translate([0, BR_T, FAN_Z])
    heater = Manifold.cylinder(0.4, HEATER_D / 2).rotate([0, 90, 0]).translate([DISC_T / 2, RAIL_Y0 + RAIL_LEN / 2, FAN_Z + 1.0])
    ksd = box(DISC_T / 2 + 0.4, DISC_T / 2 + 4.4, RAIL_Y0 + RAIL_LEN / 2 - 5, RAIL_Y0 + RAIL_LEN / 2 + 5, FAN_Z - 10, FAN_Z - 4)
    climate = [(box(-40, 40, -10, 90, -3, 0), "wall", "floor"),
               (parts["climate_fan_heater_bracket"], "petg", "fan_heater_bracket"),
               (fan, "fan", "fan_40mm"),
               (heater_backing_disc(placed=True), "petg", "heater_backing_disc"),
               (heater, "heater", "heater_film"),
               (ksd, "metal", "ksd9700")]
    scene(climate, "climate_fan_heater", [(20, -55, "fan inside, heater disc in the groove"), (10, 0, "airflow ->")])

    # ---- sensor housings on a wall (open side against the wall) ----
    w = 1.8
    bme = parts["sensor_vent_housing_bme680"]
    board = box(-10, 10, -15.5, 11.5, w, w + 1.6)                    # BME680 breakout (20 x 27) on the vented face
    pins = box(-6, 6, 9.5, 14.5, w + 1.6, w + 1.6 + 6)               # side-entry cable socket
    dupont = box(-5, 5, 14.5, 22, w + 2.5, w + 4.5)                  # flat cable out through the end slot
    sht = parts["sensor_vent_housing"].translate([60, 0, 0])
    shtb = box(-0.8, 0.8, -6, 6, w, w + 10).translate([60, 0, 0])   # SHT40 on its side
    wallz = max(BME_IH, 12.0) + w
    sensors = [(bme, "print", "vent_housing_bme680"), (board, "pcb", "bme680_board"), (pins, "metal", "header"),
               (dupont, "header", "dupont_plugs"), (sht, "print", "vent_housing_sht40"), (shtb, "pcb", "sht40_board"),
               (box(-40, 100, -40, 40, wallz, wallz + 3), "wall", "wall")]
    scene(sensors, "sensor_housings", [(-35, -60, "front (vented) face, toward the room"), (45, -60, "inside (wall side)")],
          hide=("wall",))

    # everything in one file, side by side: tracker | climate | sensors
    sc = trimesh.Scene()
    for (name, items), dx in zip([a for a in ALL if a[0] != "solar_tracker_tilted_40deg"], (0, 200, 330)):
        for i, (m, c, label) in enumerate(items):
            t = tm(m.translate([dx, 0, 0])); t.visual.face_colors = COL[c]
            sc.add_geometry(t, node_name=f"{name}/{i:02d}_{label}", geom_name=f"{name}/{i:02d}_{label}")
    sc.export(os.path.join(ADIR, "everything.glb"))
    print("assembly everything")
