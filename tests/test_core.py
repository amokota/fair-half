"""python -m pytest: draws pieces with known areas and measures them with the browser code in Node."""
import json, subprocess, pathlib, sys, cv2, numpy as np, pytest
ROOT = pathlib.Path(__file__).parents[1]; sys.path.insert(0, str(ROOT / "eval")); from real import run
def draw(shapes, bg=(60, 90, 40), size=(900, 600), noise=3, blur=1.0, light=0):
    im = np.full((size[1], size[0], 3), bg, np.float32); area = []
    for pts, col in shapes: m = np.zeros(im.shape[:2], np.uint8); cv2.fillPoly(m, [np.int32(pts)], 1); area.append(int(m.sum())); im[m > 0] = col
    im *= np.linspace(1 - light, 1, size[0])[None, :, None]; im = cv2.GaussianBlur(im, (0, 0), blur) + np.random.default_rng(0).normal(0, noise, im.shape); return np.clip(im, 0, 255).astype(np.uint8), area
def half(cx, cy, r, turn=0, cut=0.0): a = np.radians(np.linspace(0, 360, 200)); p = np.c_[np.cos(a), np.sin(a)] * r; p = p[p[:, 0] >= cut * r]; t = np.radians(turn); return p @ np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]]) + [cx, cy]
W = (235, 235, 235)
def one(shapes, taps=None, **k): im, a = draw(shapes, **k); return run([(im, taps)])[0], a
@pytest.mark.parametrize("cut", [-.2, 0, .1, .3])
def test_share_of_drawn_halves(cut):
    r, a = one([(half(300, 300, 120, 20), W), (half(620, 300, 120, 200, cut), W)]); assert r["problem"] is None and r["pieces"][0]["share"] == pytest.approx(a[0] / sum(a), abs=.012)
@pytest.mark.parametrize("bg, col", [((20, 20, 20), W), ((240, 240, 240), (40, 60, 200)), ((200, 180, 90), W), ((60, 40, 30), (60, 170, 240)), ((225, 225, 225), (30, 30, 30))])
def test_colours(bg, col): r, a = one([(half(300, 300, 110), col), (half(620, 300, 110, 90, .2), col)], bg=bg); assert r["pieces"][0]["share"] == pytest.approx(a[0] / sum(a), abs=.012)
def test_uneven_light(): r, a = one([(half(250, 300, 110), W), (half(650, 300, 110, 90), W)], light=.4); assert r["problem"] is None and r["pieces"][0]["share"] == pytest.approx(.5, abs=.012)
def test_two_colours_in_one_tablet():
    p = half(300, 300, 130); q = np.array([c for c in p if c[1] < 300]); r, a = one([(p, (40, 40, 210)), (q, W), (half(640, 300, 130, 180), (40, 40, 210))]); assert r["pieces"][0]["share"] == pytest.approx(.5, abs=.02)
def test_crumbs_are_ignored(): r, _ = one([(half(300, 300, 110), W), (half(620, 300, 110), W)] + [(half(100 + 90 * i, 500, 5) , W) for i in range(6)]); assert len(r["pieces"]) == 2
def test_three_and_four_pieces(): L = [(half(130 + 210 * i, 300, 80), W) for i in range(4)]; assert [len(one(L[:n])[0]["pieces"]) for n in (3, 4)] == [3, 4]
@pytest.mark.parametrize("shapes, bg, want", [([], (60, 90, 40), None), ([(half(400, 300, 100), W)], (60, 90, 40), "one"), ([(half(0, 300, 120), W), (half(850, 300, 120), W)], (60, 90, 40), "edge"), ([(half(300, 300, 14), W), (half(500, 300, 14), W)], (60, 90, 40), None), ([(half(100 + 170 * i, 300, 60), W) for i in range(5)], (60, 90, 40), "many"), ([(half(300, 300, 110), (236, 236, 236)), (half(620, 300, 110), (236, 236, 236))], (240, 240, 240), None)])
def test_says_when_it_cannot_tell(shapes, bg, want): r, _ = one(shapes, bg=bg); assert r["problem"] and (want is None or r["problem"] == want)
def test_pressing_the_pieces():
    s = [(half(200, 300, 90), W), (half(450, 300, 90), W), (half(720, 300, 100, 180), (30, 30, 200))]; r, a = one(s, taps=[(240, 300), (490, 300)]); assert len(r["pieces"]) == 2 and r["pieces"][0]["share"] == pytest.approx(.5, abs=.012)
    assert one(s, taps=[(240, 300), (245, 305)])[0]["problem"] == "one" and one(s, taps=[(5, 5)])[0]["problem"]
def test_big_photo_gives_the_same_share(): im, a = draw([(half(300, 300, 120), W), (half(620, 300, 120, 200, .2), W)]); r = run([(cv2.resize(im, None, fx=3, fy=3), None)])[0]; assert r["pieces"][0]["share"] == pytest.approx(a[0] / sum(a), abs=.012) and r["pieces"][0]["area"] == pytest.approx(a[0] * 9, rel=.03)
def test_verdicts():
    out = subprocess.run(["node", "--input-type=module", "-e", f'import {{ judge }} from "{(ROOT / "site/core.js").as_uri()}"; console.log(JSON.stringify([.5, .53, .56, .7].map(a => judge([{{share: a}}, {{share: 1 - a}}]).verdict).concat(judge([.333, .333, .334].map(share => ({{share}}))).verdict)))'], capture_output=True, text=True, check=True).stdout; assert json.loads(out) == ["even", "even", "nearly", "very uneven", "even"]
@pytest.mark.parametrize("name, low, high", [("even", .47, .53), ("uneven", .36, .43)])
def test_example_photos(name, low, high): r = run([(cv2.imread(str(ROOT / f"site/{name}.jpg")), None)])[0]; assert r["problem"] is None and low < r["pieces"][0]["share"] < high
