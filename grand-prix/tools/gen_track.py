"""Generate Grand Prix verge data (road edges, kerbs, gravel) for a circuit.

Usage: python3 gen_track.py points.json out.json
points.json: list of [x, y] control points (closed loop, first point = start line).
Mirrors the game's Catmull-Rom smoothing (10 samples per segment) for checks,
and uses a denser sampling for the painted shapes.
"""
import json, math, sys
import numpy as np

HALF = 70.0          # half the 140-unit track width
KERB = 77.0          # kerb paint contour
GRAVEL_IN = 84.0     # gravel starts just past the kerb


def smooth(ctrl, n):
    P = np.array(ctrl, float)
    m = len(P)
    out = []
    for i in range(m):
        p0, p1, p2, p3 = P[(i - 1) % m], P[i], P[(i + 1) % m], P[(i + 2) % m]
        for s in range(n):
            t = s / n
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    return np.array(out)


def resample(pts, step):
    seg = np.diff(np.vstack([pts, pts[:1]]), axis=0)
    L = np.hypot(seg[:, 0], seg[:, 1])
    cum = np.concatenate([[0], np.cumsum(L)])
    total = cum[-1]
    s = np.arange(0, total, step)
    idx = np.searchsorted(cum, s, side="right") - 1
    t = (s - cum[idx]) / np.maximum(L[idx], 1e-9)
    return pts[idx] + seg[idx] * t[:, None], total


def frame(P):
    d = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    d /= np.hypot(d[:, 0], d[:, 1])[:, None]
    n = np.stack([-d[:, 1], d[:, 0]], 1)
    ang = np.arctan2(d[:, 1], d[:, 0])
    return d, n, ang


def curvature(P, ds, span=6):
    # Signed curvature from heading change over +-span samples.
    _, _, ang = frame(P)
    a = np.roll(ang, -span) - np.roll(ang, span)
    a = (a + np.pi) % (2 * np.pi) - np.pi
    return a / (2 * span * ds)


def runs(mask, minlen):
    """Circular runs of True as (start, length) index pairs."""
    N = len(mask)
    if mask.all():
        return [(0, N)]
    start = int(np.argmin(mask))  # begin scanning at a False
    out, i = [], 0
    while i < N:
        j = (start + i) % N
        if mask[j]:
            k = 0
            while k < N and mask[(j + k) % N]:
                k += 1
            if k >= minlen:
                out.append((j, k))
            i += k
        else:
            i += 1
    return out


def dilate(mask, r):
    m = mask.copy()
    for k in range(1, r + 1):
        m |= np.roll(mask, k) | np.roll(mask, -k)
    return m


def main():
    ctrl = json.load(open(sys.argv[1]))
    dense = smooth(ctrl, 24)
    ds = 4.0
    P, total = resample(dense, ds)
    N = len(P)
    _, n, _ = frame(P)
    k = curvature(P, ds)
    R = 1 / np.maximum(np.abs(k), 1e-6)

    # ── Checks ────────────────────────────────────────────────
    game = smooth(ctrl, 10)
    print(f"lap length {total:.0f}, min radius {R.min():.0f}")
    # Minimum distance between points far apart along the lap.
    step = 6
    Q = P[::step]
    M = len(Q)
    D = np.hypot(Q[:, None, 0] - Q[None, :, 0], Q[:, None, 1] - Q[None, :, 1])
    ii, jj = np.meshgrid(np.arange(M), np.arange(M), indexing="ij")
    gap = np.minimum(np.abs(ii - jj), M - np.abs(ii - jj)) * step * ds
    D[gap < 520] = 1e9
    a, b = np.unravel_index(np.argmin(D), D.shape)
    print(f"closest separate sections {D.min():.0f} at {Q[a].round()} / {Q[b].round()}")
    print("bounds", P.min(0).round(), P.max(0).round())

    # ── Road edges ────────────────────────────────────────────
    roads = [(P + n * HALF).round(1).tolist(), (P - n * HALF).round(1).tolist()]

    # ── Kerbs: inside of every real corner, outside of the tighter ones ──
    strips = []
    for side in (1, -1):
        # n points left of travel; k>0 means turning left (screen coords, y down).
        inside = (np.sign(k) == side)
        want = (inside & (R < 280)) | (~inside & (R < 170))
        want = dilate(want, 6)
        for s0, L in runs(want, 14):
            idx = [(s0 + i) % N for i in range(L)]
            pts = P[idx] + n[idx] * KERB * side
            strips.append(pts[::2].round(1).tolist())

    # ── Gravel: outside of corners, deepest at the apex ─────────
    sand = []
    outside_bend = R < 210
    sm = np.convolve(np.concatenate([outside_bend, outside_bend, outside_bend]).astype(float),
                     np.ones(25) / 25, "same")[N:2 * N] > 0.5
    for s0, L in runs(sm, 30):
        idx = np.array([(s0 + i) % N for i in range(L)])
        side = -np.sign(np.mean(k[idx]))           # outside of the bend
        # Extend past the exit, where cars run wide.
        ext = int(L * 0.35)
        idx = np.array([(s0 + i) % N for i in range(L + ext)])
        t = np.linspace(0, 1, len(idx))
        sev = np.clip(160 / np.maximum(R[idx], 1), 0.4, 1.5)
        depth = (40 + 45 * sev) * np.sin(np.pi * t) ** 0.6
        inner = P[idx] + n[idx] * GRAVEL_IN * side
        outer = P[idx] + n[idx] * (GRAVEL_IN + depth)[:, None] * side
        loop = np.vstack([inner[::2], outer[::-1][::2]])
        sand.append(loop.round(1).tolist())

    json.dump({"strips": strips, "sand": sand, "roads": roads}, open(sys.argv[2], "w"), separators=(",", ":"))
    print(f"strips {len(strips)}, sand {len(sand)}")


main()
