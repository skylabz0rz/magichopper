from math import cos, sin, tau
from pathlib import Path
import sys
from tempfile import TemporaryDirectory


STEEL, DARK, TRIM = "354454", "212b34", "536575"
CREAM, PALE, ORANGE = "e9b95d", "f7d486", "c7582d"
CONCRETE, GLASS, RUBBER = "93938b", "284c62", "1e2427"
ROPE = "454846"



def add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def cross(a, b):
    x, y, z = a
    i, j, k = b
    return y*k - z*j, z*i - x*k, x*j - y*i


def unit(v):
    length = sum(x*x for x in v)**0.5
    return tuple(x / length for x in v)


class Model:
    def __init__(self):
        self.obj = []
        self.nodes = {}
        self.vertices = 0

    def part(self, name, at=(0, 0, 0), parent=None, axis=None, rotation_x=0):
        self.nodes[name] = (at, parent, axis, rotation_x)
        self.obj.append(f"o {name}")

    def face(self, points, color):
        self.obj.append(f"usemtl paint_{color}")
        self.obj.extend(f"v {x:.6f} {y:.6f} {z:.6f}" for x, y, z in points)
        self.obj.append("f " + " ".join(str(self.vertices + i + 1) for i in range(len(points))))
        self.vertices += len(points)

    def box(self, a, b, color, transform=None):
        x, y, z = a
        u, v, w = b
        corners = [(x,y,z), (u,y,z), (u,y,w), (x,y,w),
                   (x,v,z), (u,v,z), (u,v,w), (x,v,w)]
        if transform:
            corners = [transform(p) for p in corners]
        for face in ((0,1,2,3), (7,6,5,4), (0,4,5,1),
                     (1,5,6,2), (2,6,7,3), (3,7,4,0)):
            self.face([corners[i] for i in face], color)

    def bar(self, a, b, radius, color, sides=4):
        direction = unit(sub(b, a))
        reference = (0, 1, 0) if abs(direction[1]) < .95 else (1, 0, 0)
        right = unit(cross(reference, direction))
        up = cross(direction, right)
        offsets = [tuple(radius*(x*cos(tau*i/sides)+y*sin(tau*i/sides))
                         for x, y in zip(right, up)) for i in range(sides)]
        first = [add(a, offset) for offset in offsets]
        last = [add(b, offset) for offset in offsets]
        for i in range(sides):
            j = (i+1) % sides
            self.face((first[i], first[j], last[j], last[i]), color)
        self.face(first[::-1], color)
        self.face(last, color)

    def export(self, path, sdk, scratch):
        obj = scratch / "crane.obj"
        obj.write_text("\n".join(self.obj), encoding="ascii")
        sdk.obj_to_mesh(str(obj), str(path), pivots={name: node[0] for name, node in self.nodes.items()})
        source = sdk.load(path)
        data = source["data"]
        magic, version, _, ranges, vertices, indices = sdk.HEAD.unpack_from(data)

        output_parts = []
        part_ids = {}
        for name, (point, parent, axis, rotation_x) in self.nodes.items():
            origin = self.nodes[parent][0] if parent else (0, 0, 0)
            part_ids[name] = len(output_parts)
            output_parts.append(sdk.PART.pack(name.encode(), part_ids.get(parent, -1),
                                              *sub(point, origin), sin(rotation_x/2), 0, 0, cos(rotation_x/2)))
            if axis:
                output_parts.append(sdk.PART.pack(f"{name}_axis".encode(), part_ids[name], *axis, 0, 0, 0, 1))
        header = sdk.HEAD.pack(magic, version, len(output_parts), ranges, vertices, indices)
        draw_ranges = [sdk.RANGE.pack(part_ids[source["parts"][index]["name"]], *values)
                       for index, *values in source["ranges"]]
        path.write_bytes(b"".join([header, *output_parts, *draw_ranges, data[source["verts_at"]:]]))
