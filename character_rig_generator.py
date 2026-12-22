import json
import math
import struct
from pathlib import Path

OUT = Path("character-rig")
OUT.mkdir(parents=True, exist_ok=True)


def vec3(x=0.0, y=0.0, z=0.0):
    return [float(x), float(y), float(z)]


def quat_axis_angle(axis, angle):
    x, y, z = axis
    length = math.sqrt(x*x + y*y + z*z)
    x, y, z = x / length, y / length, z / length
    half = angle * 0.5
    s = math.sin(half)
    return [x*s, y*s, z*s, math.cos(half)]


def multiply_quaternions(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return [
        aw*bx + ax*bw + ay*bz - az*by,
        aw*by - ax*bz + ay*bw + az*bx,
        aw*bz + ax*by - ay*bx + az*bw,
        aw*bw - ax*bx - ay*by - az*bz,
    ]


def add_box(name, center, size, material, binary, accessors, buffer_views, nodes, bone_node):
    cx, cy, cz = center
    sx, sy, sz = size
    x0, x1 = cx-sx/2, cx+sx/2
    y0, y1 = cy-sy/2, cy+sy/2
    z0, z1 = cz-sz/2, cz+sz/2
    positions = [
        x0,y0,z0, x1,y0,z0, x1,y1,z0, x0,y1,z0,
        x1,y0,z1, x0,y0,z1, x0,y1,z1, x1,y1,z1,
    ]
    indices = [
        0,2,1, 0,3,2, 4,6,5, 4,7,6,
        5,3,0, 5,7,3, 1,2,6, 1,6,4,
        3,7,6, 3,6,2, 5,0,1, 5,1,4,
    ]
    return add_primitive(name, positions, indices, material, binary, accessors, buffer_views, nodes, bone_node)


def add_cylinder(name, radius_top, radius_bottom, height, radial_segments, center, material,
                 binary, accessors, buffer_views, nodes, bone_node, rotation=None):
    cx, cy, cz = center
    positions = []
    for level, radius in ((0, radius_bottom), (1, radius_top)):
        y = cy - height/2 + level*height
        for i in range(radial_segments):
            angle = 2*math.pi*i/radial_segments
            positions.extend([cx + math.cos(angle)*radius,
                              y,
                              cz + math.sin(angle)*radius])
    positions.extend([cx, cy-height/2, cz])
    bottom_center = radial_segments*2
    positions.extend([cx, cy+height/2, cz])
    top_center = bottom_center + 1
    indices = []
    for i in range(radial_segments):
        n = (i+1) % radial_segments
        indices.extend([i, n, radial_segments+n, i, radial_segments+n, radial_segments+i])
        indices.extend([bottom_center, n, i])
        indices.extend([top_center, radial_segments+i, radial_segments+n])
    return add_primitive(name, positions, indices, material, binary, accessors, buffer_views, nodes, bone_node, rotation)


def add_sphere(name, radius, width_segments, height_segments, center, material,
               binary, accessors, buffer_views, nodes, bone_node):
    cx, cy, cz = center
    positions = []
    indices = []
    for iy in range(height_segments+1):
        v = iy/height_segments
        phi = v*math.pi
        for ix in range(width_segments):
            u = ix/width_segments
            theta = u*2*math.pi
            positions.extend([
                cx + radius*math.sin(phi)*math.cos(theta),
                cy + radius*math.cos(phi),
                cz + radius*math.sin(phi)*math.sin(theta),
            ])
    for iy in range(height_segments):
        for ix in range(width_segments):
            a = iy*(width_segments)+ix
            b = iy*(width_segments)+(ix+1)%width_segments
            c = (iy+1)*(width_segments)+(ix+1)%width_segments
            d = (iy+1)*(width_segments)+ix
            indices.extend([a, b, d, b, c, d])
    return add_primitive(name, positions, indices, material, binary, accessors, buffer_views, nodes, bone_node)


def add_primitive(name, positions, indices, material, binary, accessors, buffer_views, nodes, bone_node, rotation=None):
    pos_offset = len(binary)
    pos_min = [min(positions[i::3]) for i in range(3)]
    pos_max = [max(positions[i::3]) for i in range(3)]
    binary.extend(struct.pack("<%df" % len(positions), *positions))
    pos_accessor = len(accessors)
    pos_bv = len(buffer_views)
    buffer_views.append({
        "buffer": 0, "byteOffset": pos_offset, "byteLength": len(positions)*4,
        "target": 34962,
    })
    accessors.append({
        "bufferView": pos_bv, "byteOffset": 0, "componentType": 5126,
        "count": len(positions)//3, "type": "VEC3", "min": pos_min, "max": pos_max,
    })

    while len(binary)%2:
        binary.append(0)
    idx_offset = len(binary)
    binary.extend(struct.pack("<%dH" % len(indices), *indices))
    idx_accessor = len(accessors)
    idx_bv = len(buffer_views)
    buffer_views.append({
        "buffer": 0, "byteOffset": idx_offset, "byteLength": len(indices)*2,
        "target": 34963,
    })
    accessors.append({
        "bufferView": idx_bv, "byteOffset": 0, "componentType": 5123,
        "count": len(indices), "type": "SCALAR",
    })

    mesh_index = len(nodes["meshes"])
    nodes["meshes"].append({
        "name": name,
        "primitives": [{
            "attributes": {"POSITION": pos_accessor},
            "indices": idx_accessor,
            "material": material,
        }],
    })
    node_index = len(nodes["nodes"])
    node = {"name": name, "mesh": mesh_index}
    if rotation:
        node["rotation"] = rotation
    nodes["nodes"].append(node)
    nodes["node_indices"].append(node_index)
    if bone_node is not None:
        nodes["nodes"][bone_node].setdefault("children", []).append(node_index)
    return node_index


nodes = {"nodes": [], "node_indices": [], "meshes": []}
binary = bytearray()
accessors = []
buffer_views = []

materials = [
    {"name": "Skin", "pbrMetallicRoughness": {"baseColorFactor":[0.62,0.38,0.24,1],"roughnessFactor":0.82}},
    {"name": "Dark hair", "pbrMetallicRoughness": {"baseColorFactor":[0.025,0.018,0.03,1],"roughnessFactor":0.78}},
    {"name": "Brown shirt", "pbrMetallicRoughness": {"baseColorFactor":[0.16,0.13,0.10,1],"roughnessFactor":0.88}},
    {"name": "Khaki pants", "pbrMetallicRoughness": {"baseColorFactor":[0.48,0.39,0.25,1],"roughnessFactor":0.9}},
    {"name": "Harness", "pbrMetallicRoughness": {"baseColorFactor":[0.12,0.10,0.08,1],"roughnessFactor":0.82}},
    {"name": "Boots", "pbrMetallicRoughness": {"baseColorFactor":[0.075,0.065,0.055,1],"roughnessFactor":0.92}},
    {"name": "Belt", "pbrMetallicRoughness": {"baseColorFactor":[0.30,0.27,0.22,1],"roughnessFactor":0.75}},
    {"name": "Eye", "pbrMetallicRoughness": {"baseColorFactor":[0.55,0.68,0.72,1],"roughnessFactor":0.32}},
]

# Root and bone hierarchy
root = len(nodes["nodes"])
nodes["nodes"].append({"name":"CharacterRig","children":[]})

pelvis = len(nodes["nodes"])
nodes["nodes"].append({"name":"pelvis","translation":[0,5.35,0],"children":[]})
nodes["nodes"][root]["children"].append(pelvis)

spine = len(nodes["nodes"])
nodes["nodes"].append({"name":"spine","translation":[0,0.9,0],"children":[]})
nodes["nodes"][pelvis]["children"].append(spine)

chest = len(nodes["nodes"])
nodes["nodes"].append({"name":"chest","translation":[0,1.05,0],"children":[]})
nodes["nodes"][spine]["children"].append(chest)

neck = len(nodes["nodes"])
nodes["nodes"].append({"name":"neck","translation":[0,1.35,0],"children":[]})
nodes["nodes"][chest]["children"].append(neck)

head = len(nodes["nodes"])
nodes["nodes"].append({"name":"head","translation":[0,0.55,0],"children":[]})
nodes["nodes"][neck]["children"].append(head)

# Head and torso meshes
add_sphere("Head", 0.58, 16, 10, (0,0.12,0), 0, binary, accessors, buffer_views, nodes, head)
add_sphere("Hair", 0.61, 16, 8, (0,0.28,-0.02), 1, binary, accessors, buffer_views, nodes, head)
add_box("Hair fringe", (0,-0.08,-0.48), (0.9,0.22,0.16), 1, binary, accessors, buffer_views, nodes, head)
add_sphere("Left eye", 0.055, 8, 6, (-0.19,-0.02,-0.55), 7, binary, accessors, buffer_views, nodes, head)
add_sphere("Right eye", 0.055, 8, 6, (0.19,-0.02,-0.55), 7, binary, accessors, buffer_views, nodes, head)

add_cylinder("Torso", 0.82, 0.68, 2.05, 12, (0,-0.95,0), 2, binary, accessors, buffer_views, nodes, chest)
add_cylinder("Pelvis torso", 0.72, 0.70, 0.55, 12, (0,-0.05,0), 2, binary, accessors, buffer_views, nodes, pelvis)

# Harness
for z in (-0.67, 0.67):
    add_box("Harness strap", (0,-0.65,z), (1.48,0.16,0.12), 4, binary, accessors, buffer_views, nodes, chest)
add_box("Harness chest", (0,-0.6,-0.73), (1.45,0.55,0.12), 4, binary, accessors, buffer_views, nodes, chest)
add_box("Belt", (0,-0.10,0), (1.48,0.18,0.82), 6, binary, accessors, buffer_views, nodes, pelvis)

# Arms
left_shoulder = len(nodes["nodes"])
nodes["nodes"].append({"name":"upper_arm.L","translation":[-0.88,0.05,0],"children":[]})
nodes["nodes"][chest]["children"].append(left_shoulder)
left_elbow = len(nodes["nodes"])
nodes["nodes"].append({"name":"lower_arm.L","translation":[0,-1.18,0],"children":[]})
nodes["nodes"][left_shoulder]["children"].append(left_elbow)
left_hand = len(nodes["nodes"])
nodes["nodes"].append({"name":"hand.L","translation":[0,-0.82,0],"children":[]})
nodes["nodes"][left_elbow]["children"].append(left_hand)

right_shoulder = len(nodes["nodes"])
nodes["nodes"].append({"name":"upper_arm.R","translation":[0.88,0.05,0],"children":[]})
nodes["nodes"][chest]["children"].append(right_shoulder)
right_elbow = len(nodes["nodes"])
nodes["nodes"].append({"name":"lower_arm.R","translation":[0,-1.18,0],"children":[]})
nodes["nodes"][right_shoulder]["children"].append(right_elbow)
right_hand = len(nodes["nodes"])
nodes["nodes"].append({"name":"hand.R","translation":[0,-0.82,0],"children":[]})
nodes["nodes"][right_elbow]["children"].append(right_hand)

add_cylinder("Left upper sleeve", 0.28, 0.31, 1.18, 10, (0,-0.59,0), 2, binary, accessors, buffer_views, nodes, left_shoulder)
add_cylinder("Right upper sleeve", 0.28, 0.31, 1.18, 10, (0,-0.59,0), 2, binary, accessors, buffer_views, nodes, right_shoulder)
add_cylinder("Left forearm", 0.22, 0.27, 0.82, 10, (0,-0.41,0), 2, binary, accessors, buffer_views, nodes, left_elbow)
add_cylinder("Right forearm", 0.22, 0.27, 0.82, 10, (0,-0.41,0), 2, binary, accessors, buffer_views, nodes, right_elbow)
add_sphere("Left glove", 0.23, 10, 8, (0,-0.15,0), 5, binary, accessors, buffer_views, nodes, left_hand)
add_sphere("Right glove", 0.23, 10, 8, (0,-0.15,0), 5, binary, accessors, buffer_views, nodes, right_hand)

# Legs
left_thigh = len(nodes["nodes"])
nodes["nodes"].append({"name":"upper_leg.L","translation":[-0.42,-0.55,0],"children":[]})
nodes["nodes"][pelvis]["children"].append(left_thigh)
left_knee = len(nodes["nodes"])
nodes["nodes"].append({"name":"lower_leg.L","translation":[0,-1.82,0],"children":[]})
nodes["nodes"][left_thigh]["children"].append(left_knee)
left_ankle = len(nodes["nodes"])
nodes["nodes"].append({"name":"ankle.L","translation":[0,-1.72,0],"children":[]})
nodes["nodes"][left_knee]["children"].append(left_ankle)

right_thigh = len(nodes["nodes"])
nodes["nodes"].append({"name":"upper_leg.R","translation":[0.42,-0.55,0],"children":[]})
nodes["nodes"][pelvis]["children"].append(right_thigh)
right_knee = len(nodes["nodes"])
nodes["nodes"].append({"name":"lower_leg.R","translation":[0,-1.82,0],"children":[]})
nodes["nodes"][right_thigh]["children"].append(right_knee)
right_ankle = len(nodes["nodes"])
nodes["nodes"].append({"name":"ankle.R","translation":[0,-1.72,0],"children":[]})
nodes["nodes"][right_knee]["children"].append(right_ankle)

add_cylinder("Left cargo thigh", 0.42, 0.36, 1.82, 12, (0,-0.91,0), 3, binary, accessors, buffer_views, nodes, left_thigh)
add_cylinder("Right cargo thigh", 0.42, 0.36, 1.82, 12, (0,-0.91,0), 3, binary, accessors, buffer_views, nodes, right_thigh)
add_cylinder("Left lower leg", 0.36, 0.31, 1.72, 12, (0,-0.86,0), 3, binary, accessors, buffer_views, nodes, left_knee)
add_cylinder("Right lower leg", 0.36, 0.31, 1.72, 12, (0,-0.86,0), 3, binary, accessors, buffer_views, nodes, right_knee)
add_box("Left cargo pocket", (-0.10,-1.10,-0.38), (0.30,0.65,0.12), 3, binary, accessors, buffer_views, nodes, left_thigh)
add_box("Right cargo pocket", (0.10,-1.10,-0.38), (0.30,0.65,0.12), 3, binary, accessors, buffer_views, nodes, right_thigh)
add_box("Left boot", (0,-0.22,-0.16), (0.56,0.45,0.82), 5, binary, accessors, buffer_views, nodes, left_ankle)
add_box("Right boot", (0,-0.22,-0.16), (0.56,0.45,0.82), 5, binary, accessors, buffer_views, nodes, right_ankle)

# Leg straps with fixed angles
for bone, x in ((left_thigh,-0.42),(right_thigh,0.42)):
    add_cylinder("Thigh strap", 0.43,0.43,0.14,12,(0,-1.15,0),4,binary,accessors,buffer_views,nodes,bone)
for bone in (left_knee,right_knee):
    add_cylinder("Knee strap", 0.37,0.37,0.14,12,(0,-0.55,0),4,binary,accessors,buffer_views,nodes,bone)

# Animations: only sagittal-plane X rotations; no Z twist.
animations = []

def identity():
    return [0,0,0,1]

def make_named_animation(name, nodes_tracks):
    samplers = []
    channels = []
    for times, node_indices, values in nodes_tracks:
        input_offset = len(binary)
        binary.extend(struct.pack("<%df" % len(times), *times))
        input_bv = len(buffer_views)
        buffer_views.append({"buffer":0,"byteOffset":input_offset,"byteLength":len(times)*4})
        accessors.append({"bufferView":input_bv,"byteOffset":0,"componentType":5126,"count":len(times),"type":"SCALAR","min":[min(times)],"max":[max(times)]})
        output_offset = len(binary)
        flat = [v for quat in values for v in quat]
        binary.extend(struct.pack("<%df" % len(flat), *flat))
        output_bv = len(buffer_views)
        buffer_views.append({"buffer":0,"byteOffset":output_offset,"byteLength":len(flat)*4})
        accessors.append({"bufferView":output_bv,"byteOffset":0,"componentType":5126,"count":len(values),"type":"VEC4"})
        sampler_index = len(samplers)
        samplers.append({"input":len(accessors)-2,"output":len(accessors)-1,"interpolation":"LINEAR"})
        channels.extend({"sampler":sampler_index,"target":{"node":node,"path":"rotation"}} for node in node_indices)
    return {"name":name,"samplers":samplers,"channels":channels}

idle_times = [0,1,2]
idle_tracks = [
    (idle_times,[spine],[identity(),identity(),identity()]),
    (idle_times,[neck],[identity(),identity(),identity()]),
]
animations.append(make_named_animation("Idle",idle_tracks))

walk_times = [0,0.5,1.0,1.5,2.0]
walk_left = [quat_axis_angle((1,0,0), a) for a in (0.30,-0.45,0.30,-0.45,0.30)]
walk_right = [quat_axis_angle((1,0,0), a) for a in (-0.45,0.30,-0.45,0.30,-0.45)]
walk_tracks = [
    (walk_times,[left_thigh],walk_left),
    (walk_times,[right_thigh],walk_right),
    (walk_times,[left_knee],[quat_axis_angle((1,0,0), max(0,-a)) for a in (0.10,0.70,0.10,0.70,0.10)]),
    (walk_times,[right_knee],[quat_axis_angle((1,0,0), max(0,-a)) for a in (0.70,0.10,0.70,0.10,0.70)]),
    (walk_times,[left_shoulder],walk_right),
    (walk_times,[right_shoulder],walk_left),
]
animations.append(make_named_animation("Walk",walk_tracks))

wave_times = [0,0.35,0.7,1.05,1.4]
wave_values = [quat_axis_angle((1,0,0), a) for a in (-1.0,-0.72,-1.0,-0.72,-1.0)]
wave_tracks = [
    (wave_times,[right_shoulder],wave_values),
    (wave_times,[right_elbow],[quat_axis_angle((1,0,0),a) for a in (1.2,0.95,1.2,0.95,1.2)]),
]
animations.append(make_named_animation("Wave",wave_tracks))

# Pad binary to 4-byte boundary
while len(binary)%4:
    binary.append(0)

gltf = {
    "asset":{"version":"2.0","generator":"Character Rig Generator"},
    "scene":0,
    "scenes":[{"name":"Character","nodes":[root]}],
    "nodes":nodes["nodes"],
    "meshes":nodes["meshes"],
    "materials":materials,
    "animations":animations,
    "buffers":[{"byteLength":len(binary)}],
    "bufferViews":buffer_views,
    "accessors":accessors,
}

json_bytes = json.dumps(gltf, separators=(",",":")).encode("utf-8")
while len(json_bytes)%4:
    json_bytes += b" "

glb = bytearray()
glb.extend(struct.pack("<III",0x46546C67,2,12+8+len(json_bytes)+8+len(binary)))
glb.extend(struct.pack("<I4s",len(json_bytes),b"JSON"))
glb.extend(json_bytes)
glb.extend(struct.pack("<I4s",len(binary),b"BIN\x00"))
glb.extend(binary)

(OUT/"character.glb").write_bytes(glb)
print(f"Wrote {OUT/'character.glb'} ({len(glb)} bytes)")
