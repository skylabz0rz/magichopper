from math import atan2, cos, dist, pi, sin, tau
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from mesh import Model

ROOT = Path(__file__).resolve().parent
PACKAGE = ROOT / "magic_hopper"
PIVOT = (0, 1.88, 1.15)
TAIL, HEAD, RADIUS = 1.15, 10.95, 0.19
SEGMENTS = 88

ORANGE = "cc631d"
AMBER = "f09a32"
STEEL = "37434e"
DARK = "22282e"
SILVER = "929e9d"
RUBBER = "272b2d"

TRACK_X = 1.30
# The track contact plane is 0.30 m below the original chassis datum.
TRACK_GROUND = -.30
SHOES_PER_SIDE = 52
DRILL_Z = -3.06


def track_dimensions(extractor):
    # Half the distance between end wheels, contact radius, and full shoe width.
    return (2.53, .60, .96) if extractor else (2.30, .55, .90)


def track_path(extractor=False):
    end, contact_radius, _ = track_dimensions(extractor)
    axle = TRACK_GROUND + contact_radius
    radius = contact_radius - .048
    # Points are (z, y), ordered forward along the ground run.
    rear = [(-end - radius*sin(pi*i/16),
             axle + radius*cos(pi*i/16)) for i in range(17)]
    front = [(end + radius*sin(pi*i/16),
              axle - radius*cos(pi*i/16)) for i in range(17)]
    return rear + front


def track_shoes(extractor=False):
    points = track_path(extractor)
    edges = [(a, b, dist(a, b)) for a, b in zip(points, points[1:] + points[:1])]
    pitch = sum(length for _, _, length in edges) / SHOES_PER_SIDE
    for i in range(SHOES_PER_SIDE):
        phase = (i + .5) * pitch
        along = phase
        for (z, y), (end_z, end_y), length in edges:
            if along <= length:
                dz, dy = end_z - z, end_y - y
                yield i, phase, z + along*dz/length, y + along*dy/length, -atan2(dy, dz)
                break
            along -= length


def rollers(extractor=False):
    end, radius, _ = track_dimensions(extractor)
    y = TRACK_GROUND + radius
    for name, z in (("sprocket", -end), ("idler", end)):
        yield name, z, y, radius - .074
    road = radius * .59
    for i in range(6):
        yield f"road_{i}", (i - 2.5) * (2*end / 7), TRACK_GROUND + .073 + road, road
    for i in range(2):
        yield f"return_{i}", (i - .5) * end, y + radius - .19, .12


def running_gear(m, extractor):
    end, radius, _ = track_dimensions(extractor)
    axle = TRACK_GROUND + radius
    for side in (-1, 1):
        x = side * TRACK_X
        m.box((x-.13, axle-.08, -end), (x+.13, axle+.12, end), STEEL)
        m.box((x-.17, axle+.06, -end+.2), (x+.17, axle+.15, end-.2), ORANGE)
        rail_x = side * .79
        m.box((rail_x-.11, .40, -2.67), (rail_x+.11, .75, 1.90), STEEL)
        for z in (-1.38, 1.38):
            m.bar((rail_x, .56, z), (x, axle+.06, z), .10, DARK, 12)


def crawler(m, side, suffix, extractor=False):
    x = side * TRACK_X
    shoes = list(track_shoes(extractor))
    half_shoe = (shoes[1][1] - shoes[0][1]) * .47
    for i, _, z, y, angle in shoes:
        # Local +z follows the belt and local -y faces the ground on the bottom run.
        m.part(f"shoe_{suffix}_{i:02}", (x, y, z), "body", rotation_x=angle)
        w = track_dimensions(extractor)[2] / 2
        m.box((x-w, y-.022, z-half_shoe), (x+w, y+.022, z+half_shoe), STEEL)
        m.box((x-w+.014, y-.048, z-.019), (x+w-.014, y-.019, z+.019), "626b70")
        for dx in (-.19, .19):
            m.box((x+dx-.036, y+.018, z-.065), (x+dx+.036, y+.050, z+.065), DARK)
    for name, z, y, r in rollers(extractor):
        m.part(f"{name}_{suffix}", (x, y, z), "body")
        m.bar((x-.19, y, z), (x+.19, y, z), r, DARK, 32)
        face = x + side*.19
        m.bar((face, y, z), (face+side*.023, y, z), r*.84, AMBER, 32)
        m.bar((face+side*.023, y, z), (face+side*.06, y, z), r*.36, STEEL, 16)
        if name in ("sprocket", "idler"):
            for i in range(8):
                angle = tau*i/8
                by, bz = y+r*.61*cos(angle), z+r*.61*sin(angle)
                m.bar((face+side*.02, by, bz), (face+side*.04, by, bz), .018, SILVER, 6)
        if name == "sprocket":
            for i in range(14):
                a = tau*i/14
                def tooth(point):
                    dx, dy, dz = point
                    return x+dx, y+dy*cos(a)-dz*sin(a), z+dy*sin(a)+dz*cos(a)
                m.box((-.12, r-.014, -.022), (.12, r+.015, .022), STEEL, tooth)


def beacon(m):
    m.part("beacon_rotor",(0,4.17,-2.08),"body",(0,1,0))
    # A bright reflector and amber back are visible through a full rotation.
    rings = [(4.04,.17),(4.10,.18),(4.25,.165),(4.29,.12),(4.30,.01)]
    for (a,r), (b,s) in zip(rings,rings[1:]):
        for i in range(36):
            t,u = i*tau/36,(i+1)*tau/36
            color = "ffed61" if i < 8 else ("ffbc24" if i < 18 else "c87a16")
            m.face([(r*cos(t),a,-2.08+r*sin(t)),(s*cos(t),b,-2.08+s*sin(t)),
                    (s*cos(u),b,-2.08+s*sin(u)),(r*cos(u),a,-2.08+r*sin(u))],color)


def umbrella(m):
    cx, cz = 1.15, -.06
    # Mount on the seat side of the front bin wall; keep the hem above its top rail.
    shoulder = (1.65, 3.43, -.21)
    crown = (cx, 3.78, cz)
    m.box((1.58, .76, -.28), (1.72, .88, -.14), STEEL)
    m.bar((1.65, .84, -.21), shoulder, .036, STEEL, 16)
    m.bar(shoulder, crown, .032, SILVER, 12)
    m.bar((1.65, 3.21, -.21), (1.40, 3.605, -.135), .018, SILVER, 10)

    def fabric(radius, y, angle):
        return (cx + radius*cos(angle), y, cz + .82*radius*sin(angle))

    for i in range(8):
        a, b = tau*i/8, tau*(i+1)/8
        mid = (a+b)/2
        color = "237f80" if i % 2 == 0 else "f4dfb3"
        ridge = fabric(.46, 3.74, a)
        fold = fabric(.49, 3.71, mid)
        next_ridge = fabric(.46, 3.74, b)
        hem = fabric(.83, 3.56, a)
        scallop = fabric(.79, 3.52, mid)
        next_hem = fabric(.83, 3.56, b)
        for panel in ([crown, ridge, fold], [crown, fold, next_ridge],
                      [ridge, hem, scallop, fold], [fold, scallop, next_hem, next_ridge]):
            m.face(panel[::-1], color)
            m.face(panel, color)
        m.bar((cx, 3.75, cz), (hem[0], hem[1]-.01, hem[2]), .012, SILVER, 8)
    m.bar(crown, (cx, 3.84, cz), .043, AMBER, 16)


def telescoping_drill(m, extractor):
    # Keep the rear bit visible as it descends. The extraction model has physical cutting teeth.
    for x in (-.37, .37):
        m.bar((x, 3.48, -2.16), (x, 3.48, DRILL_Z), .095, ORANGE, 8)
        m.bar((x, .76, -2.62), (x, 3.42, DRILL_Z), .050, STEEL, 8)
    m.box((-.42, 3.36, DRILL_Z-.26), (.42, 3.54, DRILL_Z+.26), ORANGE)
    m.bar((0, 2.70, DRILL_Z), (0, 3.43, DRILL_Z), .190, DARK, 24)
    m.bar((0, 2.70, DRILL_Z), (0, 2.80, DRILL_Z), .215, AMBER, 24)

    for name, bottom, top, radius, color in (
            ("drill_outer", 2.62, 3.48, .157, SILVER),
            ("drill_inner", 2.34, 3.38, .131, STEEL)):
        m.part(name, (0, top, DRILL_Z), "body")
        m.bar((0, bottom, DRILL_Z), (0, top, DRILL_Z), radius, color, 24)
        m.bar((0, bottom, DRILL_Z), (0, bottom+.06, DRILL_Z), radius+.014, AMBER, 24)

    if extractor:
        m.part("carriage", (0, 2.99, DRILL_Z))
        m.bar((0, 2.95, DRILL_Z), (0, 3.05, DRILL_Z), .135, AMBER, 20)
        m.box((-.66, 2.87, DRILL_Z-.15), (.66, 3.08, DRILL_Z+.15), ORANGE)
        for cx in (-.49, .49):
            m.bar((cx, 2.83, DRILL_Z), (cx, 3.12, DRILL_Z), .18, DARK, 24)
        drill_rotor(m, "auger", -.49, 1, True)
        drill_rotor(m, "auger_right", .49, -1, True)
    else:
        drill_rotor(m, "auger", 0, 1, False)


def drill_rotor(m, name, cx, hand, extractor):
    m.part(name, (cx, 3.03, DRILL_Z), None if extractor else "body", (0, 1, 0))
    m.bar((cx, 1.81, DRILL_Z), (cx, 3.15, DRILL_Z), .106, SILVER, 24)
    if extractor:
        for i in range(3):
            angle = i * tau / 3

            def cutter_point(point):
                radial, height, lead = point
                return (cx + hand*(radial*sin(angle) + lead*cos(angle)), height - .32*lead,
                        DRILL_Z + radial*cos(angle) - lead*sin(angle))

            m.box((.04, 1.76, -.08), (.34, 1.84, .08), STEEL, cutter_point)
            m.box((.21, 1.735, -.08), (.45, 1.79, .13), SILVER, cutter_point)
    for i in range(20):
        a, b = tau*i/20, tau*(i+1)/20
        m.face([(cx, 1.70, DRILL_Z), (cx+.106*cos(a), 1.82, DRILL_Z+.106*sin(a)),
                (cx+.106*cos(b), 1.82, DRILL_Z+.106*sin(b))], STEEL)

    def flight(t, radius, thickness):
        return (cx+hand*radius*cos(t), 2.61-t/(2.25*tau)*.80+thickness, DRILL_Z+radius*sin(t))
    for i in range(90):
        a, b = i*tau/40, (i+1)*tau/40
        r = .32 - .18 * max(0.0, (i-74)/16)
        s = .32 - .18 * max(0.0, (i-73)/16)
        low = [flight(a,.106,0), flight(b,.106,0), flight(b,s,0), flight(a,r,0)]
        high = [flight(a,.106,.035), flight(b,.106,.035), flight(b,s,.035), flight(a,r,.035)]
        m.face(low, STEEL)
        m.face(high[::-1], SILVER)
        m.face([low[2], low[3], high[3], high[2]], AMBER)


def operator_station(m):
    # Dirt Town's Sit clip rests on a surface about 0.94 m above the pose origin.
    m.part("operator_seat", (1.15, .83, -.06), "body")
    m.box((.82, 1.63, -.34), (1.48, 1.67, .25), AMBER)
    m.box((.83, 1.67, -.33), (1.47, 1.77, .25), "39424a")
    m.box((.83, 1.66, -.40), (1.47, 2.37, -.28), "39424a")
    for side, sign in (("left", 1), ("right", -1)):
        arm = 1.15 + sign * .30
        m.bar((arm, 1.72, -.19), (arm, 1.99, -.19), .028, STEEL, 12)
        m.box((arm-.040, 1.97, -.25), (arm+.040, 2.025, .14), DARK)
    for side, sign in (("left", 1), ("right", -1)):
        x = 1.15 + sign * .26
        lever = "lever_" + side
        m.part(lever, (x, 1.71, .30), "body")
        m.bar((x, 1.73, .30), (x, 2.06, .34), .023, SILVER, 10)
        m.bar((x, 2.03, .336), (x, 2.15, .35), .039, DARK, 16)
        m.part(lever + "_grip", (x, 2.09, .343), lever)
        m.part(lever + "_grip_up", (x, 2.14, .349), lever)
        m.part(lever + "_grip_back", (x + sign * .05, 2.09, .343), lever)
        m.part(lever + "_grip_thumb", (x - sign * .012, 2.14, .355), lever)

        x = 1.15 + sign * .17
        pedal = "footrest_" + side
        m.part(pedal, (x, 1.31, .34), "body")
        m.bar((x, .79, .40), (x, 1.29, .40), .028, STEEL, 8)
        m.box((x-.085, 1.27, .18), (x+.085, 1.31, .50), DARK)
        m.part(pedal + "_pad", (x, 1.31, .34), pedal)


def belt_rollers(tail, head, height, radius):
    # The top of each roller is tangent to the belt strand it supports.
    for kind, pitch, level, r in (("idler", .82, height+radius, radius*.35),
                                  ("return", 1.60, height-radius, radius*.32)):
        count = max(1, round((head-tail)/pitch))
        for i in range(count):
            yield kind, tail+(i+.5)*(head-tail)/count, level-r, r


def model(extractor=False):
    m = Model()
    m.part("body")
    running_gear(m, extractor)
    m.box((-1.72, .731, -2.67), (1.72, .79, 1.90), STEEL)
    m.box((-1.72, .75, -2.55), (-.75, 1.28, .86), ORANGE)
    for i in range(8):
        x = -1.66 + i*.109
        m.box((x, 1.28, -2.35), (x+.044, 1.31, .56), DARK)
    m.bar((0,.78,1.15),(0,1.25,1.15),.58,STEEL,48)
    m.bar((0,1.25,1.15),(0,1.35,1.15),.76,DARK,64)

    # Panel and seat clear of the belt, with two access treads below.
    m.box((.77, .77, -.36), (1.53, .86, .35), STEEL)
    m.box((.81, .85, -.32), (1.49, 1.63, .31), STEEL)
    m.box((1.09, .77, .70), (1.35, 1.34, .90), STEEL)
    m.box((.84, 1.32, .65), (1.65, 1.69, .95), ORANGE)
    m.box((.89, 1.69, .63), (1.64, 1.72, .91), DARK)
    for x, c in [(1.02,"577c45"), (1.26,"a2a3a2"), (1.51,"c33b32")]:
        m.bar((x, 1.72, .77), (x, 1.76, .77), .057, c, 12)
    # Two load-bearing stringers carry both treads back to bolted chassis plates.
    for z in (-.24, .32):
        m.box((1.61, .58, z-.085), (1.74, .78, z+.085), STEEL)
        m.bar((1.68, .70, z), (1.94, .295, z), .062, STEEL, 4)
        for y in (.62, .73):
            m.bar((1.735, y, z), (1.76, y, z), .024, SILVER, 6)
    for y, x in ((.34, 1.94), (.57, 1.80)):
        m.box((x-.16, y-.05, -.31), (x+.16, y, .39), STEEL)
        m.box((x+.13, y-.05, -.31), (x+.16, y+.006, .39), AMBER)
        for z in (-.22, -.06, .10, .26):
            m.box((x-.11, y, z), (x+.10, y+.009, z+.018), SILVER)
    for z in [-.60, .58]:
        m.bar((1.65, .79, z), (1.65, 2.10, z), .045, AMBER, 10)
    m.bar((1.65, 2.10, -.60), (1.65, 2.10, .03), .045, AMBER, 10)

    # Hopper shell and the decorative auger on its own render node.
    if extractor:
        # Sloping bin interior matches the native container, including the low outlet.
        bottom, rim, floor_y, rail_y, rear, front = .74, 1.55, 1.13, 3.16, -2.71, -.52
        m.box((-bottom, floor_y-.10, rear), (bottom, floor_y, front), STEEL)
        for side in (-1, 1):
            wall = [(side*bottom, floor_y, rear), (side*bottom, floor_y, front),
                    (side*rim, rail_y, front), (side*rim, rail_y, rear)]
            m.face(wall, STEEL)
            m.face(wall[::-1], ORANGE)
            m.bar((side*rim, rail_y, rear), (side*rim, rail_y, front), .055, AMBER)
            for z in (-2.54, -1.94, -1.34, -.72):
                m.bar((side*bottom, floor_y, z), (side*rim, rail_y, z), .045, AMBER)
        for z in (rear, front):
            wall = [(-bottom, floor_y, z), (bottom, floor_y, z), (rim, rail_y, z), (-rim, rail_y, z)]
            m.face(wall, ORANGE)
            m.face(wall[::-1], STEEL)
            m.bar((-rim,rail_y,z), (rim,rail_y,z), .055, AMBER)
    else:
        m.box((-.79, 1.16, -2.45), (.79, 1.50, -.49), STEEL)
        for side in [-1, 1]:
            inner = side*.47
            outer = side*.94
            wall = [(inner,1.47,-2.44),(inner,1.47,-.45),
                    (outer,2.42,-.45),(outer,2.42,-2.44)]
            m.face(wall, ORANGE)
            m.face(wall[::-1], STEEL)
            m.bar((outer, 2.42, -2.46), (outer, 2.42, -.45), .065, AMBER)
            for z in [-2.28, -1.78, -1.28, -.78]:
                m.bar((inner, 1.48, z), (outer, 2.38, z), .045, AMBER)
        m.box((-.94, 1.47, -2.48), (.94, 2.40, -2.37), ORANGE)
        m.box((-.91, 1.47, -.49), (.91, 2.38, -.38), ORANGE)
    m.box((-.59, 2.62, -.57), (.59, 2.76, 1.43), ORANGE)
    for x in [-.59, .59]:
        m.box((x-.04, 2.30, -.55), (x+.04, 2.65, .92), STEEL)
        m.bar((x, 2.74, -.59), (x, 2.74, 1.43), .047, AMBER)
    for x in [-.82, .82]:
        m.bar((x, .82, -2.08), (x, 3.49, -2.08), .078, STEEL)
    m.box((-.93, 3.37, -2.38), (.93, 3.62, -1.80), ORANGE)
    m.bar((0, 3.52, -2.08), (0, 3.96, -2.08), .27, DARK, 14)
    for y in (3.68,3.74,3.80,3.86):
        m.bar((0,y,-2.08),(0,y+.024,-2.08),.288,STEEL,32)
    for side in ([] if extractor else [-1,1]):
        for i in range(6):
            z = -2.30+i*.33
            m.bar((side*.935,2.34,z),(side*.968,2.34,z),.034,SILVER,6)
    umbrella(m)
    # Beacon pedestal stays on the frame.
    m.bar((0,3.94,-2.08),(0,4.05,-2.08),.21,DARK,36)
    if extractor:
        for x in (-.34, .34):
            m.bar((x, 3.14, -2.69), (x, 3.48, -2.83), .048, STEEL, 10)
            m.box((x-.035, 3.34, -2.89), (x+.035, 3.57, -1.51), ORANGE)
    if extractor:
        for _, z, y, r in belt_rollers(-2.80, -1.61, 3.46, .10):
            m.bar((-.34, y, z), (.34, y, z), r, SILVER, 16)
    telescoping_drill(m, extractor)
    beacon(m)
    operator_station(m)
    for side, suffix in ((1, "l"), (-1, "r")):
        crawler(m, side, suffix, extractor)
    m.part("turntable",(0,1.38,1.15))
    m.bar((0,1.35,1.15),(0,1.49,1.15),.71,AMBER,64)
    for i in range(24):
        t = tau*i/24
        x,z = .63*cos(t),1.15+.63*sin(t)
        m.bar((x,1.48,z),(x,1.52,z),.035,SILVER,6)
    for x in [-.62,.62]:
        m.bar((x,1.46,.96),(x,1.88,1.15),.13,ORANGE,8)
    m.bar((-.80,1.88,1.15),(.80,1.88,1.15),.17,STEEL,32)
    m.part("conveyor", PIVOT)
    for side in [-1,1]:
        x = side*.67
        for y in [1.44, 1.82]:
            m.bar((x, y, 1.12), (x, y, 10.99), .071, ORANGE)
        for i in range(10):
            z = 1.16+i*.98
            end = z+.98
            m.bar((x,1.44,z),(x,1.82,end),.039,STEEL)
            m.bar((x,1.44,end),(x,1.82,end),.032,STEEL)
        m.box((x-.06, 1.89, 1.03), (x+.06, 2.27, 2.87), AMBER)
        m.box((x-.06, 1.53, 10.59), (x+.06, 2.21, 11.36), STEEL)
    m.box((-.70, 1.42, 11.29), (.70, 2.22, 11.37), ORANGE)
    m.box((-.42, 1.33, 10.77), (.42, 1.42, 11.35), DARK)

    for _, z, y, r in belt_rollers(TAIL, HEAD, PIVOT[1], RADIUS):
        m.bar((-.66, y, z), (.66, y, z), r, SILVER, 16)

    for label, z in [("tail", TAIL), ("head", HEAD)]:
        m.part("main_"+label, (0, PIVOT[1], z), "conveyor")
        m.bar((-.67,PIVOT[1],z),(.67,PIVOT[1],z),RADIUS,STEEL,16)
        for side in [-1,1]:
            m.bar((side*.54,PIVOT[1],z),(side*.69,PIVOT[1],z),.13,SILVER,12)

    for i in range(SEGMENTS):
        m.part(f"main_{i:03d}", parent="conveyor")
        m.box((-.575,-.013,-.121),(.575,.013,.121),RUBBER)
        m.box((-.555,.011,-.020),(.555,.025,.020),DARK)
    if extractor:
        for label, z in (("tail", -2.80), ("head", -1.61)):
            m.part("collect_"+label, (0, 3.46, z), "body")
            m.bar((-.34, 3.46, z), (.34, 3.46, z), .10, STEEL, 16)
        for i in range(18):
            m.part(f"collect_{i:03d}", parent="body")
            m.box((-.30, -.012, -.075), (.30, .012, .075), RUBBER)
    return m


def loop_rig(name, part, tail, head, height, radius, segments, width):
    points = [[head+radius*sin(pi*i/16),height+radius*cos(pi*i/16),0] for i in range(17)]
    points += [[tail-radius*sin(pi*i/16),height-radius*cos(pi*i/16),0] for i in range(17)]
    points = [points[-1], *points[:-1]]  # Top run first, from tail to head.
    length = sum(dist(a,b) for a,b in zip(points,points[1:]+points[:1]))
    coords = ", ".join(f"[{z:.6f}, {y:.6f}, {x:.6f}]" for z,y,x in points)
    lines = [
        f'[loop.{name}]', f'parts = ["{part}"]', f'points = [{coords}]',
        f'length = {length:.6f}', f'segments = {segments}', 'thickness = 0.026', f'width = {width}',
    ]
    for i in range(segments):
        lines += ['', f'[[{name}_segment]]', f'node = "{name}_{i:03d}"', f'index = {i}']
    supports = [("plain", tail, height, radius), *belt_rollers(tail, head, height, radius),
                ("drive", head, height, radius)]
    for kind, z, y, r in supports:
        lines += ["", f"[[{name}_support]]", f"z = {z:.6f}", f"y = {y:.6f}",
                  f"r = {r:.6f}", f'kind = "{kind}"', "part = 0"]
    for label in ("tail", "head"):
        lines += ['', f'[[{name}_pulley]]', f'node = "{name}_{label}"', f'radius_m = {radius}']
    return lines


def belt_rig(package, extractor):
    lines = loop_rig("main", "conveyor", TAIL, HEAD, PIVOT[1], RADIUS, SEGMENTS, 1.15)
    if extractor:
        lines += [""] + loop_rig("collect", "body", -2.80, -1.61, 3.46, .10, 18, .60)
    points = track_path(extractor)
    length = sum(dist(a, b) for a, b in zip(points, points[1:] + points[:1]))
    coords = ", ".join(f"[{z:.6f}, {y:.6f}]" for z, y in points)
    lines += ["", "[path]", f"points = [{coords}]", f"length = {length:.6f}"]
    for side, suffix in ((1, "l"), (-1, "r")):
        for i, phase, *_ in track_shoes(extractor):
            lines += ["", "[[track]]", f'node = "shoe_{suffix}_{i:02}"',
                      f"side = {side}", f"phase_m = {phase:.6f}"]
        for name, _, _, radius in rollers(extractor):
            lines += ["", "[[wheel]]", f'node = "{name}_{suffix}"',
                      f"side = {side}", f"radius_m = {radius}"]
            if name.startswith("return_"):
                lines.append("carrier = true")
    (package / "hopper_rig.toml").write_text("\n".join(lines)+"\n", encoding="ascii")


if __name__ == "__main__":
    sys.path.insert(0, str(Path(sys.argv[1]) / "tools"))
    import dt_mesh

    for package, extractor in ((PACKAGE, False), (ROOT / "quarry_hopper", True)):
        package.mkdir(exist_ok=True)
        belt_rig(package, extractor)
        with TemporaryDirectory() as scratch:
            model(extractor).export(package / "hopper.mesh", dt_mesh, Path(scratch))
