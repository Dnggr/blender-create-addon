# Run from mesh_tutor/lessons:  PYTHONPATH=../../tools/lesson_writer python3 ../../tools/lesson_writer/character_lessons.py
"""Writes lessons 07-13: a PS1-style low-poly character, part by part, following the
Crashsune Academy workflow (references, separate parts, mirror, knife, project from view, Rigify)."""
from common import *

RENDER = {"properties": "RENDER"}
DATA = {"properties": "DATA"}
IMAGE_ADD = {"menu": "VIEW3D_MT_image_add"}
ARMATURE_ADD = {"menu": "VIEW3D_MT_armature_add"}
UV = {"menu": "VIEW3D_MT_uv_map"}
MERGE = {"menu": "VIEW3D_MT_edit_mesh_merge"}
W_ADD = "Add > Mesh (3D Viewport header, in Object Mode)"
W_RENAME = "Double-click the name in the Outliner (top right), or F2 in the viewport"
W_KNIFE = "The Knife tool in the left toolbar, or K"
W_MERGE = "Mesh > Merge > At Center (3D Viewport header, in Edit Mode)"
W_BRIDGE = "Edge > Bridge Edge Loops (3D Viewport header, in Edit Mode)"
W_UV = "UV > Project from View (3D Viewport header, in Edit Mode)"
W_XRAY = "Toggle X-Ray: the button with two overlapping squares, top right of the viewport"
W_VIEWS = "View > Viewpoint (3D Viewport header), or the axis gizmo at the top right"

ARM_AT = (0.31, 0.0, 0.98)


def add_part(name, what, keys, extra="", primitive="Cube", check_name=None, at=(0, 0, 0)):
    return step(f"Add the {name.lower()}",
                f"In Object Mode press Shift+A and choose Mesh > {primitive}{extra}. Then press F2, type {name} and press "
                f"Enter, so you can find it again. {what}",
                "Every body part is its own object in this style. Simple separate pieces are quick to shape and easy to fix.",
                f"Add {primitive}", ["Shift+A", "F2"] + keys, "OBJECT", W_ADD + "; rename: " + W_RENAME, open=ADD,
                check={"object": check_name or name})


def cut_delete_mirror(what, check=None):
    return step("Cut, delete half, mirror",
                f"Same as before: Ctrl+R across the middle of {what} and right-click to keep it centred. Press 3, box-select "
                "every face left of the middle (X-ray on), X > Faces. Then Modifiers tab > Add Modifier > Generate > Mirror, "
                "with Clipping on.",
                "Model one half, get the other free. Each mirrored part is perfectly symmetrical.",
                "Loop Cut, Delete, Mirror", ["Ctrl+R", "Right Click", "3", "X"], "EDIT", W_LOOP + "; " + W_MIRROR,
                open=MODS, check=check or {"mode": "EDIT"})


lessons = {}

# --- 07 -----------------------------------------------------------------------------------
lessons["07_character_setup.json"] = {
    "title": "Character 1: Set up, shoe and leg",
    "summary": "Start a PS1-style low-poly character: colour settings, front and side reference pictures, then a shoe "
               "from a cube and a leg from a five-sided cylinder.",
    "estimated_minutes": 25, "start": "cube",
    "phases": [
        {"title": "Set up the scene", "goal": "Settings for flat colours, and reference pictures to model over.", "steps": [
            step("Colour settings",
                 "In the Properties editor open the Render tab (camera back icon). Set Render Engine to EEVEE. Open Color "
                 "Management and set View Transform to Standard.",
                 "AgX, the default, is made for photo-real renders and washes colours out. Standard shows your texture's "
                 "colours exactly, as a game engine does.",
                 "Color Management", [], "OBJECT", "Properties editor > Render tab > Color Management > View Transform",
                 open=RENDER, check={"view_transform": "Standard"}),
            step("Delete the cube",
                 "Click the cube and press X, then Delete.",
                 "A clean scene. Each part you make gets its own new object.",
                 "Delete", ["X"], "OBJECT", "Object > Delete (3D Viewport header)", label="X > Delete", obj="Cube",
                 check={"no_object": "Cube"}),
            dict(step("Add the reference pictures",
                      "Click Add the Reference Pictures below. It does what you would do by hand with Shift+A > Image > "
                      "Reference: the front and side drawings, turned to face the front and side views, life size, feet on "
                      "the ground, at 0.5 Opacity. Press Numpad 1 and Numpad 3 to see each one.",
                      "You model by lining the mesh up with a drawing. Two views, front and side, give you every point's place.",
                      "Image > Reference", ["Numpad 1", "Numpad 3"], "OBJECT", "Add > Image > Reference (3D Viewport header)",
                      tip="Reference pictures only show in the straight front and side views, so they never get in the way when you orbit.",
                      open=IMAGE_ADD, check={"references": "yes"}), action="add_references"),
            step("Save, and keep saving",
                 "Press Ctrl+S, pick a folder and name the file low_poly_character. From now on press Ctrl+S often.",
                 "Blender can crash and undo has a limit. File > Save Incremental (Ctrl+Alt+S) also keeps numbered copies "
                 "you can go back to.",
                 "Save", ["Ctrl+S"], "OBJECT", "File > Save (top menu)"),
        ]},
        {"title": "The shoe", "goal": "A cube, lined up with the shoe in both views, with two loop cuts for the sole and toe.", "steps": [
            add_part("Shoe", "", [], check_name="Shoe"),
            step("Scale it down and see through",
                 "Press Tab for Edit Mode, S, type 0.1 and press Enter. Press Numpad 1 for the front view and Alt+Z for X-ray, "
                 "so you see the drawing through the cube.",
                 "Edit Mode keeps the object's origin in the middle of the world, which the Mirror modifier will use later.",
                 "Scale", ["Tab", "S", "0.1", "Numpad 1", "Alt+Z"], "EDIT", W_SCALE + "; " + W_XRAY,
                 label="Tab, S 0.1", obj="Shoe", check=EDIT),
            step("Line it up from the front",
                 "Press 1 for vertex select. Box-select the right-hand column of vertices and press G X to slide it onto the "
                 "shoe's outer edge; do the left column too. Box-select the top row, G Z, onto the top of the shoe; the "
                 "bottom row goes onto the ground.",
                 "Box select catches the vertices hidden behind as well. Locking to an axis (G then X) keeps the other "
                 "directions exactly where they were.",
                 "Move", ["1", "Left Click drag", "G", "X", "G", "Z"], "EDIT", W_MOVE, obj="Shoe", label="Match the red shoe",
                 at=(0.135, -0.1, 0.15), check=EDIT_VERT),
            step("Line it up from the side",
                 "Press Numpad 3 for the side view. Box-select the front column, G Y, to the toe; the back column to the heel.",
                 "The front view gave you width and height. The side view gives you length.",
                 "Move", ["Numpad 3", "G", "Y"], "EDIT", W_MOVE + "; " + W_VIEWS, obj="Shoe", label="Toe and heel",
                 at=(0.135, -0.17, 0.15), check=EDIT_VERT),
            step("Cut the sole",
                 "Press Ctrl+R and hover over a side edge that runs up and down, until a yellow loop goes around the shoe. "
                 "Click, then drag it down to the sole line and click.",
                 "A loop cut adds a ring of edges, so you have vertices where the shape needs to change.",
                 "Loop Cut", ["Ctrl+R", "Left Click"], "EDIT", W_LOOP, open=EDGES, obj="Shoe", label="Ctrl+R",
                 at=(0.195, -0.17, 0.07), check=EDIT),
            step("Shape the toe",
                 "Ctrl+R again, this time across the shoe's length, and slide it to where the toe starts. Box-select the top "
                 "vertices at the very front and G Z them down so the toe slopes, like the side drawing. Alt+Z to turn X-ray off.",
                 "Two cuts and a few moves are enough. In this style a shoe is a dozen faces.",
                 "Loop Cut, Move", ["Ctrl+R", "G", "Z", "Alt+Z"], "EDIT", W_LOOP, obj="Shoe", label="Slope the toe",
                 at=(0.135, -0.17, 0.085), check=EDIT),
        ]},
        {"title": "The leg", "goal": "A five-sided cylinder with no caps, from ankle to the shorts, bent at the knee.", "steps": [
            add_part("Leg", "In the Adjust Last Operation panel (bottom left) set Vertices to 5 and Cap Fill Type to Nothing.",
                     [], primitive="Cylinder", check_name="Leg"),
            step("Fit it in the front view",
                 "Tab, Numpad 1, Alt+Z. Press 1 for vertex select, box-select the bottom ring and G Z it to the ankle, then "
                 "S X to make it as wide as the ankle. Do the same with the top ring, up a little inside the shorts.",
                 "Top inside the shorts means no gap ever shows between the parts.",
                 "Move, Scale", ["Tab", "Numpad 1", "Alt+Z", "G", "Z", "S", "X"], "EDIT", W_MOVE, obj="Leg",
                 label="Ankle to thigh", at=(0.135, -0.05, 0.62), check=EDIT_VERT),
            step("Fit it in the side view",
                 "Numpad 3. Box-select each ring and S Y to match the leg's depth in the side drawing, G Y to line it up.",
                 "S Y scales only front to back, so the width you set stays.",
                 "Scale", ["Numpad 3", "S", "Y", "G", "Y"], "EDIT", W_SCALE, obj="Leg", label="S Y",
                 at=(0.135, -0.05, 0.4), check=EDIT_VERT),
            step("Add a knee",
                 "Ctrl+R across the leg, slide to the knee and click. Box-select the front vertices of the new ring and G Y a "
                 "little forward. Alt+Z off, Tab back to Object Mode.",
                 "The knee loop gives the leg its shape, and the rig will bend the leg there later.",
                 "Loop Cut", ["Ctrl+R", "G", "Y", "Alt+Z", "Tab"], "EDIT", W_LOOP, open=EDGES, obj="Leg", label="Knee",
                 at=(0.135, -0.06, 0.34)),
        ]},
    ],
}

# --- 08 -----------------------------------------------------------------------------------
lessons["08_character_body.json"] = {
    "title": "Character 2: Shorts and torso",
    "summary": "Shorts from a mirrored cube with holes for the legs, closed with Bridge Edge Loops, then a torso built by "
               "extruding up from the waist, with a collar.",
    "estimated_minutes": 25, "start": "after:07_character_setup.json", "references": True,
    "phases": [
        {"title": "The shorts", "goal": "A mirrored box with a gap between the legs.", "steps": [
            add_part("Shorts", "Tab, S to shrink it, Numpad 1, Alt+Z, and G Z it up to the hips.", ["Tab", "S", "G", "Z"],
                     check_name="Shorts"),
            step("Cut down the middle",
                 "In Edit Mode press Ctrl+R over the top front edge so the yellow line runs down the middle. Click, then "
                 "right-click so it stays exactly centred.",
                 "This is the line the halves mirror across.", "Loop Cut", ["Ctrl+R", "Right Click"], "EDIT", W_LOOP,
                 open=EDGES, obj="Shorts", label="Ctrl+R", at=(0, -0.115, 0.82), check=EDIT),
            step("Delete the left half",
                 "Press 3 for face select. With X-ray on, box-select every face left of the middle, press X and choose Faces.",
                 "You only model one side. The other side will be generated for you.",
                 "Delete Faces", ["3", "Left Click drag", "X"], "EDIT", W_DELETE, open=DELETE, obj="Shorts",
                 check=EDIT_FACE),
            add_mirror(),
            step("Line it up",
                 "Press 1 for vertex select. Box-select the outer vertices and G X them onto the side of the shorts; the bottom "
                 "row G Z onto the hem.",
                 "With the mirror on, every move on the right shows on the left too.",
                 "Move", ["1", "G", "X", "G", "Z"], "EDIT", W_MOVE, obj="Shorts", label="Match the blue shorts",
                 at=(0.2, -0.115, 0.6), check=EDIT_VERT),
            step("Cut for the leg holes",
                 "Alt+A to deselect. Ctrl+R across the shorts and slide it up to the crotch. Ctrl+R again down the front, and "
                 "slide it close to the middle line.",
                 "These two cuts box in the small area between the legs, so you can delete only that.",
                 "Loop Cut", ["Alt+A", "Ctrl+R"], "EDIT", W_LOOP, open=EDGES, obj="Shorts", label="Two cuts",
                 at=(0.035, -0.115, 0.66), check=EDIT),
            step("Open the gap",
                 "Press 3. Click the small face between the legs at the front, Shift-click the one at the back and the one "
                 "underneath, then X > Faces.",
                 "Now each leg has its own hole.", "Delete Faces", ["3", "Shift+Left Click", "X"], "EDIT", W_DELETE,
                 open=DELETE, obj="Shorts", label="Delete between the legs", at=(0.02, -0.115, 0.6), check=EDIT_FACE),
            step("Close the sides of the gap",
                 "Press 2 for edge select. Click the front edge of the hole on the inside of the leg, Shift-click the matching "
                 "back edge, then Ctrl+E > Bridge Edge Loops. Do the same with the top edges of the hole.",
                 "Bridge joins two open edges with new faces. The shorts are closed again, with a gap shaped like legs.",
                 "Bridge Edge Loops", ["2", "Shift+Left Click", "Ctrl+E"], "EDIT", W_BRIDGE, open=EDGES, obj="Shorts",
                 label="Ctrl+E > Bridge", at=(0.035, 0.0, 0.62), check={"mode": "EDIT", "select_mode": "EDGE"}),
        ]},
        {"title": "The torso", "goal": "A cube extruded up from the waist to the shoulders, mirrored, with a collar.", "steps": [
            add_part("Torso", "Tab, S, and G Z it to the waist, just above the shorts' top.", ["Tab", "S", "G", "Z"],
                     check_name="Torso"),
            step("Extrude the chest",
                 "Press 3, click the top face, press E and move up to the chest, then S to widen it like the drawing.",
                 "Extrude grows new faces out of the old ones. That is how the torso climbs up.",
                 "Extrude", ["3", "E", "S"], "EDIT", W_EXTRUDE, open=FACES, obj="Torso", label="E up",
                 at=(0, 0, 0.93), check=EDIT_FACE),
            step("Extrude the shoulders",
                 "E again up to the shoulders, then S to narrow them in.",
                 "Three rings, waist, chest and shoulders, are all this torso needs.",
                 "Extrude", ["E", "S"], "EDIT", W_EXTRUDE, open=FACES, obj="Torso", label="E, S", at=(0, 0, 1.2),
                 check=EDIT_FACE),
            step("Fix the side view",
                 "Numpad 3. Press 1 and box-select each ring's front vertices, G Y onto the chest in the drawing; then the back.",
                 "From the side the chest sticks out more than the back. A few moves give it that shape.",
                 "Move", ["Numpad 3", "1", "G", "Y"], "EDIT", W_MOVE, obj="Torso", label="G Y", at=(0, -0.12, 1.08),
                 check=EDIT_VERT),
            cut_delete_mirror("the torso"),
            step("Open the neck and the bottom",
                 "Ctrl+R down the front near the middle to make a narrow strip. Press 3, click the top face of that strip and "
                 "the bottom face of the torso, X > Faces.",
                 "The neck goes through the top hole. The bottom is hidden in the shorts, so it can go.",
                 "Delete Faces", ["Ctrl+R", "3", "X"], "EDIT", W_DELETE, open=DELETE, obj="Torso", label="Delete the top middle",
                 at=(0.03, 0, 1.2), check=EDIT_FACE),
            step("Extrude a collar",
                 "Press 2, Alt-click the edge around the neck hole to select it all, E Z up a little. Press 1, click the "
                 "front middle vertex of the collar and G Z it down into a V.",
                 "A short collar hides where the neck meets the body. Alt-click selects a whole loop of edges at once.",
                 "Extrude", ["2", "Alt+Left Click", "E", "Z", "1", "G", "Z"], "EDIT", W_EXTRUDE, obj="Torso",
                 label="Collar", at=(0.03, -0.08, 1.23), check=EDIT),
        ]},
    ],
}

# --- 09 -----------------------------------------------------------------------------------
lessons["09_character_arms.json"] = {
    "title": "Character 3: Arm, hand and neck",
    "summary": "A tapered box arm, a mitten hand pinched to a point with Merge at Center, and a three-sided neck.",
    "estimated_minutes": 15, "start": "after:08_character_body.json", "references": True,
    "phases": [
        {"title": "The arm", "goal": "A box angled down like the drawing, with an elbow.", "steps": [
            add_part("Arm", "Tab, S small, Numpad 1, Alt+Z. A to select all, R and turn it to the arm's angle, G onto the arm.",
                     ["Tab", "S", "R", "G"], check_name="Arm"),
            step("Stretch it from shoulder to wrist",
                 "Press 3. Click the end face at the hand and G it down to the wrist; the other end face to the shoulder.",
                 "Moving the end faces keeps the box straight while it gets longer.", "Move", ["3", "G"], "EDIT", W_MOVE,
                 obj="Arm", label="G to the wrist", at=(0.43, 0, 0.8), check=EDIT_FACE),
            step("Add an elbow and taper",
                 "Ctrl+R across the arm at the elbow. Press 1, box-select the wrist end and S to make it thinner. Numpad 3 and "
                 "check the side too.",
                 "The elbow loop lets the arm bend later. A thinner wrist reads as an arm, not a post.",
                 "Loop Cut, Scale", ["Ctrl+R", "1", "S", "Numpad 3"], "EDIT", W_LOOP, open=EDGES, obj="Arm", label="Elbow",
                 at=ARM_AT, check=EDIT),
        ]},
        {"title": "The hand", "goal": "A mitten: a box with its end pinched into a point.", "steps": [
            add_part("Hand", "Tab, S small, R and G it onto the hand at the end of the arm.", ["Tab", "S", "R", "G"],
                     check_name="Hand"),
            step("Extrude the fingers",
                 "Press 3, click the end face and E to pull it out to the fingertips.",
                 "The mitten's fingers are one block. That is the PS1 look.", "Extrude", ["3", "E"], "EDIT", W_EXTRUDE,
                 open=FACES, obj="Hand", label="E", at=(0.5, 0, 0.66), check=EDIT_FACE),
            step("Pinch the tip",
                 "Alt+Z off. Press 1, click the two front vertices at the tip and press M > At Center. Then the two back ones.",
                 "Merge At Center turns two vertices into one in the middle, so the tip narrows to a rounded point.",
                 "Merge", ["Alt+Z", "1", "M"], "EDIT", W_MERGE, open=MERGE, obj="Hand", label="M > At Center",
                 at=(0.5, -0.03, 0.66), check=EDIT_VERT),
        ]},
        {"title": "The neck", "goal": "A three-sided cylinder. You do not need more in this style.", "steps": [
            add_part("Neck", "Set Vertices to 3 and Cap Fill Type to Nothing in the Adjust Last Operation panel. Tab, S small, "
                     "G Z up between the shoulders and the head, Numpad 3 and G Y to centre it.",
                     ["Tab", "S", "G", "Z"], primitive="Cylinder", check_name="Neck"),
            step("Look at it all",
                 "Tab for Object Mode, Alt+Z off, and orbit with the middle mouse button.",
                 "Separate parts that overlap a little: no one sees the joins, and every part stays simple.",
                 "Orbit", ["Tab", "Middle Mouse drag"], "OBJECT", W_VIEWS, check=OBJECT),
        ]},
    ],
}

# --- 10 -----------------------------------------------------------------------------------
lessons["10_character_face.json"] = {
    "title": "Character 4: Face",
    "summary": "A face from a plane: cut it with the Knife to match the drawing, then pull the nose forward in the side view.",
    "estimated_minutes": 20, "start": "after:09_character_arms.json", "references": True,
    "phases": [
        {"title": "A flat face", "goal": "Half a plane, cut with the Knife into the face's shapes, from the front.", "steps": [
            add_part("Face", "Tab, R X 90 to stand it up, Numpad 1, Alt+Z, S and G to cover the face in the drawing.",
                     ["Tab", "R", "X", "90", "S", "G"], primitive="Plane", check_name="Face"),
            step("Cut down the middle",
                 "Ctrl+R over the top edge, click, right-click to keep it centred.", "The face is mirrored like the body.",
                 "Loop Cut", ["Ctrl+R", "Right Click"], "EDIT", W_LOOP, open=EDGES, obj="Face", label="Ctrl+R",
                 at=(0, -0.1, 1.49), check=EDIT),
            step("Half and mirror",
                 "Press 3, click the left face, X > Faces. Add a Mirror modifier with Clipping on.",
                 "From here on you only work on the right half.", "Delete, Mirror", ["3", "X"], "EDIT", W_MIRROR,
                 open=MODS, obj="Face", check={"modifier": "MIRROR", "mode": "EDIT"}),
            step("Corners to the outline",
                 "Press 1. Move the corners with G: top outer to the temple, bottom outer to the jaw, bottom middle to the chin.",
                 "The outline first, then the inside.", "Move", ["1", "G"], "EDIT", W_MOVE, obj="Face",
                 label="Chin, jaw, temple", at=(0.1, -0.1, 1.255), check=EDIT_VERT),
            step("Cut the eyes, nose and mouth",
                 "Press K for the Knife. Click on one edge, click on another, press Enter; each cut adds an edge. Cut a line "
                 "under the brows, one under the eyes to the nose tip, and one through the mouth. Then move the new vertices "
                 "with G to match the drawing.",
                 "The Knife cuts new edges exactly where you click. You want edges where the face changes direction: brow, "
                 "eyes, nose, mouth, chin.",
                 "Knife", ["K", "Left Click", "Enter", "G"], "EDIT", W_KNIFE, obj="Face", label="K, click, click, Enter",
                 at=(0.0, -0.1, 1.33), check=EDIT),
        ]},
        {"title": "Give it depth", "goal": "Push the points forward and back in the side view.", "steps": [
            step("Shape it from the side",
                 "Numpad 3. Click the nose tip vertex and G Y it forward. Move the outer vertices G Y back, so the face wraps "
                 "around. Orbit to check.",
                 "From the front it already matched. Now the side view does too, and the face is 3D.",
                 "Move", ["Numpad 3", "G", "Y"], "EDIT", W_MOVE, obj="Face", label="Nose forward", at=(0, -0.14, 1.33),
                 check=EDIT_VERT),
            step("Under the jaw",
                 "Press 2, click the chin-to-jaw edge, E and G Y it back towards the neck.",
                 "Seen from below, the face now closes up under the chin.", "Extrude", ["2", "E", "G", "Y"], "EDIT",
                 W_EXTRUDE, obj="Face", label="E back", at=(0.05, -0.05, 1.235), check={"mode": "EDIT", "select_mode": "EDGE"}),
            step("Check it",
                 "Alt+Z off, Tab, orbit around the head. If a middle vertex left the middle line and a hole shows, G X it "
                 "back until it sticks.",
                 "With Clipping on, a vertex on the mirror line snaps there and stays.", "Orbit", ["Alt+Z", "Tab"],
                 "OBJECT", W_VIEWS, check=OBJECT),
        ]},
    ],
}

# --- 11 -----------------------------------------------------------------------------------
lessons["11_character_hair.json"] = {
    "title": "Character 5: Hair",
    "summary": "A hair cap from a cube with its bottom removed, then bangs, side locks and back spikes pulled out of its edges "
               "with Extrude and Merge.",
    "estimated_minutes": 20, "start": "after:10_character_face.json", "references": True,
    "phases": [
        {"title": "The cap", "goal": "Half a box shaped over the top of the head.", "steps": [
            add_part("Hair", "Tab, S and G Z it over the head.", ["Tab", "S", "G", "Z"], check_name="Hair"),
            step("Open the bottom",
                 "Press 3, orbit underneath, click the bottom face and X > Faces.",
                 "The head goes inside the cap. Faces no one sees are wasted.", "Delete Faces", ["3", "X"], "EDIT",
                 W_DELETE, open=DELETE, obj="Hair", label="Delete the bottom", at=(0, 0, 1.36), check=EDIT_FACE),
            cut_delete_mirror("the hair"),
            step("Cut and shape the cap",
                 "Ctrl+R once along the top, front to back, and once across it. Press 1 and move vertices with G until the cap "
                 "matches the hair in the front and side views: lower at the back, a ridge on top.",
                 "Four faces on top and a few down the sides are enough to read as a head of hair.",
                 "Loop Cut, Move", ["Ctrl+R", "1", "G"], "EDIT", W_LOOP, open=EDGES, obj="Hair", label="Shape the cap",
                 at=(0.1, 0.03, 1.63), check=EDIT),
        ]},
        {"title": "Bangs and spikes", "goal": "Pull points of hair out of the cap's edges.", "steps": [
            step("Bangs",
                 "Press 2, click a bottom edge at the front of the cap, E and pull it down over the forehead, then M > At Center "
                 "to turn the new edge into a point. Do the next front edge too.",
                 "Extrude then Merge makes a triangle: one spike of hair in two keys.",
                 "Extrude, Merge", ["2", "E", "M"], "EDIT", W_EXTRUDE + "; " + W_MERGE, open=MERGE, obj="Hair",
                 label="E, M > At Center", at=(0.05, -0.125, 1.45), check=EDIT),
            step("Side lock",
                 "The same with the bottom edge on the side, in front of the ear: E down to the jaw, M > At Center.",
                 "Side locks frame the face.", "Extrude, Merge", ["E", "M"], "EDIT", W_EXTRUDE, open=MERGE, obj="Hair",
                 label="E, M", at=(0.155, -0.04, 1.3), check=EDIT),
            step("Back spikes",
                 "Orbit to the back. Same again with each bottom edge at the back: E down, M > At Center. Move the points with "
                 "G to taste.",
                 "Hair is a few chunks. Spikes that differ a little in length look natural.", "Extrude, Merge",
                 ["E", "M", "G"], "EDIT", W_EXTRUDE, open=MERGE, obj="Hair", label="Back spikes", at=(0.08, 0.17, 1.25),
                 check=EDIT),
        ]},
        {"title": "Finish the model", "goal": "Mirror the parts that are still one-sided.", "steps": [
            step("Mirror the shoe, leg, arm and hand",
                 "Tab for Object Mode. Click the shoe, Modifiers tab > Add Modifier > Generate > Mirror. Do the same for the "
                 "leg, the arm and the hand.",
                 "They were made at the world's middle, so the Mirror puts their copies exactly on the other side.",
                 "Mirror modifier", ["Tab"], "OBJECT", W_MIRROR, open=MODS, label="Add a Mirror", obj="Shoe",
                 check=OBJECT),
            step("Look at your character",
                 "Alt+Z off and orbit around. The model is done.",
                 "About 300 faces, every one of them placed on purpose.", "Orbit", ["Middle Mouse drag"], "OBJECT",
                 W_VIEWS, check=OBJECT),
        ]},
    ],
}

# --- 12 -----------------------------------------------------------------------------------
def colour(title, parts, swatch, how, at, obj, extra=""):
    return step(title,
                f"Click the {parts} in Object Mode, Tab, A to select every face, U > Project from View. In the UV Editor "
                f"(left) press A, then S 0 Enter to shrink the UVs to a dot, and G it onto the {swatch} square.{extra}",
                how, "Project from View", ["Tab", "A", "U", "S", "0", "G"], "EDIT", W_UV, open=UV, obj=obj,
                label=f"{swatch}", at=at, check=EDIT)


lessons["12_character_colour.json"] = {
    "title": "Character 6: Colour with a texture",
    "summary": "Colour the whole character with one small texture: a face drawing and colour squares, put on with "
               "Project from View.",
    "estimated_minutes": 20, "start": "after:11_character_hair.json",
    "phases": [
        {"title": "The texture", "goal": "One material that shows the palette picture, on every part.", "steps": [
            dict(step("Give every part the palette",
                      "In Object Mode press A to select every part, then click Use the Palette Texture below. Press Z and choose "
                      "Material Preview. It looks a mess for now.",
                      "One texture for the whole character keeps it cheap, like a PS1 game. It looks a mess because each "
                      "part shows the whole picture; the next steps say which bit of the picture goes where.",
                      "Material", ["A", "Z"], "OBJECT", "Properties editor > Material tab > New",
                      tip="By hand: Material tab > New, set Surface to Emission, then in the Shader Editor drag the picture "
                          "in and connect its Color to the Emission's Color. Emission ignores lights, so colours stay flat.",
                      open=MATS, check={"materials": 1}), action="use_palette"),
            step("Open UV Editing",
                 "Click the UV Editing tab at the top of the window. The left half is the UV Editor: the texture, and the faces "
                 "you select laid flat on it.",
                 "UVs say which bit of the texture each face shows. Project from View lays the faces flat exactly as you see "
                 "them in the viewport.",
                 "UV Editing", [], "OBJECT", "The UV Editing tab, top of the Blender window"),
        ]},
        {"title": "The face", "goal": "The drawn face on the face mesh.", "steps": [
            step("Project the face",
                 "Click the face, Tab, Numpad 1, A, U > Project from View. In the UV Editor press A, then G and S until the face "
                 "mesh sits on the drawn face: eyes over the eyes, chin at the bottom.",
                 "Projecting from the front lays the face out just as you drew it from the front.",
                 "Project from View", ["Tab", "Numpad 1", "A", "U", "G", "S"], "EDIT", W_UV, open=UV, obj="Face",
                 label="Numpad 1, U", at=(0.06, -0.1, 1.39), check=EDIT),
        ]},
        {"title": "Flat colours", "goal": "Every other part on a colour square.", "steps": [
            colour("Skin", "leg", "Skin", "A face whose UVs are a dot shows one colour. Fast, and the flat PS1 look.",
                   (0.135, -0.05, 0.34), "Leg", " Do the same for the hand and the neck."),
            colour("Shorts", "shorts", "Shorts", "Colour squares next to each other: the shade one goes on faces that "
                   "should look darker.", (0.2, -0.115, 0.7), "Shorts",
                   " Then select only the back faces, U > Project from View again, and put them on Shorts shade."),
            colour("Jacket", "torso", "Jacket", "Painted shading never changes with the light, so it looks the same in every "
                   "game engine.", (0.17, -0.11, 1.0), "Torso",
                   " Do the arm too, and put its underside faces on Jacket shade."),
            colour("Shoes", "shoe", "Shoes", "Two colours, shoe and sole, are enough to read as a trainer.",
                   (0.135, -0.17, 0.1), "Shoe", " Then the bottom ring of side faces on Sole."),
            colour("Hair", "hair", "Hair", "A darker shade underneath gives hair depth with no extra faces.",
                   (0.1, 0.03, 1.63), "Hair", " Put the faces at the back and underneath on Hair shade."),
            step("Look at your character",
                 "Tab, go back to the Layout tab, and orbit in Material Preview.",
                 "One 512 pixel texture colours the whole character.", "Orbit", ["Tab", "Middle Mouse drag"], "OBJECT",
                 W_VIEWS, check=OBJECT),
        ]},
    ],
}

# --- 13 -----------------------------------------------------------------------------------
lessons["13_character_rig.json"] = {
    "title": "Character 7: Rig it",
    "summary": "Give the character bones with Rigify: fit the Basic Human metarig, generate the rig and bind the parts with "
               "automatic weights, then pose.",
    "estimated_minutes": 20, "start": "after:12_character_colour.json", "references": True,
    "phases": [
        {"title": "Fit the skeleton", "goal": "Rigify's Basic Human, lined up with the joints.", "steps": [
            step("Turn on Rigify",
                 "Edit > Preferences > Add-ons, search rigify and tick it.",
                 "Rigify comes with Blender. It turns a simple skeleton into a full animation rig in one click.",
                 "Rigify", [], "OBJECT", "Edit > Preferences > Add-ons (top menu)"),
            step("Add the Basic Human",
                 "In Object Mode, Shift+A > Armature > Basic > Basic Human.",
                 "Basic Human has spine, arms, legs and head, and no face or finger bones, right for this style.",
                 "Add Metarig", ["Shift+A"], "OBJECT", "Add > Armature > Basic > Basic Human (3D Viewport header)",
                 open=ARMATURE_ADD, check={"rig": "metarig"}),
            step("See it through the body",
                 "In the Properties editor open the Object Data tab (green running figure), then Viewport Display, and tick "
                 "In Front. Numpad 1.",
                 "Bones inside the body are hidden until you show them in front.", "In Front", ["Numpad 1"], "OBJECT",
                 "Properties editor > Object Data tab > Viewport Display > In Front", open=DATA, check={"rig": "metarig"}),
            step("Scale it to fit",
                 "S until the top of the head bone reaches the top of the head. Then Ctrl+A > All Transforms.",
                 "Applying the scale makes the rig's sizes real, which Rigify needs.", "Scale", ["S", "Ctrl+A"], "OBJECT",
                 W_SCALE_OBJ + "; " + "Object > Apply > All Transforms", open=APPLY, check={"rig": "metarig"}),
            step("Fit the joints",
                 "Tab. Turn on X-Axis Mirror (in the header, the butterfly icon at the top right). Click the ends of the bones "
                 "and G them onto the shoulder, elbow, wrist, hip, knee and ankle. Keep a slight bend at elbows and knees.",
                 "The joints bend where the bones meet. A slight bend tells the rig which way each knee and elbow folds.",
                 "Move", ["Tab", "G"], "EDIT", "The X-Axis Mirror button: Options at the top right of the 3D Viewport header",
                 check={"mode": "EDIT"}),
        ]},
        {"title": "Make it move", "goal": "Generate the rig, bind the parts, pose.", "steps": [
            step("Generate the rig",
                 "Tab for Object Mode. In the Object Data tab scroll to Rigify and click Generate Rig. Click the eye next to "
                 "metarig in the Outliner to hide it.",
                 "Rigify builds the real rig, with controls for the hands, feet and body. Keep the metarig: change it and "
                 "click Re-Generate Rig at any time.",
                 "Generate Rig", ["Tab"], "OBJECT", "Properties editor > Object Data tab > Rigify > Generate Rig",
                 open=DATA, check={"rig": "rig"}),
            step("Bind the parts",
                 "Click a part of the body, Shift-click every other part, and Shift-click the new rig last. Ctrl+P > With "
                 "Automatic Weights.",
                 "Automatic weights works out which bones move which vertices. The rig is selected last so it becomes the "
                 "parent.", "Parent", ["Shift+Left Click", "Ctrl+P"], "OBJECT", "Object > Parent > With Automatic Weights",
                 open={"menu": "VIEW3D_MT_object_parent"}, check=OBJECT),
            step("Pose it",
                 "Click the rig and press Ctrl+Tab for Pose Mode. Click a control and move it with G or turn it with R.",
                 "The hands and feet follow their controls and the arms and legs bend to reach them. Your character can move.",
                 "Pose", ["Ctrl+Tab", "G", "R"], "POSE", "The mode menu at the left of the 3D Viewport header",
                 check={"mode": "POSE"}),
        ]},
    ],
}

for name, lesson in lessons.items():
    save(name, lesson)
