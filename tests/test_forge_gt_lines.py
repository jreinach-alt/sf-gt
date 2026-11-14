"""forge_gt (SUPERFORGE GT) — rivals that follow baked lines (the spike).

runtime: about twelve minutes (one race start and five short races on the
emulator, two of them forked once per console region).

On GRAND CIRCUIT (FGT_LN_TRACK) the build bakes four lines, each with its own
speed profile (tools/fgt/lines_bake.py), and the rivals FOLLOW them
(engine/features/fgt_race/fgt_lines.asm): a station and a fraction of one,
the line, an offset from it that a baked S-curve takes back to nothing, and
passes made by moving onto another line. Every other circuit keeps the
steering AI. What these tests read, and why it is the output:

  * the lines on the circuit's own floor — the map and surface table the ROM
    includes, with any surface patch counted as the grass it was drawn as;
  * every rival's world position, every tick, against the line point the
    blob's own bytes put it at (the kernel's arithmetic, repeated in
    Python), and the floor under it;
  * a rival the player shoves off its line: its heading tick by tick against
    its line's, its offset, its speed;
  * the order of the rivals along the lap (passes), their boxes (contact)
    and the floor under them while it changes;
  * every car's whole state, tick by tick, on an NTSC and a PAL console.
"""
import json
import math
import os
import struct
import subprocess
import sys
from pathlib import Path

import pytest

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))
sys.path.insert(0, str(SUPERFORGE / "tools" / "fgt"))

import fgt_drive as D  # noqa: E402
from fgt_drive import Session, W  # noqa: E402

BAKED_EVENT = 5          # STREET CUP 3: GRAND CIRCUIT
PLAIN_EVENT = 0          # ROOKIE CUP 1: SUNSET BAY, no baked lines


@pytest.fixture(scope="module", autouse=True)
def built():
    D.build()


def s16(v):
    return v - 65536 if v >= 32768 else v


# ---- the kernel's arithmetic, from the blob's own bytes -------------------
class Lines:
    def __init__(self):
        import lines_model as LM
        self.eq = LM.equates(D.GEN / "fgt_lines.inc")
        self.blob = (D.ASSETS / "fgt_lines.bin").read_bytes()

    def w(self, sec, i):
        return struct.unpack_from("<H", self.blob, self.eq[f"FGT_LN_OFF_{sec}"] + 2 * i)[0]

    def d(self, line, i):
        """the line's offset at station i, quarter texels"""
        v = self.blob[self.eq[f"FGT_LN_OFF_D{line}"] + i]
        return v - 256 if v >= 128 else v


def dn(d, n):
    """fgtl_dn: (|d| * |n|) >> 6 signed — d quarter texels, n 8.8."""
    d, n = s16(d & 0xFFFF), s16(n & 0xFFFF)
    neg = (d < 0) != (n < 0)
    md, mn = abs(d), abs(n)
    r = md << 2 if mn >= 256 else (md * mn) >> 6
    return -r if neg else r


def fmul(d, f):
    """fgtl_fmul: (d * f) >> 8 toward zero, |d| < 512, f 0..255."""
    d = s16(d & 0xFFFF)
    m = abs(d)
    r = (((m & 255) * f) >> 8) + (f if m & 256 else 0)
    return -r if d < 0 else r


def expected_place(L, car):
    """Where fgtl_station + fgtl_place put a follower: (x, fx, y, fy)."""
    i, sf, line, lat = car["ST"], car["SF"], car["LN"], s16(car["LAT"])
    cx = [L.w("CX", i + k) for k in range(3)]
    cy = [L.w("CY", i + k) for k in range(3)]
    u0x, u0y = (cx[1] - cx[0]) & 0xFFFF, (cy[1] - cy[0]) & 0xFFFF
    u1x, u1y = (cx[2] - cx[1]) & 0xFFFF, (cy[2] - cy[1]) & 0xFFFF
    nx, ny = (-u0y) & 0xFFFF, u0x
    ndx, ndy = (u0y - u1y) & 0xFFFF, (u1x - u0x) & 0xFFFF
    d0, d1 = L.d(line, i), L.d(line, i + 1)
    qx = (cx[0] + dn(d0, nx)) & 0xFFFF
    qy = (cy[0] + dn(d0, ny)) & 0xFFFF
    qdx = (cx[1] + dn(d1, -s16(u1y)) - qx) & 0xFFFF
    qdy = (cy[1] + dn(d1, u1x) - qy) & 0xFFFF
    f = sf >> 4
    x = (qx + fmul(qdx, f)) & 0xFFFF
    y = (qy + fmul(qdy, f)) & 0xFFFF
    if lat:
        nfx = (nx + fmul(ndx, f)) & 0xFFFF
        nfy = (ny + fmul(ndy, f)) & 0xFFFF
        lq = lat >> 6                         # quarter texels (arithmetic)
        x = (x + dn(lq, nfx)) & 0xFFFF
        y = (y + dn(lq, nfy)) & 0xFFFF
    return x >> 4, (x & 15) << 4, y >> 4, (y & 15) << 4


# ---------------------------------------------------------------------------
def test_every_line_is_on_the_tarmac_with_a_margin():
    """The bake's own check, on the circuit's own floor: every texel along
    every line, and six texels either side of it, on road, kerb, start or
    pit — never grass, sand or a wall — with GRAND CIRCUIT's surface patch
    (grass that drives as road beside two bends) counted as grass. And each
    line is smooth: it never drifts across the road faster than 0.12 texel
    a texel (7 degrees)."""
    import lines_bake as LB
    for t in LB.BAKED:
        b = LB.bake(t)
        surf = LB.check_surface(t, b.cl, b.g)
        for name, (bad, tot, where) in surf.items():
            assert tot > 30000 and bad == 0, f"track {t} {name}: {bad} of {tot} samples off the tarmac, at {where}"
        for name, g in b.g.items():
            slope = max(abs(g[k + 1] - g[k]) for k in range(len(g) - 1)) / b.cl.ds
            assert slope < 0.12, f"track {t} {name}: crosses the road at {slope:.3f} texel a texel"


def test_an_inside_line_is_slower_through_a_fast_bend_than_the_centre_line_was():
    """The record's §8 limit: a rival holding the inside took the CENTRE
    line's advised speed through a tighter radius and ran wide onto the
    grass. Each baked line's speed comes from its own radius: through every
    bend, in the blob's bytes, the inside line's speed (in its own texels a
    tick: the code times its length per centre station) is no more than the
    reference car's limit for the inside line's radius, and below the
    centre line's advised speed there."""
    import numpy as np
    import lines_bake as LB
    L = Lines()
    b = LB.bake(LB.BAKED[0])
    cl = b.cl
    vcen = LB.TG.speed_profile(cl, LB.A_LAT, LB.A_BRAKE)
    checked = 0
    for a, e, sgn in LB.bends(cl):
        mid = ((a + e) // 2) % cl.n
        st = int(round(cl.s[mid] / (b.L / b.S))) % b.S
        r_c = 1.0 / abs(cl.k[mid])
        if r_c > 250 or (e - a) * cl.ds < 100:
            continue                                 # (the chicane's 50-texel flicks: no room)
        off = L.d(0, st) / 4.0                       # INSIDE, texels, + right
        inside = off * sgn                           # toward the bend's inside
        assert inside > 6, f"bend at s {cl.s[mid]:.0f}: the inside line is only {inside:.1f} inside"
        r_line = r_c - inside
        code = L.blob[L.eq["FGT_LN_OFF_V0"] + st // 2]
        v_phys = code / 32.0 * (r_line / r_c)
        assert v_phys <= math.sqrt(LB.A_LAT * r_line) + 0.05, \
            f"bend R {r_c:.0f}: the inside line runs {v_phys:.2f} texels a tick, its limit is " \
            f"{math.sqrt(LB.A_LAT * r_line):.2f}"
        assert v_phys < vcen[mid] - 0.05, \
            f"bend R {r_c:.0f}: the inside line ({v_phys:.2f}) is not slower than the centre line ({vcen[mid]:.2f})"
        checked += 1
    assert checked >= 10, f"only {checked} bends checked"


def test_rivals_drive_exactly_where_their_lines_are():
    """Twenty-five seconds of STREET CUP 3 from the green, the sweep's
    driver in the pack: every tick, every rival's world position (whole
    texels and fraction) is the point the blob's bytes give for its station,
    fraction, line and offset — the kernel's arithmetic repeated in Python
    (within a texel on a tick a contact pushed it, after the kernel placed
    it). On its line it is on the road: the floor under it is never grass,
    sand or a wall. And the circuit is the one with lines: US_BAKED is set."""
    import field_sweep as FS
    L = Lines()
    with Session() as s:
        D.on_grid(s, event=BAKED_EVENT, model=0, settle=1)
        assert s.u16("US_BAKED", "race") == 1
        track = D.Track(s.u8("US_TRACK"))
        path = s.g.load_path(s.u8("US_TRACK"))
        state = {"side": 0, "hold": 0, "flip": 0}
        while s.g.race("US_PHASE") == 0:
            s.m.advance(1)
        exact = pushed = online = 0
        for _ in range(25 * 60):
            pad, _ = FS.pad_for(s.g, s.g.cars(), path, state)
            s.m.advance(1, pad1=pad)
            for c in s.g.cars()[1:]:
                want = expected_place(L, c)
                got = (c["X"], c["FX"], c["Y"], c["FY"])
                if got == want:
                    exact += 1
                else:
                    assert c["HIT"] > 0 and abs(got[0] - want[0]) <= 1 and abs(got[2] - want[2]) <= 1, \
                        f"a rival at station {c['ST']} line {c['LN']} offset {s16(c['LAT'])}: at {got}, its line says {want}"
                    pushed += 1
                if c["LAT"] == 0 and c["HIT"] == 0:
                    online += 1
                    sf = track.surface(c["X"], c["Y"])
                    assert not 2 <= sf <= 4, f"a rival on its line at ({c['X']}, {c['Y']}) is on surface {sf}"
        # (the start, with the player in the pack: about one rival-tick in
        # twenty is a contact's, measured)
        assert exact > 0.85 * 5 * 25 * 60 and online > 0.5 * 5 * 25 * 60, (exact, pushed, online)


def test_a_circuit_without_lines_keeps_the_steering_rivals():
    """ROOKIE CUP 1 (SUNSET BAY, no baked lines): US_BAKED is clear, and over
    five seconds of the race no rival's follower fields change (nothing
    follows a line there: they are a previous race's leftovers, never read)
    while every rival moves off the grid under the physics."""
    import play
    with Session() as s:
        D.on_grid(s, event=PLAIN_EVENT, model=0, settle=1)
        assert s.u16("US_BAKED", "race") == 0
        while s.g.race("US_PHASE") == 0:
            s.m.advance(1)
        follower = play.FIELDS[play.FIELDS.index("ST"):]
        before = [{f: c[f] for f in follower} for c in s.g.cars()[1:]]
        s.m.advance(300, pad1={"b": True})
        for b, c in zip(before, s.g.cars()[1:]):
            assert {f: c[f] for f in follower} == b, "a follower field changed on a circuit without lines"
            assert c["SPD"] > 256, "a rival on SUNSET BAY is not moving"


@pytest.fixture(scope="module")
def knocks():
    import lines_watch as LW
    return {w: LW.knock(BAKED_EVENT, w) for w in ("straight", "bend")}


@pytest.mark.parametrize("where", ["straight", "bend"])
def test_a_rival_shoved_off_its_line_eases_back_and_keeps_its_speed(knocks, where):
    """The owner: "a car knocked off course needs to continue to accelerate
    forward and nudge its way back into its line, it shouldn't make hard
    unnatural turns." The player is put alongside rival 3 on GRAND
    CIRCUIT's back straight, and in its R 200 right-hander, and steers into
    it until the contact has pushed it (or for four seconds). From the tick
    the rival is free: it is back on its line within six seconds; its heading
    never moves against its line's by more than a degree in a tick (the
    rejoin's S-curve, not a steer), its offset never crosses the road faster
    than 0.16 texel a texel of travel (the FIRM curve's steepest is 0.13), it
    is never more than eight degrees off its
    line's (the FIRM curve's steepest is atan 0.13, 7.4 degrees), and never
    turns in a tick more than a degree beyond what its line itself turns
    there; and its speed never falls while it is under its pace and on
    the road (it keeps accelerating; it only slows where its line's pace
    does, or where grass drags it as it drags every car)."""
    k = knocks[where]
    assert k["pushed"], f"{where}: the player never moved the rival"
    assert k["max_lat"] >= 2.0, f"{where}: the push moved it only {k['max_lat']:.2f} texels"
    assert k["ticks_to_line"] is not None and k["ticks_to_line"] < 360, \
        f"{where}: not back on its line ({k['ticks_to_line']})"
    assert k["max_slope"] <= 0.16, f"{where}: crossed the road at {k['max_slope']:.3f} texel a texel"
    assert k["max_off_line_step_deg"] <= 1.0, f"{where}: a {k['max_off_line_step_deg']:.2f} degree jerk"
    assert k["max_off_line_deg"] <= 8.0, f"{where}: {k['max_off_line_deg']:.2f} degrees off its line"
    assert k["max_turn_deg"] <= k["max_line_turn_deg"] + 1.0, \
        f"{where}: turned {k['max_turn_deg']:.2f} degrees in a tick (its line {k['max_line_turn_deg']:.2f})"
    assert not k["unasked_drops"], f"{where}: slowed under its pace: {k['unasked_drops'][:5]}"


def test_passes_are_made_on_another_line_without_touching():
    """The player parked off the circuit (field_sweep.py --parked), GRAND
    FINAL's pole car is made slow (its top speed cut to 3.5 texels a tick at
    the green) so the field behind must get by it. Every rival that does —
    an order change along the lap that holds two seconds — passes without
    the two cars' boxes ever overlapping (fgtr_collide's own test) from ten
    seconds before to two after, and without either on grass, sand or a wall
    then; the kernel counts its own passes (US_PASSN, each counted when the
    passer is back on its line), at least one; and no two rivals touch at
    all. (The slowed car is still quick through the bends on the inside line,
    so the order changes many times, mostly on lines already apart.)"""
    import lines_watch as LW
    r = LW.watch(11, "parked", laps=1, slow_car=5, slow_top=3 * 256 + 128, pass_window=True)
    assert len(r["passes"]) >= 3, f"only {len(r['passes'])} changes of order"
    assert r["passn"] >= 1, "no follower made a pass on another line"
    assert r["touch_rr"] == 0, f"rivals touched for {r['touch_rr']} ticks"
    for p in r["passes"]:
        assert not p["touched"], f"pass {p}: the two cars touched"
        assert not p["offroad"], f"pass {p}: off the road"


@pytest.fixture(scope="module")
def regions():
    out = {}
    for region in ("ntsc", "pal"):
        env = dict(os.environ, SF_REGION=region)
        r = subprocess.run([sys.executable, str(SUPERFORGE / "tests" / "fgt_lines_probe.py")],
                           cwd=SUPERFORGE, env=env, capture_output=True, text=True)
        line = [ln for ln in r.stdout.splitlines() if ln.startswith("FGTLN ")]
        assert r.returncode == 0 and line, f"{region} probe failed:\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}"
        out[region] = json.loads(line[-1][6:])
    return out


def test_a_baked_race_is_tick_for_tick_the_same_on_either_console(regions):
    """The followers' rules are the tick's, not the frame's (a pass is looked
    at on the car's turn of the race tick count): every car's whole state
    (but CF_PROG, measured on a different tick of a PAL two-tick frame by
    design), the pass count, at every race tick both consoles ended a frame
    on, over fifteen seconds of STREET CUP 3 with the player driving into
    the pack — identical."""
    n, p = regions["ntsc"]["ticks"], regions["pal"]["ticks"]
    common = sorted(set(n) & set(p), key=int)
    assert len(common) > 600, f"only {len(common)} ticks in common"
    bad = [t for t in common if n[t] != p[t]]
    assert not bad, f"the consoles' races differ from tick {bad[0]} on ({len(bad)} of {len(common)})"
    assert regions["ntsc"]["contacts"] > 0, "the player never touched a rival: the bump path was not driven"
