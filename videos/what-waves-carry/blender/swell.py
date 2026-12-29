"""A buoy riding a deep-water swell, looping forever.

The surface is a trochoidal (Gerstner) wave, the exact solution whose water moves
in circles, so the buoy really does follow the same ring as the water around it.
Every component repeats within LOOP seconds, which makes the shot seamless.
"""

import math

import bpy
import kit

LOOP = 3.0
SIZE, CELLS = 46.0, 210
# (direction in degrees, wavelength, amplitude, cycles per loop, phase)
WAVES = [(0, 9.0, 0.78, 1, 0.0), (24, 4.1, 0.10, 2, 1.0), (-31, 2.9, 0.06, 2, 2.4)]
RADIUS = WAVES[0][2]


def moved(x, y, t):
    """Where the water that rests at (x, y) is at time t."""
    dx = dy = z = 0.0
    for degrees, length, amplitude, cycles, phase in WAVES:
        ux, uy = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
        k = 2 * math.pi / length
        angle = k * (ux * x + uy * y) - 2 * math.pi * cycles * t / LOOP + phase
        dx -= ux * amplitude * math.sin(angle)
        dy -= uy * amplitude * math.sin(angle)
        z += amplitude * math.cos(angle)
    return x + dx, y + dy, z


scene = kit.stage(seconds=LOOP, sky=("#3E4FA8", "#FFB08A"), light=0.85, samples=12)
CAMERA = (-1.5, -11.5, 3.6)
kit.camera(CAMERA, look_at=(0.3, 0, 1.0), lens=34)
kit.lamp("SUN", (-9, 14, 7), power=3.2, color="#FFD2A0")
kit.lamp("AREA", (-4, -9, 9), power=650, color="#8FC7FF", size=7)

# --- Water ---
rest = [
    ((i / CELLS - 0.5) * SIZE, (j / CELLS - 0.3) * SIZE)
    for j in range(CELLS + 1)
    for i in range(CELLS + 1)
]
row = CELLS + 1
faces = [
    (j * row + i, j * row + i + 1, (j + 1) * row + i + 1, (j + 1) * row + i)
    for j in range(CELLS)
    for i in range(CELLS)
]
water = kit.mesh(
    "water", [(x, y, 0) for x, y in rest], faces, kit.material("water", "#1B6FD0", roughness=0.22)
)

# --- Buoy: a striped float with a lamp on a mast ---
red, white = kit.material("red", "#FF5A4D", 0.35), kit.material("white", "#F8F4E9", 0.4)
buoy = bpy.data.objects.new("buoy", None)
bpy.context.collection.objects.link(buoy)


def part(add, surface, **options):
    add(**options)
    item = bpy.context.object
    item.data.materials.append(surface)
    item.data.shade_smooth()
    item.parent = buoy
    return item


part(bpy.ops.mesh.primitive_uv_sphere_add, red, radius=0.55, segments=48, ring_count=24)
part(bpy.ops.mesh.primitive_torus_add, white, major_radius=0.55, minor_radius=0.09,
     major_segments=64, location=(0, 0, 0.02))  # fmt: skip
part(bpy.ops.mesh.primitive_cone_add, white, radius1=0.30, radius2=0.10, depth=1.0,
     vertices=48, location=(0, 0, 0.9))  # fmt: skip
part(bpy.ops.mesh.primitive_uv_sphere_add, kit.material("lamp", "#FFC145", glow=6),
     radius=0.15, location=(0, 0, 1.5))  # fmt: skip

# --- The path the water takes: a ring of light around the buoy's rest position ---
# The water would hide its lower half. Shrinking it toward the camera keeps it at
# exactly the same place in the picture while lifting it in front of the sea.
NEAR = 0.3
center = [c + NEAR * (p - c) for c, p in zip(CAMERA, (0, 0, 0.25), strict=True)]
bpy.ops.mesh.primitive_torus_add(
    major_radius=RADIUS * NEAR, minor_radius=0.03 * NEAR, major_segments=96, minor_segments=10,
    location=center, rotation=(math.pi / 2, 0, 0),
)  # fmt: skip
ring = bpy.context.object
ring.data.materials.append(kit.material("ring", "#FFD36B", glow=1.0))
ring.visible_shadow = ring.visible_glossy = ring.visible_diffuse = False

# --- A big, low sun to give the horizon a place to look at ---
bpy.ops.mesh.primitive_circle_add(
    vertices=96, radius=4.6, fill_type="NGON", location=(-15, 60, 0.6),
    rotation=(math.pi / 2, 0, 0.2),
)  # fmt: skip
bpy.context.object.data.materials.append(kit.material("sun", "#FFE3A0", glow=1.0))


def update(t):
    flat = [c for x, y in rest for c in moved(x, y, t)]
    water.data.vertices.foreach_set("co", flat)
    water.data.update()
    x, y, z = moved(0, 0, t)
    ahead, behind = moved(0.6, 0, t), moved(-0.6, 0, t)
    buoy.location = (x, y, z + 0.25)
    buoy.rotation_euler[1] = -0.7 * math.atan2(ahead[2] - behind[2], ahead[0] - behind[0])


kit.render(update)
