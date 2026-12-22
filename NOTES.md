# Notes

Bounty: `u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5`
("One Image: A Cat Working the Night Shift at a Convenience Store", $2,
deadline 2026-12-23T00:05Z).

## Idea

One clear comic idea, readable in a single glance: a sleepy orange tabby
named Mochi is the entire night staff of a 24h convenience store. The
concrete comic details are stacked but each is big and separated — tiny
staff cap + name tag, paw pressing a tuna can under the scanner with a red
beam on the barcode, till screen `BEEP! $3.00`, an endless receipt, cold
coffee, drifting Zzz, wall clock and `3 AM` pill, OPEN neon in a moonlit
window, snack shelves behind.

## Technique

- Pure Python 3 standard library only; no PIL, no assets, no fonts on disk.
- Hand-written PNG encoder (zlib + struct, filter-none rows, level 9).
- Flat-shape canvas: scanline polygons, row-span ellipses, thick lines
  stamped as circles, alpha-blended glow/beam, and a hand-defined 5×7
  bitmap font for all lettering (NIGHT MART, OPEN, BEEP! $3.00, MOCHI,
  THANK YOU!, 3 AM, 24H).
- Thick ink outlines and a limited high-contrast palette so the cat, till
  and store read at thumbnail size.
- Deterministic: no randomness, no time, no environment input; repeated
  runs are byte-identical.

## Output

`python3 main.py` writes `/output/entry.png` (mkdirs as needed) and
`entry.png` beside the script, both 1024×1024.
