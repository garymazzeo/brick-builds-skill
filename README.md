# Brick builds

A skill for Claude that designs brick-built models and makes printable building instructions, from small ornaments to big sculptures.

[![Winter cabin instructions](examples/winter-cabin-cover.png)](examples/Winter_Cabin_Instructions.pdf)

**Example:** [Winter cabin](examples/Winter_Cabin_Instructions.pdf), 275 pieces in 40 steps.

## What it makes

- A 3D model you can turn around, where 3D Builds is available (Opus 5.6 was used for testing and example)
- A list of every piece, with boxes to check off
- A PDF booklet with a picture and stud map for each step

## Install

Download `brick-builds.skill` and add it where you manage skills in Claude. For Claude Code, copy the `brick-builds` folder into `~/.claude/skills/`.

Then ask for something like: *Make me a brick-built sailboat with printable instructions.*

The booklet tool needs Python with playwright, reportlab and Pillow, plus Chrome or Chromium.

## Good to know

- The tools check that pieces don't overlap, that studs hold every piece, and that the steps go in a workable order. They can't tell how firmly real bricks grip. The example was designed on a computer and has not been test-built.
- The life-size guide is a starting point. It has only been tried on a rough test shape.
- Models contain small parts. Keep them away from children under 3.

## Credits

Made with Claude. Pictures are drawn with [three.js](https://threejs.org), under the MIT License (see `brick-builds/scripts/three-LICENSE.txt`).

LEGO® is a trademark of the LEGO Group, which does not sponsor, authorize or endorse this project.
