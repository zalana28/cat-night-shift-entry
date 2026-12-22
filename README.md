# Mochi, Night-Shift Cashier — BEEP! $3.00

[![make.fun · u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5](https://make.fun/badge/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5.svg)](https://make.fun/bounty/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5?utm_source=github&utm_medium=readme&utm_campaign=u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5)
[![rank](https://make.fun/badge/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5/zalana28/cat-night-shift-entry/rank.svg)](https://make.fun/bounty/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5)
[![reward](https://make.fun/badge/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5/zalana28/cat-night-shift-entry/reward.svg)](https://make.fun/bounty/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5?utm_source=github&utm_medium=readme&utm_campaign=u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5)

One square 1024×1024 picture for the make.fun bounty
"One Image: A Cat Working the Night Shift at a Convenience Store".

It is 3 a.m. at the Night Mart and Mochi — orange tabby, tiny staff cap,
name tag, heavy eyelids, coffee going cold — is running the whole store
alone. One paw holds a tuna can under the scanner (red beam, barcode,
sparkles), the till screen reads `BEEP! $3.00`, and the receipt is already
longer than the shift. Behind her: snack shelves, a wall clock stuck at
3:00, and a pink OPEN neon glowing in the night window under a crescent
moon. The joke lands in one glance: a small, sleepy cat completely in
charge.

The picture is drawn entirely in code: `main.py` is pure Python standard
library (no PIL, no image assets) with a hand-written PNG encoder
(zlib + struct), a tiny 5×7 bitmap font, and flat-shape primitives —
ellipses, polygons, thick lines, alpha blends — composed for bold,
thumbnail-readable contrast.

## Run it

```sh
python3 main.py
```

Writes `/output/entry.png` (creating the directory) and `entry.png` next
to the script. Deterministic: every run produces byte-identical output.
