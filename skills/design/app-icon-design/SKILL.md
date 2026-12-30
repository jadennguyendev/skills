---
name: app-icon-design
description: Design an app icon that ships - concept, SVG artwork with lighting, small-size and App Store shelf tests, then the iOS .icon bundle, 1024 PNG and Android adaptive layers. Use when the user wants an app icon, a mascot or character icon, icon variants for an in-app picker, an existing app icon critiqued or redrawn, or says "logo" and means the thing on the Home Screen. For a wordmark, lockup or full brand identity use logo-design if installed.
---

# App icon design

An app icon is **one subject on a stage**: one silhouette, lit once, on a tile of one colour idea. The subject may be a creature, an object or a glyph; its **tell** is the one detail that carries the idea (a gaze, a smile, a torn edge, a cut-out). It is judged at 60 px between forty rivals. Win on silhouette first, colour second, lighting last.

Reply in the user's language. Work in the project's design folder if it has one, else `./icon-work/`.

`icon.py` below is `python3 <this skill's folder>/scripts/icon.py`. It needs Pillow and `resvg` (`brew install resvg`).

## 1. Brief

Get from the request, the repo and its docs: what the app does in one line, who it is for, three adjectives, brand colours, and any earlier icon decision. Ask only for what is missing and would change the drawing; otherwise state the assumption and go on.

Done when you can finish: "People should tap this because it feels ___, and it stands for ___."

## 2. Concepts

Write 10 one-line concepts for yourself; the user sees only the final three. Each is a **fusion**: a base silhouette from the app's world plus one foreign cue. Read [references/anatomy.md](references/anatomy.md) first; it holds the fusion types, the proportions and the colour pairings, measured on 95 professional icons.

Spread the ten over at least three fusion types, with at least one faceless. If the user or the tone rules out faces, use the faceless types only. Drop any concept that is the category's stock picture with nothing added (a checkmark for tasks, a camera for photos), or that needs a second sentence.

See what they must beat: `icon.py shelf --term "<category>"` with no SVG shows the category alone. Then pick the three that differ most in silhouette, on tile colours the shelf does not already own.

## 3. Silhouette

Draw each of the three as flat shapes: tile, body, features. Read [references/construction.md](references/construction.md) for the source SVG contract; the export depends on it.

Run `icon.py check` and `icon.py sheet`, then open the sheet and look. Redraw until, for every concept:

- the black silhouette, holes included, names the subject
- the tell still reads in the 40 px copy
- `check` prints no FAIL, and each WARN is fixed or has a reason you can say

`check` only reads structure. A shape that looks like something else, or a clumsy curve, is yours to catch by looking.

Fix shape problems here. Lighting makes a good silhouette better and a weak one busier.

## 4. Finish

Give each concept one finish from [references/construction.md](references/construction.md): lit body, sticker, iridescent, or flat. Pick by tile colour with the pairing table in anatomy.md.

All baked lighting carries `class="fx"`, so iOS gets clean layers and draws its own light.

Run `check` and `sheet` again and look: the finished icon must still pass step 3.

If the idea truly needs fur, clay or a photoreal object, SVG is the wrong tool: use an image model at 1K with the silhouette render as the reference image, after following the user's cost rules. That result ships as a flat PNG, without Liquid Glass layers; say so.

## 5. Shelf test

```bash
icon.py shelf a.svg b.svg c.svg --term "habit tracker" -o shelf.png
```

This puts the candidates among live App Store results. Use generic category words as the term, never an unreleased app's name, and set `--country` to the main market (default `us`). Look at the picture: a candidate passes when your eye lands on it early and nothing beside it shares its colour and subject. If two rivals share both, change one.

Also compare with any icon the user gave as a reference. Take its principle and leave its drawing: same subject plus same pose plus same palette is a copy, so change at least two.

## 6. Show and stop

Show the sheet and the shelf picture. One line per concept: the idea, why it fits the brief, its main risk. Recommend one. Wait for the user's pick before exporting, unless they asked for final files straight away; then export your recommendation and say the other two are ready to swap in.

## 7. Export

```bash
icon.py export pick.svg -o export --name appname   # name defaults to the SVG file name
```

Writes the 1024 PNG (opaque, square), `appname.icon` for Xcode 26+, the Android foreground, background and monochrome layers, and `appearances.png`: the six iOS modes rendered by Apple's own `ictool`, plus the Android launcher and themed looks.

Open `appearances.png`. The subject and its tell must read in all eight. The usual failures and fixes are in construction.md, "Appearances".

Before replacing icon files in an app repo, show the user which files change. Report what was rendered and what was not (no Xcode means no iOS modes). You cannot clear a trademark; say so when the icon is final.
