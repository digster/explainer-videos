"""Helpers for Blender shots. Runs inside Blender's Python: only `bpy` here.

    import kit
    scene = kit.stage(seconds=4, sky=("#9BD8FF", "#1B63C6"))
    kit.camera((0, -8, 3), look_at=(0, 0, 0))
    ...build and animate...
    kit.render()

Shots render on the CPU with Cycles. That costs seconds per frame, so keep them
short, at 24 fps, and check one frame with `--still` before rendering them all.
"""

import json
import os
import time
from pathlib import Path

import bpy
from mathutils import Vector

DRAFT = bool(os.environ.get("KIT_DRAFT"))
FPS = 24


def rgba(value, alpha=1.0):
    """'#RRGGBB' to the linear color Blender expects."""
    channels = [int(value.lstrip("#")[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return (*linear, alpha)


def stage(seconds, sky=("#16204A", "#0B1026"), light=0.6, samples=16, size=(1280, 720)):
    """An empty scene with a gradient sky. Returns the scene."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = FPS
    scene.frame_start, scene.frame_end = 1, round(seconds * FPS)

    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 4 if DRAFT else samples
    scene.cycles.use_denoising = True
    # Few bounces are enough for stylized scenes and make the biggest difference
    # to render time after resolution.
    scene.cycles.max_bounces = 4
    scene.render.use_persistent_data = True
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.resolution_percentage = 50 if DRAFT else 100
    # The filmic default (AgX) mutes colors. Standard keeps them matching the
    # flat palette of the 2D scenes this shot is cut between.
    scene.view_settings.view_transform = "Standard"

    world = bpy.data.worlds.new("sky")
    scene.world = world
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    coordinates = nodes.new("ShaderNodeTexCoord")
    split, ramp = nodes.new("ShaderNodeSeparateXYZ"), nodes.new("ShaderNodeValToRGB")
    links.new(coordinates.outputs["Generated"], split.inputs[0])
    links.new(split.outputs["Z"], ramp.inputs[0])
    links.new(ramp.outputs[0], nodes["Background"].inputs[0])
    ramp.color_ramp.elements[0].color = rgba(sky[1])
    ramp.color_ramp.elements[1].color = rgba(sky[0])
    ramp.color_ramp.elements[1].position = 0.3
    nodes["Background"].inputs[1].default_value = light
    return scene


def material(name, color, roughness=0.5, metallic=0.0, glow=0.0, transmission=0.0):
    """A principled material. `glow` > 0 makes it emit its own color."""
    result = bpy.data.materials.new(name)
    result.use_nodes = True
    shader = result.node_tree.nodes["Principled BSDF"].inputs
    shader["Base Color"].default_value = rgba(color)
    shader["Roughness"].default_value = roughness
    shader["Metallic"].default_value = metallic
    shader["Transmission Weight"].default_value = transmission
    if glow:
        shader["Emission Color"].default_value = rgba(color)
        shader["Emission Strength"].default_value = glow
    return result


def _aim(item, target):
    direction = Vector(target) - item.location
    item.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def camera(location, look_at=(0, 0, 0), lens=40, focus=None, fstop=2.8):
    """A camera; pass `focus` (a distance) for depth of field."""
    item = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    bpy.context.collection.objects.link(item)
    item.location, item.data.lens = location, lens
    _aim(item, look_at)
    if focus:
        item.data.dof.use_dof = True
        item.data.dof.focus_distance, item.data.dof.aperture_fstop = focus, fstop
    bpy.context.scene.camera = item
    return item


def lamp(kind, location, look_at=(0, 0, 0), power=3.0, color="#FFFFFF", size=2.0):
    """A light. `kind` is 'SUN' (power ~3) or 'AREA' (power in watts, ~500)."""
    item = bpy.data.objects.new("lamp", bpy.data.lights.new("lamp", kind))
    bpy.context.collection.objects.link(item)
    item.location, item.data.energy, item.data.color = location, power, rgba(color)[:3]
    if kind == "AREA":
        item.data.size = size
    elif kind == "SUN":
        item.data.angle = 0.05
    _aim(item, look_at)
    return item


def mesh(name, vertices, faces, surface, smooth=True):
    """A mesh object from raw geometry."""
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.materials.append(surface)
    if smooth:
        data.shade_smooth()
    item = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(item)
    return item


def render(update=None):
    """Render the shot. `update(seconds)` runs before each frame, if given.

    Driving the animation from a function of time keeps it exact and avoids
    keyframes; frames that already exist are skipped, so a render can resume.
    """
    scene = bpy.context.scene
    out, still = Path(os.environ["KIT_OUT"]), os.environ.get("KIT_STILL")
    frames = [int(still)] if still else range(scene.frame_start, scene.frame_end + 1)
    for frame in frames:
        target = out / f"{frame:04}.png"
        if target.exists():
            continue
        scene.frame_set(frame)
        if update:
            update((frame - 1) / FPS)
        began = time.time()
        # Render under another name so a killed process leaves no half frame.
        scene.render.filepath = str(out / "partial.png")
        bpy.ops.render.render(write_still=True)
        (out / "partial.png").rename(target)
        print(f"kit: frame {frame}/{scene.frame_end} in {time.time() - began:.1f}s", flush=True)
    (out / "shot.json").write_text(json.dumps({"fps": FPS, "frames": scene.frame_end}))
