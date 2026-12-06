# Mesh Tutor

A Blender add-on that turns a reference picture into a step-by-step modeling lesson.
You pick a picture, Claude looks at it and writes a lesson split into phases and
steps, and a sidebar panel walks you through it while you model.

## Use it

In the 3D viewport press `N` and open the **Mesh Tutor** tab. Choose a picture and
your level, then get a lesson in one of three ways:

| Way | Cost | How |
|---|---|---|
| AI chatbot | Free | **Copy Prompt**, paste it into any chatbot that accepts pictures (such as the free plan at claude.ai) with your picture attached, copy the whole answer, click **Paste Lesson** |
| Ready-made lessons | Free, offline | Pick one (mug, sword, table, tree) and click **Start Lesson**. No picture needed |
| API key | Paid per lesson | Click **Create Lesson**. One click, no copying |

Then read the step, do it, and click **Done, Next**.

The picture is also placed in the scene facing the front view (`Numpad 1`), and the
lesson is saved inside the `.blend` file, so you can close Blender and carry on later.

## Setup

- Blender 4.2 or newer. That is all the free ways need.
- Optional, for one-click lessons: an Anthropic API key from
  <https://platform.claude.com>, pasted into *Preferences > Add-ons > Mesh Tutor*.
  Each lesson is one paid API request. If the field is empty, the `ANTHROPIC_API_KEY`
  environment variable is used. *Preferences > System > Network > Allow Online Access*
  must be on.

## Add a ready-made lesson

Drop a `.json` file into `mesh_tutor/lessons/` in the same shape as the others, and
rebuild. A lesson a chatbot gave you works too: save its answer as a `.json` file.

## Build and install

```bash
blender --command extension build --source-dir mesh_tutor --output-dir dist
blender --command extension install-file -r user_default -e dist/mesh_tutor-0.2.0.zip
```

Or drag the zip from `dist/` into a Blender window.

## Tests

```bash
blender -b --factory-startup --python tests/test_addon.py   # logic, with the API faked
blender --python tests/ui_shot.py                           # screenshots the panel
```

## Layout

| File | What it does |
|---|---|
| `mesh_tutor/ai.py` | The prompt, the lesson schema, the Claude API call, and reading pasted answers |
| `mesh_tutor/props.py` | Lesson data stored on the scene |
| `mesh_tutor/ops.py` | Buttons: create, copy prompt, paste, library, next/back, switch mode |
| `mesh_tutor/ui.py` | The sidebar panel |
| `mesh_tutor/lessons/` | The ready-made lessons |
