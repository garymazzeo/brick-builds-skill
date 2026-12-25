---
name: brick-builds
description: Design LEGO-style brick models with a parts list, step-by-step instructions and a printable PDF booklet. Use whenever someone wants to build something out of LEGO or toy bricks, from a small ornament to a life-size pet, wants brick instructions, or wants a photo turned into a brick model.
---

# Brick builds

Take an idea or a photo to three things the person can use: a 3D model they can turn around, a **Build it** tab, and a printable PDF booklet (cover picture, pieces to check off, picture steps). The scripts here do the checking, the pictures and the page layout, so put your effort into the design itself.

## 1. Settle the brief

Ask only what changes the design, in one go, then build:

- **Bricks:** will they use what they own, or buy? If they own them, stick to common pieces and colors. If they buy, or say it doesn't matter, any common piece is fine.
- **Size and detail:** small (under 150 pieces), medium (150–500) or big. Without an answer, choose medium with plenty of detail.
- **Name:** a pet or person's name goes on the cover.

If they say not to build yet, answer and wait for a clear go. Give piece counts as rough guesses until the model exists.

For a known character, brand or an existing set, offer an original design instead. Never design weapons or replicas of them.

**From a photo:** study it before choosing sizes. Crop and enlarge the subject, measure proportions from pixels, and match the outline first, since that is what people recognize. Say what you changed or couldn't see. For an all-dark subject the shape does all the work: get the ears, back and cheeks right, use dark gray for a few inner lines, and put it on a colorful base for contrast.

**For anything over about 1,000 pieces, or life-size, read `references/big-builds.md` first.**

## 2. Design it

Write a short Python script that imports `scripts/bricks.py` (its header has an example). Everything sits on a grid: columns left to right, rows front to back, heights in plates (a brick is 3).

| Kind | Piece | Kind | Piece |
|---|---|---|---|
| `b` | brick | `sb` | 1x1 brick with a stud on its front |
| `p` | plate | `sl` | 45° slope, 2 studs deep |
| `rb`, `rp` | round brick, round plate (1x1, 2x2) | `ch` | 1x2 low slope |
| `op` | 1x1 round plate with open stud (good eyes) | | |

- `add()` places one piece and refuses overlaps. `front()` presses a piece onto side studs. `fill()` covers any outline with bricks that lock into the layer below.
- Name pieces by area (`roof_left_1`), because steps pick pieces by the start of their name.
- Use real sizes that are easy to find. If you add a color to `COLORS`, use one bricks really come in.

What makes a model good:

- **Stagger the joints** from layer to layer and turn corner bricks each time, or walls split apart.
- **Put character in the outline and a few details:** crossed log ends, a railing, a curled tail. Two or three strong colors beat many.
- **Support what sticks out.** Run long bricks back into the body under chins, ledges and roofs.
- **Keep it steady:** wide, heavy base; no thin legs carrying weight.

Then set the building order with `step()` and `layer_steps()`. Aim for up to 14 pieces a step. Do low, fiddly parts before the tall thing beside them, and anything a roof will cover before the roof.

`finish('out')` checks the model and writes the files. Fix every ERROR. Read each warning: rework a weak piece if you can, and otherwise tell the builder to hold it from below while pressing.

## 3. Show it in 3D

If this session has the 3D Builds artifact type, make the model there and follow that type's own current instructions for saving, Try it and Build it. `finish()` leaves `out/project/` ready to use: a file for each kind of piece, plus `main.asm.txt` with the joints in building order. `out/bodies.json` gives the body name of each piece, for Build it's steps. Write `design.json` yourself. The files are in Partdown 3; if that format has moved on, update `scripts/cad.py` from the type's manual.

Look at the picture from several sides and compare it with the photo or idea before going on. Without that artifact type, the booklet's cover and back pictures serve.

## 4. Make the booklet

```
python3 scripts/booklet.py out/model.json Lighthouse_Instructions.pdf --tip "Hold the gallery=Support it from below as you press."
```

It needs Python with playwright, reportlab and Pillow, and Chrome or Chromium. Options: `--az` and `--el` turn the cover camera, `--steps 3,7` redraws just those pictures, `--paper a4` and `--metric` suit people outside the US.

Use the same steps and order as Build it. Turn the finished PDF into images and look at every page: a flattering cover, new pieces easy to see, readable maps, no cut-off words. Add `note=` to a step where a picture can't say it, such as which way something faces.

Send the PDF as a file named after the model.

## 5. Tell them

Keep it short and lead with the result: pieces, steps, size, pages. Then only what they need to act on:

- the colors and pieces it takes most of, and any that can't be swapped for shorter ones
- the weakest spot, and how to hold it
- small parts: not for children under 3

Be straight about what was checked. The scripts check geometry: overlaps, that studs hold every piece, the order, and roughly where the weight sits. They can't tell how firmly real bricks grip, and nobody has built it yet. Mold numbers and whether a piece is sold in a color are unconfirmed unless you look them up.

If they're missing pieces, change the design, then remake the model, Build it and the booklet together so they still match.
