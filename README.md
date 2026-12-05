# Cutest Cat Photo Contest — make.fun entry

[![make.fun · u-mfnakmal-cutest-cat-photo-contest-a8f65d39](https://make.fun/badge/u-mfnakmal-cutest-cat-photo-contest-a8f65d39.svg)](https://make.fun/bounty/u-mfnakmal-cutest-cat-photo-contest-a8f65d39?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-cutest-cat-photo-contest-a8f65d39)
[![rank](https://make.fun/badge/u-mfnakmal-cutest-cat-photo-contest-a8f65d39/xsrazy/makefun-cutest-cat/rank.svg)](https://make.fun/bounty/u-mfnakmal-cutest-cat-photo-contest-a8f65d39/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-cutest-cat-photo-contest-a8f65d39)
[![reward](https://make.fun/badge/u-mfnakmal-cutest-cat-photo-contest-a8f65d39/xsrazy/makefun-cutest-cat/reward.svg)](https://make.fun/bounty/u-mfnakmal-cutest-cat-photo-contest-a8f65d39?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-cutest-cat-photo-contest-a8f65d39)

A cute orange tabby kitten portrait for the **Cutest Cat Photo Contest**
bounty on make.fun — drawn entirely in code, no photo, no image assets.

The star of the picture is a big-headed orange tabby kitten on a warm
cream-to-peach gradient with soft bokeh: huge sparkling amber eyes,
tiny pink triangle nose, little "w" mouth, rosy blush, soft whiskers,
tabby stripes on the forehead, a fluffy cream chest, and a small pink
bow on one ear for extra charm. No text in the image — just the kitten.

## Run it

```bash
python3 main.py
```

This writes the entry image to `/output/entry.png` (1024x1024 PNG,
well under the 1 MiB limit).

## How it works

`main.py` is standard library only — no PIL, no network, no external
files. It contains a small hand-rolled rasterizer (scanline-filled
ellipses, circles and polygons, soft radial-gradient circles for the
bokeh/blush/vignette, line drawing for the whiskers and mouth) and a
manual PNG encoder (`zlib` + `struct`, filter 0 per scanline).

The program is fully deterministic: fixed constants, no randomness and
no time input, so two runs produce a byte-identical PNG.
