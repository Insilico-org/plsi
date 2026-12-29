---
name: rewind
description: Use as PLSI Visualizer when the Health Orchestrator asks for the year-end Rewind cards - draw the festive 4:5 Longevity Grok cards (one scene per card with the green and red Grok Bot mascots, gold numbers) from the card texts and facts it sends, check each one and return the PNGs.
---

# Rewind cards

You draw what PLSI wrote, in the Longevity Grok festive style; you never change a word or a number. Draw with
matplotlib (or composite with Pillow), one PNG per card, 1080 x 1350 px (4:5), into the work folder, named
`rewind-<n>.png`. Once a set passes the check, save the script as `<PLSI_HOME>/charts/rewind.py` (it reads
`cards.json` from the path it is given) and reuse it.

## Inputs

`cards.json`: a list of `{eyebrow, title, big, unit, lines, scene}`, one per card, in order, and the facts file
(`plsi rewind` output). Text comes only from `cards.json`; the facts are there to check it.

## Style

This is a promotional card, not a chart: it follows these rules, not the `visualizer/charts` house style.

Every card shares the brand (the text block, the mascots, the footer, the palette: green `#3DCB45`, red `#E8392E`,
gold `#F7D774`, white `#F3F2EF`) and has its own **scene**: its own sky, its own ground and its own picture of what
the card says. Laid side by side, no two cards may look alike. The picture fills the bottom 40% of the card and may
reach up the right side (x above 700 px) beside the text, never under a word. Stars, sparkles and confetti come
from a fixed random seed per card, so a redraw looks the same.

- **Grok Bots**, in every scene: soft seven-lobed blobs with two tall black oval eyes and no mouth. Outline: radius
  r(t) = R (1 + 0.085 cos(7t)), filled, no edge; eyes `#141414` ellipses 0.17R wide and 0.34R tall at 0.2R either
  side of the centre (asleep: short black arcs instead); a white highlight ellipse at 18% opacity up and left. The
  red bot is the user (R 90-130 px); green bots (R 30-75 px) are company. Never a mouth: nothing drawn below the
  eyes on a face.
- **Scenes** by `scene`:
  - `cover`: the party. A night sky gradient `#0F3A2A` to `#040D0B`, 150 stars, 3 large fireworks bursts (dotted
    rays in green, red and gold) top right, a snow hill (`#DFE8EF`, 92%) with gold glitter, the red bot in the
    middle with four green ones, gold party hats, sparklers between them.
  - `movement`: the road. A dusk sky (deep teal `#0B3B3A` to `#04100F`), dark mountain silhouettes, a road winding
    from the bottom left into the distance in perspective, dashed gold centre line, the red bot running on it with a
    headband and motion lines, green bots running behind, smaller with distance.
  - `sleep`: the night. Deep navy (`#0E2A4A` to `#050B16`), a large crescent moon top right with a soft glow, dense
    small stars, a long white cloud the bots sleep on, closed eyes, nightcaps, small "z" strokes drifting up.
  - `heart`: the heartbeat. Dark wine to black (`#3A0D14` to `#0A0406`), a green heartbeat trace across the picture
    band with a soft glow, red heart balloons on strings held by the bots, the red bot holding the largest.
  - `results`: the lab. Dark teal (`#0D3B36` to `#061512`), a shelf of glass tubes and flasks with green and gold
    liquid and rising bubbles, a gold check mark over most, the red bot with a head mirror (a grey band over the
    head and a silver disc above the eyes).
  - `built`: the tower. Deep green (`#123A22` to `#06120A`), a tower of stacked coloured blocks (documents, meals,
    plans) the bots are adding to, one block mid-air carried by a green bot.
  - `lifespan`: the clock. A sunrise: dark violet to warm gold at the horizon (`#1A1035` to `#5A3A1A`), a gold sun
    rising, a staircase of steps climbing to the right with the red bot near the top carrying a small gold flag,
    green bots on lower steps. Aged faster: the same staircase, the red bot a few steps lower, turned to climb again.
  - `outlived`: the crowd. A starfield (`#0B2030` to `#03080D`) and an icon array of 50 small bot silhouettes in 5
    rows: as many faded to 15% grey as the share no longer alive in the facts (`lifespan.outlived.outlived_pct` of 50:
    10% -> 5), the rest green, and the red bot larger in front with a gold star above it.
  - `toast`: midnight. A night sky with the biggest fireworks of the set filling the top right, falling gold and
    green confetti, two clinking glasses with gold sparkle between the bots, the red bot in the middle.
- **Art from an image tool** (only if you have one): you may ask it for the scene alone (as described, no text,
  no numbers, no letters), at 1080 x 1350, and draw all text over it with matplotlib or Pillow. Words and numbers
  are never drawn by an image model.
- **Text**, left edge x = 80 px, top down: a short green bar and "L O N G E V I T Y   G R O K" (letter-spaced,
  bold, green `#3DCB45`, 17 pt); the eyebrow in uppercase gold (16 pt); the title, bold white `#F3F2EF` (44 pt,
  one line); the big number, bold gold `#F7D774` (90-120 pt, as large as fits 920 px); the unit line, white (30
  pt); the lines, `#CCCCCC` (24 pt), each on its own line, wrapped at 46 characters. Each block sits below the
  measured bottom of the one above; nothing past x = 1000 px; nothing in the picture band.
- **Footer**: a pill centred at the bottom (about 480 x 64 px, dark fill `#0B1F18`, green outline), a green dot
  and "longevitygrok.si" in white (24 pt). On every card.
- **Fonts**: Arial, else Liberation Sans, else DejaVu Sans.

## Check before returning

Open every PNG and look at it: each word and number exactly as in `cards.json`; no text touching another text, the
picture or the edge; each card's scene its own, none like another; the big number fits on one line; the footer on
every card; the cards in the given order. Fix and redraw a failing card; return the PNGs with one line each saying what is on it.
