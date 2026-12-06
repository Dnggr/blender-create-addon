# Mesh Tutor

A Blender add-on that teaches mesh modeling step by step, inside Blender. It is a
course of ready-made lessons, from finding your way around the viewport to complete
small models. Everything runs offline: no account, no internet, no AI.

## Use it

1. In the 3D viewport press `N` and open the **Mesh Tutor** tab.
2. Click **Start** on the next lesson, or pick any lesson from the list.
3. Read the step, do it in the viewport, and click **Done, Next**.

While you work, the panel watches the scene. When it can see you have done a step
(for example, a cylinder now exists, or you are in Edit Mode with face select on), it
shows a tick. Steps it cannot check are up to you. A **Switch to Edit Mode** button
appears if you are in the wrong mode, and **Lesson outline** lets you jump to any step.

Finished lessons are ticked in the course list. Progress is kept in your Blender
preferences, so it carries over between files; you can reset it in
*Preferences > Add-ons > Mesh Tutor*.

## The course

| # | Lesson | Teaches |
|---|---|---|
| 1 | Getting around | Orbit, zoom, pan, preset views, select, move/rotate/scale, add/delete |
| 2 | Edit Mode basics | Vertices, edges, faces; extrude, inset, loop cut, bevel |
| 3 | Simple wooden table | Scaling primitives, applying scale, Mirror modifier, bevel |
| 4 | Low-poly coffee mug | Inset and extrude to hollow, loop cuts, bridge edge loops, subdivision |
| 5 | Low-poly tree | Taper with extrude and scale, proportional editing, flat shading |
| 6 | Sword from a flat outline | Turning a 2D shape into 3D with the Solidify modifier |

## Write a lesson

A lesson is a JSON file in `mesh_tutor/lessons/`. Files are taught in filename order,
so name it with a number, such as `07_chair.json`. Copy an existing lesson for the
shape. A step can have a `check` that the panel tests against the scene:

| Key | Ticks when |
|---|---|
| `mode` | the learner is in `OBJECT`, `EDIT` or `SCULPT` mode |
| `select_mode` | Edit Mode select mode is `VERTEX`, `EDGE` or `FACE` |
| `object` | a mesh with this name exists (`Cylinder` also matches `Cylinder.001`) |
| `no_object` | no mesh has exactly this name |
| `modifier` | some mesh has a modifier of this type, such as `MIRROR` or `SUBSURF` |

Run the tests after adding a lesson; they load every file and reject unknown keys.

## Build and install

Requires Blender 4.2 or newer.

```bash
blender --command extension build --source-dir mesh_tutor --output-dir dist
blender --command extension install-file -r user_default -e dist/mesh_tutor-0.3.0.zip
```

Or drag the zip from `dist/` into a Blender window.

## Tests

```bash
blender -b --factory-startup --python tests/test_addon.py   # lessons, checks, progress
blender --python tests/ui_shot.py                           # screenshots the panel
```

## Layout

| File | What it does |
|---|---|
| `mesh_tutor/lessons/` | The lessons |
| `mesh_tutor/lessons.py` | Reads and validates lesson files |
| `mesh_tutor/checks.py` | Tests the scene against a step's check |
| `mesh_tutor/props.py` | The running lesson, stored on the scene |
| `mesh_tutor/ops.py` | Buttons: start, next/back, jump, switch mode, leave, reset |
| `mesh_tutor/ui.py` | The sidebar panel |
