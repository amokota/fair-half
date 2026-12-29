# Fair Half

**Take one photo of a split tablet and see whether the halves are really halves.**

Many people split tablets, by hand, with a knife or with a cheap splitter. In a [study by Ghent University](https://pubmed.ncbi.nlm.nih.gov/21158902/) 31 percent of the pieces were more than 15 percent away from the weight they should have had, and by eye that is hard to see: a half that is 15 percent too big looks like a half. Fair Half measures the pieces.

![A tablet split into 39 and 61 percent](docs/screenshot.jpg)

## Run it

It is a plain web page: no server program, no account, no install. The photo never leaves the device. Browsers only load the files over http, so start any small web server:

    python -m http.server 8000 --directory site

Open http://localhost:8000. Lay the pieces on plain paper in another colour, leave a gap, photograph from straight above. Two, three or four pieces work.

## How it works

No trained model, only plain JavaScript ([site/core.js](site/core.js)):

1. **Learn the paper.** The edge of the photo shows only paper. A smooth surface is fitted to its colour, so a lamp on one side does not matter.
2. **Find the pieces.** Whatever differs clearly from that surface and is solid in shape. Crumbs are dropped.
3. **Place the edge fairly.** Blur and soft shadow make every edge a slope. The edge is put half-way between the colour of the tablet *right there* and the paper next to it, the same way for every piece.
4. **Compare areas.** No ruler or coin is needed, because only the ratio matters.

It says so when it cannot tell: pieces that touch, white on white, a piece cut off by the photo. If an outline is wrong, press each piece once.

## How accurate

**Cut tablets.** Pictures of real pills were cut in two by a script, along a slightly crooked line, and laid on six kinds of paper with shadow, uneven light, tilt, blur, noise and crumbs. The true shares are known exactly. The 15 kinds of pill in this test were not used while building.

| 400 cut tablets | |
|---|---|
| answered | 378 |
| share of a piece off by | 0.5 points typically, nine of ten within 1.8, worst 5.3 |
| splits more than 18% off that were called uneven | 99% of 109 |
| splits less than 12% off that were called uneven | 1% of 195 |

**Real photos.** I found no public photos of split tablets with known sizes. The closest thing is photos of two whole pills with outlines drawn by hand, 589 of them, most in a shiny plastic box full of reflections, which is much harder than paper. There it answered 344 on its own, typically 0.8 points off and nine of ten within 3.6. With both pills pressed it answered 494: 0.8 points, nine of ten within 5.8, and 12% were more than 5 points off. So the advice to use plain paper is serious.

The first version treated each tablet as one colour. On two-coloured and strongly lit tablets it was up to 14 points wrong. I found that by looking at its worst results, changed step 3, and measured again on newly cut tablets of the same 15 kinds; the table shows that second run. Full output: [reports/final.txt](reports/final.txt).

## What is not tested yet

Real split tablets on a scale. That is the test that matters most, and it needs only a kitchen table, twenty tablets and a scale that shows milligrams.

## Limits

- It compares area, not weight. A piece that is thinner, or has crumbled underneath, weighs less than it looks. The same goes for tablets that are thick in the middle.
- Some tablets must not be split at all, such as slow-release ones. It cannot see that. Ask a pharmacist.
- It is not a medical device and says nothing about what dose to take.

## Repeat the numbers

    pip install -r requirements.txt
    python -m pytest
    python eval/cuts.py path/to/MEDISEG/32pills test 400
    python eval/make_two.py path/to/MEDISEG
    python eval/real.py two.json test

The tests need Node 18 or newer.

## Credits

Pill photos: [MEDISEG](https://city.figshare.com/articles/dataset/MEDISEG/28574786), CC BY 4.0. The two example pictures are made from them.
