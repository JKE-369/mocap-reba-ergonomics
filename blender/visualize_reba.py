import bpy
import json
import gpu
import blf
from gpu_extras.batch import batch_for_shader
from bpy_extras.view3d_utils import location_3d_to_region_2d
from mathutils import Vector

# ── CONFIG ────────────────────────────────────────────────────────────────────
# Path relative to this .blend file ("//" = folder of the .blend); change if your JSON is elsewhere
JSON_PATH = bpy.path.abspath("//../results/reba_blender_all.json")

RISK_COLOURS = {
    "Negligible": (0.0, 0.8, 0.0),
    "Low":        (0.8, 0.8, 0.0),
    "Medium":     (1.0, 0.45, 0.0),
    "High":       (0.9, 0.1, 0.1),
    "Very High":  (0.6, 0.0, 0.8),
}
RISK_BG = {
    "Negligible": (0.0,  0.30, 0.0,  0.88),
    "Low":        (0.40, 0.40, 0.0,  0.88),
    "Medium":     (0.50, 0.20, 0.0,  0.88),
    "High":       (0.45, 0.04, 0.04, 0.88),
    "Very High":  (0.30, 0.0,  0.45, 0.88),
}
SCORE_COLOURS = {
    1:  (0.0, 0.8, 0.0,  1.0), 2: (0.7, 0.7, 0.0, 1.0),
    3:  (0.7, 0.7, 0.0,  1.0), 4: (1.0, 0.45, 0.0, 1.0),
    5:  (1.0, 0.45, 0.0, 1.0), 6: (0.9, 0.1,  0.1, 1.0),
    7:  (0.9, 0.1,  0.1, 1.0), 8: (0.9, 0.1,  0.1, 1.0),
    9:  (0.6, 0.0,  0.8, 1.0),10: (0.6, 0.0,  0.8, 1.0),
    11: (0.6, 0.0,  0.8, 1.0),
}

# ── LOAD JSON ─────────────────────────────────────────────────────────────────
with open(JSON_PATH, "r") as f:
    reba_data = json.load(f)
skeleton_lookup = {
    name: {entry["frame"]: entry for entry in frames}
    for name, frames in reba_data.items()
}
print(f"✅ Loaded REBA data for: {list(skeleton_lookup.keys())}")

# ── GLOBAL STATE ──────────────────────────────────────────────────────────────
empty_entry = {
    "frame": 0, "risk_level": "–", "reba_score": "–",
    "neck_score": "–", "trunk_score": "–", "legs_score": "–",
    "upper_arm": "–", "lower_arm": "–", "wrist_score": "–"
}
current_data = {name: dict(empty_entry) for name in skeleton_lookup}

# ── BONE COLOURING ────────────────────────────────────────────────────────────
def set_bone_colour(obj, rgb):
    if obj.pose:
        for pbone in obj.pose.bones:
            pbone.color.palette = 'CUSTOM'
            pbone.color.custom.normal = rgb
            pbone.color.custom.select = (
                min(rgb[0]+0.2, 1.0),
                min(rgb[1]+0.2, 1.0),
                min(rgb[2]+0.2, 1.0),
            )
            pbone.color.custom.active = (1.0, 1.0, 1.0)

def clear_bone_colour(obj):
    if obj.pose:
        for pbone in obj.pose.bones:
            pbone.color.palette = 'DEFAULT'

# ── GET TOP OF SKELETON IN SCREEN SPACE ───────────────────────────────────────
def get_top_screen_pos(context, arm_obj):
    region = context.region
    rv3d   = context.region_data
    if not rv3d or not region:
        return None, None

    top_world = None
    for bone in arm_obj.data.bones:
        wp = arm_obj.matrix_world @ bone.head_local
        if top_world is None or wp.z > top_world.z:
            top_world = wp.copy()

    if top_world is None:
        return None, None

    top_world.z += 0.15

# Project the head position
    head2d = location_3d_to_region_2d(region, rv3d, top_world)
    right_world = top_world + arm_obj.matrix_world.to_quaternion() @ Vector((1.0, 0.0, 0.0))
    right2d = location_3d_to_region_2d(region, rv3d, right_world)

    if head2d and right2d:
     return head2d, right2d

    return None, None
    
    if pos2d:
        return int(pos2d.x), int(pos2d.y)
    return None, None

# ── DRAW HELPERS ──────────────────────────────────────────────────────────────
def draw_rect(x, y, w, h, color):
    shader = gpu.shader.from_builtin('UNIFORM_COLOR')
    verts  = [(x, y), (x+w, y), (x+w, y+h), (x, y+h)]
    batch  = batch_for_shader(shader, 'TRI_FAN', {"pos": verts})
    gpu.state.blend_set('ALPHA')
    shader.bind()
    shader.uniform_float("color", color)
    batch.draw(shader)
    gpu.state.blend_set('NONE')

def draw_text(fid, text, x, y, size, color):
    blf.size(fid, size)
    blf.color(fid, *color)
    blf.position(fid, x, y, 0)
    blf.draw(fid, text)

# ── DRAW ONE LABEL ABOVE ONE SKELETON ────────────────────────────────────────
def draw_label_for(context, arm_obj, d):
    head2d, right2d = get_top_screen_pos(context, arm_obj)

    if head2d is None:
      return

    sx = head2d.x
    sy = head2d.y

    risk  = d.get("risk_level", "–")
    score = d.get("reba_score", "–")
    frame = d.get("frame", "–")
    rgb   = RISK_COLOURS.get(risk, (1.0, 1.0, 1.0))
    bg    = RISK_BG.get(risk, (0.1, 0.1, 0.1, 0.88))

# ----------------------------------------------------
# Compute camera distance (used for scaling)
# ----------------------------------------------------
    region = context.region  
    rv3d = context.region_data

    top_world = None
    for bone in arm_obj.data.bones:
     wp = arm_obj.matrix_world @ bone.head_local
    if top_world is None or wp.z > top_world.z:
        top_world = wp.copy()

    cam_pos = rv3d.view_matrix.inverted().translation
    cam_dist = (cam_pos - top_world).length

# Panel scaling
    scale = max(0.9, min(1.5, cam_dist / 6.0))

    pw = int(205 * scale)
    ph = int(175 * scale)
    header_h = int(30 * scale)

    gap = 100

    px = sx + gap
    py = sy - ph // 2
 
    font_size = max(10, int(11 * scale))
    small_font = max(9, int(10 * scale))

    # Dark background
    draw_rect(px, py, pw, ph, (0.05, 0.05, 0.05, 0.90))
    # Coloured header bar
    draw_rect(px, py + ph - header_h, pw, header_h, bg)

    fid = 0
    # Header text: name + REBA score + risk
    draw_text(fid,
              f"{arm_obj.name}  |  REBA:{score}  {risk}",
              px + 6, py + ph - 21, font_size, (1.0, 1.0, 1.0, 1.0))

    # Divider
    draw_rect(px + 6, py + ph - header_h - 2, pw - 12, 1, (0.3, 0.3, 0.3, 0.8))

    # Body part rows with coloured score + mini bar
    rows = [
        ("Neck",      d.get("neck_score",  "–")),
        ("Trunk",     d.get("trunk_score", "–")),
        ("Legs",      d.get("legs_score",  "–")),
        ("Upper Arm", d.get("upper_arm",   "–")),
        ("Lower Arm", d.get("lower_arm",   "–")),
        ("Wrist",     d.get("wrist_score", "–")),
    ]

    ty = py + ph - header_h - int(18 * scale)
    for label, val in rows:
        draw_text(fid, f"{label:<11}", px + 6,   ty, font_size, (0.85, 0.85, 0.85, 1.0))
        sc = SCORE_COLOURS.get(val, (0.5, 0.5, 0.5, 1.0))
        draw_text(fid, str(val),       px + 132, ty, font_size, sc)
        if isinstance(val, int):
            bar_w = max(3, int((val / 11) * (52 * scale)))
            draw_rect(px + 150, ty - 1, bar_w, 10, sc)
        ty -= int(19 * scale)

    # Frame number at bottom
    draw_text(fid,
          f"Frame {frame}",
          px + 6,
          py + 4,
          small_font,
          (0.5,0.5,0.5,1))

# ── DRAW ALL LABELS ───────────────────────────────────────────────────────────
def draw_all_labels():
    context = bpy.context
    if not context or not context.region or not context.region_data:
        return

    view_layer = context.view_layer

    for arm_name, d in current_data.items():
        arm_obj = bpy.data.objects.get(arm_name)

        if arm_obj is None or arm_obj.type != 'ARMATURE':
            continue

        # Skip hidden objects
        if arm_obj.hide_get():
            continue

        # Skip objects hidden from the current view layer
        if not arm_obj.visible_get(view_layer=view_layer):
            continue

        draw_label_for(context, arm_obj, d)

# ── FRAME CHANGE HANDLER ──────────────────────────────────────────────────────
def apply_reba_colour(scene):
    frame = scene.frame_current
    for obj in scene.objects:
        if obj.type != 'ARMATURE':
            continue
        name = obj.name
        if name in skeleton_lookup:
            entry = skeleton_lookup[name].get(frame)
            if entry:
                rgb = RISK_COLOURS.get(entry["risk_level"], (0.5, 0.5, 0.5))
                set_bone_colour(obj, rgb)
                current_data[name] = dict(entry)
                current_data[name]["frame"] = frame
            else:
                set_bone_colour(obj, (0.4, 0.4, 0.4))
                current_data[name] = dict(empty_entry)
                current_data[name]["frame"] = frame
        else:
            clear_bone_colour(obj)

# ── REGISTER ──────────────────────────────────────────────────────────────────
for h in bpy.app.handlers.frame_change_post[:]:
    if hasattr(h, "__name__") and h.__name__ == "apply_reba_colour":
        bpy.app.handlers.frame_change_post.remove(h)
bpy.app.handlers.frame_change_post.append(apply_reba_colour)

if hasattr(bpy, "_reba_hud_handle") and bpy._reba_hud_handle:
    try:
        bpy.types.SpaceView3D.draw_handler_remove(bpy._reba_hud_handle, 'WINDOW')
    except:
        pass

bpy._reba_hud_handle = bpy.types.SpaceView3D.draw_handler_add(
    draw_all_labels, (), 'WINDOW', 'POST_PIXEL'
)

apply_reba_colour(bpy.context.scene)
print(f"✅ All skeletons active: {list(skeleton_lookup.keys())}")