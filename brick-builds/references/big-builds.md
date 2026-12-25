# Big and life-size builds

The scripts have drawn a rough 1,885-piece hollow test shape, 15 inches tall, into an 85-page booklet. No real life-size model has been designed or built with them yet, so treat this page as a starting point. After the first one, offer to update the skill with what worked.

## Before you start

Offer a half-size version first. It takes roughly a quarter of the bricks, since these models are mostly shell, and shows whether the face and pose work.

Rough guesses to share, until there is a model to count:

| | Pieces | Weight | Brick layers |
|---|---|---|---|
| Half-size sitting cat, 7–8 in | 350–800 | 1–2 lb | 18–20 |
| Life-size sitting cat, about 14 in | 1,500–2,500 | about 5 lb | about 37 |
| Life-size sitting Labrador, about 26 in | 5,000–8,000 | about 20 lb | about 70 |

Ask for the real animal's height and length, photos from the front, side and back, and whether they'll buy bricks. Mention the likely cost of matching colors only after looking up current prices.

## Shape and strength

- **Pose:** sitting, lying or curled up. Four thin legs shouldn't carry a heavy body.
- **Hollow it:** give `hollow(layers)` the full outline of each brick layer. It keeps a two-stud wall, solid layers where the shape closes, and inside pillars. Pass its hidden cells to `fill()`, so unseen bricks can be any color.
- **Closing layers are where it fails.** A shoulder, chin or underside needs something below it. When the check names an unsupported or weak piece, add a pillar, a longer brick or a smaller step outward.
- **Tie pillars to the walls** with a long brick every 6 to 8 layers, so tall ones can't lean.
- **Neck and head:** run a solid core from the head well down into the body.
- **Sections:** past about 40 layers, split it into parts that can be built and carried separately, such as body and head. Join them with a broad, flat area of studs, and say so in the steps.
- **Base:** join it from overlapping plates two layers thick, or put baseplates on a board. One thin baseplate bends under this weight.
- **Tip risk:** act on this warning. A heavy model that falls can hurt a child or pet, so widen the base or lower the weight, and suggest a low, steady spot.

Suggest building the riskiest part first, usually the neck and chin, as a real test before buying everything.

## Instructions

- Use `layer_steps(..., most=30)`. Crowded steps get a page each, with a larger stud map. Expect roughly 1 page for every 20 to 25 pieces.
- Give each section its own booklet if the total passes about 120 pages.
- Filling and drawing take minutes at this size. Save the finished layout, and use `--steps` to redraw single pictures.
- In 3D Builds, try a rough shell first. If thousands of separate pieces make it slow, tell the person, and show a simplified outer shape there with the full detail in the booklet.
