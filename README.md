# Mesh Tutor

A Blender add-on that teaches mesh modeling step by step, inside Blender. It is a
course of ready-made lessons, from finding your way around the viewport to complete
small models. Everything runs offline: no account, no internet, no AI.

## Use it

1. In the 3D viewport press `N` and open the **Mesh Tutor** tab.
2. Click **Start** on the next lesson, or pick any lesson from the list. Each lesson
   opens in its own practice scene, so your other work is never in the way.
3. Read the step, do it in the viewport, and click **Done, Next**.

During a lesson the tutor helps in the viewport itself:

- **Step card** at the top: the current step and what to do.
- **Keys** at the bottom right: the keys to press, lighting up as you press them.
  Values to type, such as `1.2`, are shown in blue.
- **Labels** above the object the step is about, such as "Click my top face".

The sidebar adds, for each step:

- **What it should look like**: a picture of the result.
- **Where to find it**: the menu path, such as *Object > Transform > Scale*, and a
  **Show Me** button that opens that menu or Properties tab for you.
- A tick once the panel can see you have done the step, and a **Switch to Edit Mode**
  button if you are in the wrong mode.

The viewport help can be turned off with the buttons at the bottom of the panel or in
*Preferences > Add-ons > Mesh Tutor*. Lighting up keys works by watching key presses;
Blender's autosave waits while it is on during a lesson, so turn off **Light Up Keys**
there if that matters to you.

Finished lessons are ticked in the course list. Progress is kept in your Blender
preferences, so it carries over between files; you can reset it in the same place.

## The course

| # | Lesson | Teaches |
|---|---|---|
| 1 | Getting around | Orbit, zoom, pan, preset views, select, move/rotate/scale, add/delete |
| 2 | Edit Mode basics | Vertices, edges, faces; extrude, inset, loop cut, bevel |
| 3 | Simple wooden table | Scaling primitives, applying scale, Mirror modifier, bevel |
| 4 | Low-poly coffee mug | Inset and extrude to hollow, loop cuts, bridge edge loops, subdivision |
| 5 | Low-poly tree | Taper with extrude and scale, proportional editing, flat shading |
| 6 | Sword from a flat outline | Turning a 2D shape into 3D with the Solidify modifier |
| 7 | Character 1: Set up, shoe and leg | View Transform, reference pictures, a shoe from a cube, a five-sided leg |
| 8 | Character 2: Shorts and torso | Mirror with clipping, deleting faces, Bridge Edge Loops, extruding a torso and collar |
| 9 | Character 3: Arm, hand and neck | A bell-sleeved arm, a mitten hand with Merge at Center, a three-sided neck |
| 10 | Character 4: Face | A face from a plane, cut with the Knife, given depth in the side view |
| 11 | Character 5: Hair | A hair cap, bangs and spikes with Extrude and Merge; mirroring the remaining parts |
| 12 | Character 6: Colour with a texture | One palette texture, UVs with Project from View, flat colours |
| 13 | Character 7: Rig it | Rigify Basic Human, Generate Rig, automatic weights, posing |

Lessons 7 to 13 make one PS1-style character, a separate object per body part, as in
Crashsune Academy's low-poly character series. Each carries on from the one before; if
you start one on its own it loads the model as the previous lesson left it.

## Write a lesson

A lesson is a JSON file in `mesh_tutor/lessons/`. Files are taught in filename order,
so name it with a number, such as `07_chair.json`. Copy an existing lesson for the
shape; the fields are described at the top of `mesh_tutor/lessons.py`. Besides the
text, a step can have:

| Field | What it does |
|---|---|
| `where` | Where the command is in Blender's menus, shown in the sidebar |
| `open` | What **Show Me** opens: `{"menu": "VIEW3D_MT_mesh_add"}` or `{"properties": "MODIFIER"}` |
| `point_at` | A label above an object: `{"object": "Cube", "text": "Click me"}` |
| `check` | When the panel ticks the step (below) |
| `action` | A button that does a fiddly part for the learner: `add_references` or `use_palette` |

A lesson's `start` is `cube`, `empty`, or `after:<lesson file>` to carry on from that
lesson; `"references": true` adds the reference pictures.

| `check` key | Ticks when |
|---|---|
| `mode` | the learner is in `OBJECT`, `EDIT` or `SCULPT` mode |
| `select_mode` | Edit Mode select mode is `VERTEX`, `EDGE` or `FACE` |
| `object` | a mesh with this name exists (`Cube` also matches `Cube.001`) |
| `count` | with `object`: at least this many exist |
| `no_object` | no mesh has this name |
| `modifier` | some mesh has a modifier of this type, such as `MIRROR` or `SUBSURF` |
| `materials` | some mesh has at least this many materials |
| `rig` | an armature with this name exists, such as `metarig` |
| `references` | the reference pictures are in the scene |
| `view_transform` | Color Management's View Transform, such as `Standard` |

Then script the lesson's steps in `RECIPES` in `tools/make_pictures.py` and run it
(it needs a display, not `-b`):

```bash
blender --factory-startup --python tools/make_pictures.py -- 07_chair.json
```

It does every step in Blender, checks each step's `check` passes, and saves a
picture of the result to `mesh_tutor/pictures/`. For the character lessons it also
saves each lesson's model to `mesh_tutor/checkpoints/`. The character itself is in
`tools/character.py`; `tools/make_references.py` renders its reference pictures and
`tools/make_palette.py` paints `mesh_tutor/palette.png`. Run the tests afterwards; they fail
if a step has no picture, an unknown key or a menu that does not exist.

## Build and install

Requires Blender 4.2 or newer.

```bash
blender --command extension build --source-dir mesh_tutor --output-dir dist
blender --command extension install-file -r user_default -e dist/mesh_tutor-0.6.0.zip
```

Or drag the zip from `dist/` into a Blender window.

## Tests

```bash
blender -b --factory-startup --python tests/test_addon.py      # lessons, checks, progress
blender --python tests/ui_shot.py                              # screenshots the panel
blender --factory-startup --python tools/make_pictures.py      # does every lesson step
```

## Layout

| File | What it does |
|---|---|
| `mesh_tutor/lessons/` | The lessons |
| `mesh_tutor/lessons.py` | Reads and validates lesson files |
| `mesh_tutor/pictures/` | The step pictures, made by `tools/make_pictures.py` |
| `mesh_tutor/references/`, `palette.png`, `checkpoints/` | Reference pictures, texture and saved models for the character lessons |
| `mesh_tutor/checks.py` | Tests the scene against a step's check |
| `mesh_tutor/overlay.py` | The step card, keys and labels drawn in the viewport |
| `mesh_tutor/pictures.py` | Loads the step pictures for the panel |
| `mesh_tutor/props.py` | The running lesson, stored on the scene |
| `mesh_tutor/ops.py` | Buttons: start, next/back, jump, switch mode, Show Me, leave; the key watcher |
| `mesh_tutor/ui.py` | The sidebar panel |
