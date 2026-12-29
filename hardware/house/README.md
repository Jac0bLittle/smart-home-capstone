# House concept model

> The current house design is Jacob Pickett's 3D-printed 10 × 10 × 10 in model: see [`fit-test-1/`](fit-test-1). The concept below is the earlier layout.

Gage Boggess's preliminary 3D layout of the scale-model house, in OpenSCAD (`Smart_House_Concept.scad`).

> **Preliminary concept only.** The dimensions are illustrative, not measured. Don't build from this file. The roof supports, drawer rails, real component positions, cable holes and fasteners still have to be set from measurements of the built house.

![House concept model](preview/house_concept_views.png)

## What it shows

- **Base and service bay:** a 100 mm under-floor bay with a sliding tray that pulls out the front. It holds the four node breakouts and the power supply.
- **Walls:** 300 mm walls in 6 mm sheet. The front wall is left out so you can see inside.
- **Roof:** a clear gable roof (3 mm) with a 140 mm rise and a ridge beam. The sun tracker and the fixed reference panel sit on the ridge.
- **Equipment placeholders:** the climate fan and heater block, the PIR and sensor housings on the back wall, and the LED strip along the front eave. These are blocks for layout only, not checked interfaces.

The example footprint is 900 × 600 mm, close to the 2019 model's 2 ft × 3 ft.

## Using it

Open `Smart_House_Concept.scad` in [OpenSCAD](https://openscad.org/). Press F5 to preview and F6 to render. Change the values at the top of the file to match the measured house:

| Variable | Meaning | Example value (mm) |
|---|---|---|
| `L`, `W` | House length and width | 900, 600 |
| `H` | Wall height above the floor | 300 |
| `bay` | Height of the under-floor service bay | 100 |
| `rise` | Roof rise from eave to ridge | 140 |
| `t`, `roof_t` | Wall and roof sheet thickness | 6, 3 |
| `open_drawer` | How far the tray is drawn out in the view | 160 |
| `show_roof`, `show_equipment` | Turn the roof or the equipment blocks on and off | true |

To redraw the preview from the command line:

```bash
openscad -o preview/front.png --imgsize=2400,1600 --viewall --autocenter \
  --camera=0,0,0,62,0,330,0 Smart_House_Concept.scad
```

The 3D-printed parts that mount in the house (tracker, PIR bezel, fan/heater bracket, sensor housing) are in [`../3d-prints`](../3d-prints).
