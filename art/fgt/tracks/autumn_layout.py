#!/usr/bin/env python3
"""autumn_layout.py — SUPERFORGE GT circuit 8, MAPLE KNOT: the centre line.

The knot is a closed meander: six east-west rows cross one north-south line
(the viaduct), tied at their ends so that two of the turns WRAP another turn —
on the east the Sickle sweeps round the outside of hairpin five, on the west
the last corners run round the outside of hairpin two. No row crosses another
(newtracks_spec D3): from the driver's seat there is always another leg of the
ribbon just over the hedge, and the viaduct's shadow keeps coming.

Its control points are not round numbers — a 214-degree bulb's tangent points
and the 2:3 diagonals of the esses fall where the trigonometry puts them — so
they are BUILT here from the design numbers, exactly on the lattice slopes
(trackgeom.lattice_directions then leaves the polygon as drawn), and both
track_defs.py (the points) and theme_autumn.py (where the viaduct stands,
which row is which) read this one module.

The lap, clockwise from the start line (rows numbered from the north):
  row 1  the start straight, east, under the viaduct ............ hairpin one
  row 2  west, under the viaduct, THE KINK (a step of 64) ....... hairpin two:
         a 214-degree left that throws the car up into
  row 3  THE ORCHARD ESSES, four linked bends east, then under the
         viaduct ................................................ THE SICKLE:
         a right that opens at R 400 and closes to R 88 round hairpin five
  row 6  west, under the viaduct ................................ hairpin four:
         a flick left, then a 214-degree right bulb
  row 5  east, under the viaduct ................................ hairpin five
  row 4  THE LONG RETURN, west, under the viaduct, and the two last corners
         (R 136, R 200) round hairpin two onto the start straight.
"""
from __future__ import annotations

import math

BAND = 64                  # the viaduct's shadow: this many texels of x from V
A23 = math.degrees(math.atan2(2.0, 3.0))       # 33.69: the esses' diagonals
A13 = math.degrees(math.atan2(1.0, 3.0))       # 18.43: the kink's


def _t(r, deg):
    """tangent length of a fillet of radius r turning deg degrees."""
    return r * math.tan(math.radians(deg) / 2.0)


def knot(xA=1280.0, y1=1520.0, R1=88.0, k=64.0, kr=160.0, Rb=104.0, Re=104.0, h=160.0,
         d=80.0, lead=88.0, crest=176.0, D=240.0, R5=88.0, Rk=128.0, Rf=160.0,
         sick=(400.0, 400.0, 136.0, 88.0), g56=176.0, xH4=1440.0, gw=176.0,
         sgap=200.0, Rw=(136.0, 200.0)):
    """the control polygon from the design numbers:
      xA     the west end of hairpin two's bulb; y1 the start straight
      R1     hairpin one; R5 hairpin five (rows R1 + R1, R5 + R5 apart)
      k, kr  the kink: row 2 steps k south over 3k (slope 1/3), fillets kr
      Rb     hairpin two's bulb; Re, h, d the esses: radius, the crest-to-
             trough height, the last drop; crest: how far their crests'
             control points lie south of row 2
      lead   straight left between the esses and the viaduct's shadow
      D      from the shadow's east edge to where hairpins one and five turn in
      sick   the Sickle's four 45-degree fillets; sgap: its southbound line,
             east of hairpin five's apex
      Rf, Rk hairpin four: the flick's fillet and the bulb; g56 rows 5 and 6
      xH4    the west end of hairpin four's bulb; gw the west leg, west of xA
      Rw     the two last corners."""
    y2e = y1 + 2 * R1
    y2w = y2e + k
    yc = y2e + crest                           # the esses' crests (control points)
    yt = yc + h                                # ...and troughs
    y3 = yc + d                                # row 3 under the viaduct
    # hairpin two: west -> south -> east -> north-east
    pa, pb = (xA, y2w), (xA, y2w + 2 * Rb)
    pc = (xA + Rb + _t(Rb, A23), y2w + 2 * Rb)
    rise = pc[1] - yc
    b1 = (pc[0] + 1.5 * rise, yc)
    b2 = (b1[0] + 1.5 * h, yt)
    b3 = (b2[0] + 1.5 * h, yc)
    b4 = (b3[0] + 1.5 * d, y3)
    V = math.ceil((b4[0] + _t(Re, A23) + lead) / 8.0) * 8.0
    xE = V + BAND + D                          # where hairpins one and five turn in
    k1 = (xA + Rb + _t(kr, A13) + 3 * k + 8.0, y2e)
    k2 = (k1[0] - 3 * k, y2w)
    sag = Re * (1.0 / math.cos(math.radians(A23)) - 1.0)
    y4 = math.ceil((yt - sag + 176.0) / 8.0) * 8.0
    y5 = y4 + 2 * R5
    y6 = y5 + g56
    r1, r2, r3, r4 = sick
    a = _t(r1, 45) + _t(r2, 45)
    c = _t(r3, 45) + _t(r4, 45)
    q = math.sqrt(0.5)
    b = (y6 - y3) - (a + c) * q
    assert b >= _t(r2, 45) + _t(r3, 45) - 1e-6, "the Sickle does not fit its rows"
    xS = xE + R5 + sgap
    s0, s1 = (xS - a * q, y3), (xS, y3 + a * q)
    s2, s3 = (xS, s1[1] + b), (xS - c * q, y6)
    # hairpin four: west -> south-west -> west -> north -> east
    q3, q2 = (xH4, y5), (xH4, y5 + 2 * Rk)
    q1 = (xH4 + Rk + _t(Rk, A23), y5 + 2 * Rk)
    drop = q1[1] - y6
    q0 = (q1[0] + 1.5 * drop, y6)
    xw = xA - gw
    pts = [
        (xw, y1, Rw[1]),                          # 0 the last corner, onto the start straight
        (xE + R1, y1, R1), (xE + R1, y2e, R1),    # 1 2 hairpin one: the heavy stop
        (k1[0], k1[1], kr), (k2[0], k2[1], kr),   # 3 4 the kink
        (pa[0], pa[1], Rb), (pb[0], pb[1], Rb), (pc[0], pc[1], Rb),      # 5 6 7 hairpin two
        (b1[0], b1[1], Re), (b2[0], b2[1], Re),   # 8 9 the Orchard esses: crest, trough,
        (b3[0], b3[1], Re), (b4[0], b4[1], Re),   # 10 11 crest, and down to row 3
        (s0[0], s0[1], r1), (s1[0], s1[1], r2),   # 12 13 the Sickle: opens ...
        (s2[0], s2[1], r3), (s3[0], s3[1], r4),   # 14 15 ... and closes
        (q0[0], q0[1], Rf),                       # 16 hairpin four: the flick
        (q1[0], q1[1], Rk), (q2[0], q2[1], Rk), (q3[0], q3[1], Rk),      # 17 18 19 its bulb
        (xE + R5, y5, R5), (xE + R5, y4, R5),     # 20 21 hairpin five, inside the Sickle
        (xw, y4, Rw[0]),                          # 22 the end of the long return
    ]
    return dict(pts=pts, V=V, band=BAND, rows=dict(y1=y1, y2e=y2e, y2w=y2w, y3=y3, y4=y4,
                                                   y5=y5, y6=y6, yc=yc, yt=yt),
                xw=xw, xA=xA, xE=xE, xS=xS, xH4=xH4)


KNOT = knot()
