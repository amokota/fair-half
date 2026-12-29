"""Real photos with two pills and hand-drawn outlines (MEDISEG): is the ratio of the two areas right? python eval/real.py two.json [dev|test]"""
import json, subprocess, sys, tempfile, pathlib, numpy as np, cv2; from concurrent.futures import ThreadPoolExecutor
H = pathlib.Path(__file__).parent
def run(items):
    with tempfile.TemporaryDirectory() as d:
        q = []
        for i, (im, taps) in enumerate(items): f = f"{d}/{i}.raw"; cv2.cvtColor(im, cv2.COLOR_BGR2RGBA).tofile(f); q.append(dict(file=f, w=im.shape[1], h=im.shape[0], taps=taps))
        n = max(1, len(q) // 6 + 1)
        with ThreadPoolExecutor(6) as ex: return [r for b in ex.map(lambda b: json.loads(subprocess.run(["node", str(H / "run.mjs")], input=json.dumps(b), capture_output=True, text=True, check=True).stdout), [q[i:i + n] for i in range(0, len(q), n)]) for r in b]
def load(path, part):
    out = []
    for o in json.load(open(path))[0 if part == "dev" else 1::2]:
        im = cv2.imread(o["file"]); P = [np.concatenate([np.array(s, float).reshape(-1, 2) for s in seg]) for seg in o["seg"]]; A = np.concatenate(P); lo, hi = A.min(0), A.max(0); m = .35 * np.sqrt(max(o["area"])); x0, y0 = np.maximum(0, lo - m).astype(int); x1, y1 = np.minimum([im.shape[1], im.shape[0]], hi + m).astype(int); im = im[y0:y1, x0:x1]; k = 500 / max(im.shape[:2]); im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
        out.append((im, [(cv2.moments(np.float32(p))["m10"] / max(1e-6, cv2.moments(np.float32(p))["m00"]), cv2.moments(np.float32(p))["m01"] / max(1e-6, cv2.moments(np.float32(p))["m00"])) for p in [(np.array(s[0], float).reshape(-1, 2) - [x0, y0]) * k for s in o["seg"]]], o["area"]))
    return out
def score(name, S, R):
    e = []; ok = 0
    for (im, c, a), r in zip(S, R):
        P = r["pieces"]
        if r["problem"] or len(P) != 2: continue
        i = int(np.hypot(P[0]["x"] - c[0][0], P[0]["y"] - c[0][1]) > np.hypot(P[0]["x"] - c[1][0], P[0]["y"] - c[1][1])); e.append(abs(P[0]["share"] - a[i] / sum(a)) * 100)
    e = np.array(e); print(f"{name}: answered {len(e)} of {len(S)}; share off by {np.median(e):.1f} points typically, nine of ten below {np.percentile(e, 90):.1f}; more than 5 points off in {np.mean(e > 5):.0%}", flush=True)
if __name__ == "__main__":
    S = load(sys.argv[1], sys.argv[2]); score("on its own", S, run([(im, None) for im, _, _ in S])); score("after tapping both", S, run([(im, c) for im, c, _ in S]))
