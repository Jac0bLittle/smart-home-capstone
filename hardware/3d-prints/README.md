# 3D-printed parts

Nine parts, all generated from one parametric script (`src/make_parts.py`). Change a number at the top of the script and re-run it to regenerate the STLs:

```bash
pip install manifold3d trimesh
python3 src/make_parts.py stl            # writes stl/*.stl
python3 src/make_parts.py stl --check    # also runs the tracker tilt-sweep collision check
python3 src/make_parts.py stl --assembly # also writes assembly/*.glb + PNG previews (everything put together)
```

The script needs `manifold3d` 3.x (`pip install "manifold3d<4"`); version 4 renamed `set_circular_segments`.

## Assembly views

`assembly/everything.glb` shows all parts put together as intended: the tracker, the climate fan + heater and both
sensor housings. It opens in Windows 3D Viewer or any glTF viewer. Each assembly also has its own `.glb` and a `.png`.
Bought parts (servos, panel, fan, heater, sensor boards) are plain stand-in blocks, there only to show placement.

All dimensions are in mm. Total print volume is about 90 cm³ (~115 g of filament).

| Part | What it does | Material | Print orientation / supports |
|---|---|---|---|
| `tracker_base.stl` | Holds the pan (azimuth) MG90S upright; screws to the roof or mast | PLA | Flat on bed, no supports |
| `tracker_yoke.stl` | Sits on the pan servo horn; left arm carries the tilt MG90S, right arm is the M3 pivot | PLA | Base flat on bed, no supports (servo window bridges 23 mm) |
| `tracker_panel_plate.stl` | Tray for the 136.5 × 109.5 mm (5 3/8 × 4 5/16 in) panel, plus the 4-LDR seat with a cross-shaped shade divider. 179 × 116 mm, so it needs a bed of at least 180 mm | PLA | Flat on bed, no supports |
| `tracker_tilt_ears.stl` | Two ears that bolt under the plate: left one takes the tilt servo's single-arm horn, right one the M3 pivot | PLA | As exported (outer face down), no supports |
| `pir_wall_bezel.stl` | Mounts an HC-SR501 behind a 24 mm hole in a wall; dome pokes through | PLA | Flat on bed (countersunk face down), no supports |
| `climate_fan_heater_bracket.stl` | Holds the 40 mm fan on its **inside** face (the side with the rail); the heater disc stands edge-on in the groove in front of it so air washes both sides | **PETG** (sits next to the heater; KSD9700 opens at 50 °C, PLA softens near 55 °C) | Foot flat on bed, no supports |
| `heater_backing_disc.stl` | Rigid D-shaped backing (round top, square bottom, 63 mm wide) for the 2 3/8 in (60.3 mm) adhesive film heater. A 46 mm key along the bottom fills the bracket groove so it stands without rocking; a 0.4 mm ring marks where the heater goes | **PETG** | Flat on bed, no supports |
| `sensor_vent_housing.stl` | Slotted cradle for the SHT40 (inner 26 × 32 × 12 mm; the board stands on its side), screwed to a wall with its open side against the wall | PLA | Open side **down** on the bed, no supports |
| `sensor_vent_housing_bme680.stl` | Cradle for the BME680 (board ~20 × 27 mm, side-entry cable socket; inner 28 × 34 × 11 mm): the board lies flat on the vented front face and the cable leaves through a slot at board level in the end or side wall, open to the back so the plugged cable drops in | PLA | Open side **down** on the bed, no supports |

Suggested slicer settings: 0.2 mm layers, 3 walls, 25–40 % infill (tracker parts 40 %).

![tracker parts](preview/tracker_parts.png)
![sensor and climate parts](preview/sensor_climate_parts.png)

## Hardware

| Where | Fasteners |
|---|---|
| Pan servo → base | 2 × M2 self-tapping (in the servo bag) |
| Base → roof/mast | 4 × M3 or #4 wood screws |
| Pan horn → yoke underside | Double-arm horn in the pocket, 2 × M2 self-tapping through the horn's outer holes; horn screw goes in through the 6 mm hole in the yoke |
| Tilt servo → yoke left arm | 2 × M2 self-tapping; servo body outside the arm, shaft pointing inward |
| Single-arm horn → left ear | Horn in the slot, 2 × M2 self-tapping; horn screw through the 6 mm hole |
| Ears → plate | 4 × M3 × 8 socket or pan head from the top + 4 M3 nuts (hex traps in the ear feet). Heads sit in 3.4 mm counterbores, below the panel |
| Pivot (right arm ↔ right ear) | 1 × M3 × 12 + nyloc nut + 2 washers |
| Panel → plate | Double-sided foam tape (rim keeps it located) |
| LDRs | Leads through the 1.1 mm holes, heads in the 5 mm seats, solder underneath, dab of hot glue |
| PIR → bezel | 2 × M2 × 6 self-tapping; bezel → wall 4 × #4 countersunk wood screws |
| Fan → bracket | Fan on the inside face, 4 × M3 × 16 + nuts; bracket → floor 2 × #4 wood screws |
| Heater | Film heater stuck to `heater_backing_disc` (leads up through the top notch); disc key in the 2.4 mm groove; KSD9700 taped/epoxied to the heater, lower half |
| Sensor housing → wall | 2 × #4 wood screws |

Steel M3 screws (8, 12, 16 mm), M3 nuts/nylocs/washers and #4 wood screws are not on the electronics order: get them from the lab or with the house materials.

## Tracker ears: which way they face

Both ears hang **under** the plate with their round end (the hole) down toward the yoke and their flat foot bolted
to the plate's underside. Each foot points **inward**, toward the middle of the plate. The **left** ear (the one with
the rectangular horn slot) goes on the tilt-servo side: its slot faces **outward**, toward the servo, and the
servo's single-arm horn sits in it. The **right** ear (plain round hole) goes on the pivot side, on the M3 bolt.
See `assembly/solar_tracker_level.png`.

## Tracker geometry and limits

- Tilt axis is 29 mm above the yoke's underside and 26 mm below the plate's underside. The check in `make_parts.py --check` sweeps the plate (with ears, at the Dec 17 panel size) from −75° to +75° against the yoke, a model of the tilt servo, the pan base, the pan servo and the roof: **no contact anywhere in that range.** Keep the firmware tilt limit at about ±65° from level for margin.
- The bigger panel makes the moving part heavier (plate about 95 cm³ of plastic). MG90S torque is about 2 kg·cm; print the plate at 25 % infill if the tilt servo struggles.
- The LDR quad sits 75 mm from the tilt axis at the +x end of the plate, outside the panel's shadow. The divider walls are 22 mm tall: Weissbach & Aunkst found a "blinder" raised the left/right difference from 0.9 % to 7.9 % at 10° off-sun.
- Wire paths: pan servo wire exits through the slot in the base; panel leads go through the 12 × 8 mm hole in the plate centre.

## Fit results (Dec 17 2026 prints)

| Part | Result | Change |
|---|---|---|
| tracker_base | Perfect fit | none |
| tracker_yoke | Perfect fit | none |
| tracker_panel_plate | Panel is 136.5 × 109.5 mm, not 110 × 60; ear screw heads stuck up into the panel; LDR holes slightly small | Resized to the panel; plate 3 → 5 mm with 6.8 × 3.4 mm counterbores; LDR lead holes 1.1 → 1.4 mm, head seats 5.4 → 5.9 mm |
| tracker_tilt_ears | Orientation unclear | Explained above; no change |
| pir_wall_bezel | Perfect fit | none |
| climate_fan_heater_bracket | Fan mounted inside hit the groove; heater too flimsy to stand | Fan goes inside (rail moved out 13 mm, fan centre raised); new `heater_backing_disc` |
| sensor_vent_housing | Pre-soldered BME680 does not fit; SHT40 fits on its side | Kept for the SHT40; new `sensor_vent_housing_bme680` |

Panel thickness measured at about 2-3 mm; `PANEL_T` is 2.5 mm, so the rim is 2 mm tall.

## Fit to check on the first print

The servo numbers are typical MG90S datasheet values (body 22.8 × 12.4 mm, tab underside 15.9 mm from the bottom, tab holes 27.8 mm apart, horn face 29.5 mm from the bottom). **Print `tracker_base` first and test the servo fit** before printing the rest. If it's tight or loose, change `CLR` or the `SERVO_*` values and regenerate. If the tilt horn sits deeper or shallower than modelled, shim the right-hand pivot with an extra washer.

## Sources considered

- OYINDAMOLA5 Edge-AI Dual-Axis Solar Tracker `Pan_Tilt_Bracket.stl` (CC BY 4.0): rejected; it's a 120-triangle block model sized for MG996R servos with no servo pockets or holes.
- Hackster "Pan & Tilt Assembly for MG90S Servos" (TheSmallWonder): a good off-the-shelf pan/tilt head if you prefer it, but no license is posted and it has no panel plate or LDR divider.
- Shade divider: R. Weissbach and I. Aunkst, "A microcontroller based solar panel tracking system," ASEE 2007 (research/references.md [19]).

## Viewing the assembly in a browser

`assembly/everything_viewer.html` is one self-contained file (three.js and the model are inlined): double-click it to open in any browser, no install or internet needed. Drag to orbit, scroll to zoom, use the buttons to jump to each assembly, and click a part to see its name. Rebuild it after changing `everything.glb` with `python3 src/make_viewer_html.py` (bundle steps are in that script).
