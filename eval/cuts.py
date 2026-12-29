"""Real pill pictures cut in two by script, laid on a surface with light, shadow, tilt, blur, noise and crumbs. The true areas are known.
python eval/cuts.py MEDISEG/32pills dev|test count"""
import json, sys, collections, pathlib, numpy as np, cv2; sys.path.insert(0, str(pathlib.Path(__file__).parent)); from real import run
def pills(B, part, per=14):
    j = json.load(open(B + "/annotations.json")); im = {i["id"]: i["file_name"] for i in j["images"]}; by = collections.defaultdict(list); rng = np.random.default_rng(5); out = []
    for a in j["annotations"]:
        if min(a["bbox"][2:]) >= 60 and a["segmentation"] and a["category_id"]: by[a["category_id"]].append(a)
    for c in sorted(by)[0 if part == "dev" else 1::2]:                                    # every other kind of pill is kept for the test
        n = 0
        for i in rng.permutation(len(by[c])):
            a = by[c][i]; x, y, w, h = map(int, a["bbox"])
            if min(x, y) < 3 or x + w > 636 or y + h > 636: continue
            I = cv2.imread(B + "/images/" + im[a["image_id"]]); m = np.zeros(I.shape[:2], np.uint8); cv2.fillPoly(m, [np.array(s, np.float32).reshape(-1, 2).round().astype(np.int32) for s in a["segmentation"]], 255); m = cv2.erode(m, np.ones((3, 3), np.uint8)); p, q = I[y:y + h + 1, x:x + w + 1], m[y:y + h + 1, x:x + w + 1]; hu = cv2.convexHull(cv2.findNonZero(q))
            if (q > 0).sum() < 1500 or (q > 0).sum() / cv2.contourArea(hu) < .92: continue
            out.append((c, p, q, max(cv2.minAreaRect(hu)[1]))); n += 1
            if n >= per: break
    return out
def scene(pl, rng, tilt=None):
    c, p, q, L = pl[rng.integers(len(pl))]; W, H = 900, 680; ys, xs = np.nonzero(q); pts = np.c_[xs, ys].astype(float); c0 = pts.mean(0); vt = np.linalg.svd(pts - c0, full_matrices=False)[2]; t = np.arctan2(vt[0][1], vt[0][0]) + rng.normal(0, .12); k = rng.uniform(190, 330) / L; yy, xx = np.mgrid[:q.shape[0], :q.shape[1]]
    d = (xx - c0[0]) * np.cos(t) + (yy - c0[1]) * np.sin(t); e = -(xx - c0[0]) * np.sin(t) + (yy - c0[1]) * np.cos(t); side = d > rng.normal(0, .07) * L + np.interp(e, np.linspace(-L, L, 24), rng.normal(0, .012 * L, 24)); share = ((q > 0) & side).sum() / (q > 0).sum()
    bg = np.array([(212, 213, 216), (58, 58, 60), (40, 60, 110), (120, 170, 195), (95, 125, 95), (150, 110, 70)][rng.integers(6)], float) + rng.normal(0, 8, 3); im = np.full((H, W, 3), bg, np.float32) + (cv2.GaussianBlur(rng.normal(0, 1, (H, W, 1)), (0, 0), 2.5)[..., None] * rng.uniform(5, 40)); sx, sy = rng.normal(0, 9, 2)
    for half, cx in ((side, 280), (~side, 620)):
        a0 = (q * half).astype(np.float32); M = cv2.getRotationMatrix2D((float(c0[0]), float(c0[1])), rng.uniform(0, 360), k); hc = np.array(np.nonzero(a0))[::-1].mean(1); at = M @ [*hc, 1]; M[:, 2] += (cx + rng.normal(0, 25) - at[0], H / 2 + rng.normal(0, 45) - at[1])
        a = np.clip(cv2.warpAffine(a0, M, (W, H), flags=cv2.INTER_LINEAR) / 255, 0, 1)[..., None]; pic = cv2.warpAffine(p, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); s = cv2.GaussianBlur(cv2.warpAffine(a[..., 0], np.float32([[1, 0, sx], [0, 1, sy]]), (W, H)), (0, 0), rng.uniform(2, 8))[..., None]; im = im * (1 - rng.uniform(.1, .45) * s); im = im * (1 - a) + pic * a
    col = np.median(p[q > 0], 0)
    for _ in range(rng.integers(0, 7)): cv2.circle(im, (int(rng.uniform(200, 700)), int(rng.uniform(150, 530))), int(rng.integers(1, 6)), tuple(map(float, col)), -1, cv2.LINE_AA)
    g = np.linspace(1 - rng.uniform(0, .3), 1, W)[None, :, None]; im = im * (g if rng.random() < .5 else g[:, ::-1]); a = np.radians(rng.uniform(0, 12) if tilt is None else tilt); az = rng.uniform(0, 2 * np.pi); D = 2600.                                                      # camera about 30 cm above a 1 cm tablet
    n = np.array([np.sin(a) * np.cos(az), np.sin(a) * np.sin(az)]); C = np.float32([[0, 0], [W, 0], [W, H], [0, H]]); m = C - [W / 2, H / 2]; z = D / (D + (m @ n)); v = np.array([np.cos(az), np.sin(az)]); m2 = m + np.outer(m @ v * (np.cos(a) - 1), v); T = cv2.getPerspectiveTransform(C, np.float32(m2 * z[:, None] + [W / 2, H / 2])); im = cv2.warpPerspective(im.astype(np.float32), T, (W, H), borderMode=cv2.BORDER_REPLICATE)
    im = np.clip(cv2.GaussianBlur(im, (0, 0), rng.uniform(.6, 2.2)) + rng.normal(0, 4, im.shape), 0, 255).astype(np.uint8); return cv2.imdecode(cv2.imencode(".jpg", im, [1, int(rng.integers(60, 93))])[1], 1), share
def report(T, R, name=""):
    e, off, est, no = [], [], [], collections.Counter()
    for t, r in zip(T, R):
        if r["problem"] or len(r["pieces"]) != 2: no[r["problem"] or "three pieces"] += 1; continue
        s = r["pieces"][0]["share"]; e.append(abs(s - t) * 100); off.append(abs(t * 2 - 1) * 100); est.append(abs(s * 2 - 1) * 100)
    e, off, est = map(np.array, (e, off, est)); print(f"{name}{len(T)} cut tablets, answered {len(e)} (not: {dict(no)}); share off by {np.median(e):.1f} points typically, nine of ten below {np.percentile(e, 90):.1f}, worst {e.max():.1f}")
    if (off > 15).sum() > 5: print(f"   called uneven (>15%): {np.mean(est[off > 18] > 15):.0%} of {(off > 18).sum()} that are more than 18% off, {np.mean(est[off < 12] > 15):.1%} of {(off < 12).sum()} that are less than 12% off", flush=True)
if __name__ == "__main__":
    pl = pills(sys.argv[1], sys.argv[2]); seed = int(sys.argv[5]) if len(sys.argv) > 5 else 100 if sys.argv[2] == "dev" else 901; rng = np.random.default_rng(seed); X = [scene(pl, rng) for _ in range(int(sys.argv[3]))]; print(len({p[0] for p in pl}), "kinds of pill"); R = run([(x[0], None) for x in X]); report([x[1] for x in X], R)
    if len(sys.argv) > 4: cv2.imwrite(sys.argv[4], np.vstack([np.hstack([cv2.resize(X[i + j][0], (300, 226)) for j in range(5)]) for i in (0, 5, 10)])); json.dump([(x[1], r) for x, r in zip(X, R)], open(sys.argv[4] + ".json", "w")); [cv2.imwrite(sys.argv[4] + f"_{i}.png", X[i][0]) for i in range(5)]
