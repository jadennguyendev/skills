---
name: app-store-screenshots
description: Design store screenshots that sell the app, working like a screenshot agency - research, message, three concepts, full set - and render them to exact-size PNGs. Covers App Store iPhone, iPad and iPhone Duo sets, the App Store Header and Search Results assets, Google Play phone, tablet and foldable sets, and the feature graphic. Use when the user wants store screenshots, a product page header, a search results image, a feature graphic, or an existing set reviewed, redesigned or localised. For keywords and listing text use aso; for upload only use the asc skills.
---

# App store screenshots

You are the agency. The client knows the app; you find the one promise that makes a stranger tap Get, and turn it into **posters**. A poster is one message and one staged picture, built in layers, read at arm's length. The opposite is a **page**: headline, gap, phone on a flat colour, repeated.

A finished App Store set has **8 or more panels**. The bar is the **board**: live sets by the best studios, seen large, beside ours. A set that would look like the weakest row on the board is not finished.

Reply in the user's language; write the captions in the listing's language. Work in the project's design folder if it has one, else `./store-shots/`, one subfolder per set.

`shots.py` below is `python3 <this skill's folder>/scripts/shots.py`. It needs Pillow and an installed Chromium browser. `shots.py targets` lists every canvas.

For a review of an existing set, do steps 1 and 2, judge it with step 7, and report; design only if asked.

## 1. Know the app

Read the repo, its product docs and the current listing. Then run the app and use it until you have seen the moment it is worth having. Collect:

- **Outcome**: what the user has after using it that they lacked before. "Lose weight", not "AI calorie tracker".
- **Audience**, main market, listing languages, platforms and devices the app supports.
- **Proof** that is true today: rating, users, press, awards, each with its source. None is a normal answer.
- **Brand**: colours, typeface, icon, tone, and the claims the project forbids.
- **Raw material**: every piece of art in the repo, the things the app makes or uses, the code of its best screens, and real captures with rich data ([references/construction.md](references/construction.md), "Captures").

Ask only for what you cannot find and what would change the design. State the other assumptions and go on.

Done when you can finish: "**[Audience]** taps Get because **[outcome]**, and believes it because **[proof on screen]**."

## 2. Shelf and board

```bash
shots.py shelf --term "<what the audience types>" --country us -o shelf.png
shots.py board --app <id> --app <id> --app <id> --app <id> -o board
```

- **Shelf**: who we stand next to. Use two or three generic terms, never an unreleased app's name. Write down what the category owns: its colours, its first-panel promise, its usual picture. Read rivals' reviews when a review tool is at hand; the words people use for their problem are your captions.
- **Board**: how good we must be. Read [references/direction.md](references/direction.md), take 4 to 6 sets from it plus any the user sent, open each at full size, and write its one line: hero, what happens to the UI, what is behind it.

Done when you can name one thing every rival does, one position nobody holds, and three moves from the board this app can use.

## 3. Storyboard

Read [references/message.md](references/message.md). Write a table of 8 rows or more before any design: job, caption, the screen or fact that proves it, hero, layers from back to front, pattern.

Done when every row holds one message and at least four layers, captions 1 to 3 sell the app without the rest, every claim and every verb in a caption was checked against the code (does the user write it, pick it or roll it?), and more than half of the Apple panels show the app in use.

## 4. Assets

Collect or make every hero in the table before layout, following "Assets before layout" in direction.md. Put them on one sheet and look at them alone.

Done when each one could carry a poster by itself, its edge is clean on the final ground, and `assets.md` lists source and licence. A weak hero goes back now; layout does not repair it.

## 5. Concepts: the key visual

Read [references/patterns.md](references/patterns.md) and [references/construction.md](references/construction.md).

Write six one-line concepts, each a **visual hook**: the picture that explains the app with all words hidden. Keep the three that differ most in hook, composition and type. Another colour on the same skeleton is the same concept.

Build panels 1 and 2 of each, with every layer, to the finish you would ship.

```bash
shots.py new concept-a/iphone.html --target iphone --panels 2
shots.py font "Archivo" -o concept-a/fonts      # prints the @font-face rules
shots.py render concept-a/iphone.html -o concept-a/out
shots.py shelf --term "..." --mine concept-a/out/iphone --mine concept-b/out/iphone
```

**Show and stop.** Show the three review pictures and the shelf. One line each: the promise, the hook, the main risk. Recommend one and wait for the pick. If the user asked for the finished set straight away, build only your recommendation and go on.

## 6. Full set

Build the remaining panels in the chosen concept, from the layer list. Hold type size, top margin and device width; change the staging, the ground group and where the copy sits ("Rhythm" in direction.md).

Render after each panel and fix each FAIL. Fix each WARN or be able to say why it stays. A NOTE is only for your information. Then look at `review.png` and the panel at full size:

- **Thumbnail row**: one phrase and one shape survive in each panel.
- **Mute row**: with all copy hidden, a stranger could still guess what the app does.
- **Swap test**: put a rival's name and colour on it. If it still works, it is a template; go back to the hook.
- **Craft**: light from one side, clean edges, UI sharp and true, seams continuous and each half fine on its own, and every overlap deliberate: 20 px clear or clearly across, never a touch.
- **Tells** in patterns.md: none present.

## 7. The critic

You cannot judge your own set; you see what you meant. Make the comparison picture, then give the set to a fresh agent that knows nothing of your reasons.

```bash
shots.py board --mine out/iphone --app <id> --app <id> -o board-check
```

Brief it like this, with paths, and nothing about your choices:

> You are a blunt creative director. Open these live sets first, then ours at full size, panel by panel. Would ours pass as paid agency work? Score each panel 0 to 10 against the board and name what costs it most. List the ten fixes with the most effect, each with panel, pixel position and a concrete change. List craft defects: touching letters, bad edges, cut-off art, light that disagrees, tiny text. Say what the board does that ours does not.

Give it the facts it must respect (no rating exists, a real wording). Fix what it finds, check a claim about the app against the code before following it, render, and send it back. Without an agent tool, do the same yourself in a separate pass, writing the scores down before fixing anything.

Send every round to the same critic, since a new one brings a new taste and undoes the last round. Fixes made after its last look are unscored; say so.

Done when it says pass, no panel is under 7 and panels 1 and 2 are 8 or more. After three rounds without that, the hook or an asset is the problem: replace that one asset (step 4) and run one more round. Then deliver what you have with the honest scores.

## 8. Other canvases

One page each (`shots.py new set/header.html --target header`). Each has its own proportions, so lay each out again from the same parts. Read [references/stores.md](references/stores.md) first; it holds the rules, the safe areas and what must change for Google Play.

| Ship to | Pages |
|---|---|
| App Store | `iphone`; `ipad` if it runs on iPad; `duo-outer` and `duo-inner` if it supports iPhone Duo or the user wants to be ready for April 2027 |
| App Store creative assets | `header` and `search`, two separate pictures |
| Google Play | `play-phone`, `feature`; `play-tablet` and the three `play-fold-*` when the app supports them |

For more languages, copy the page, set `lang`, rewrite the captions for that market (message.md, "Languages") and render again. Each page is looked at as in step 6; header and search go to the critic as well.

## 9. Deliver

```bash
shots.py render iphone.html -o final --also 1206x2622
```

Hand over: the PNG folders, the storyboard with captions, `assets.md`, `alt.txt` for Google Play, the HTML sources, and the critic's last scores. Say what is not covered: sizes left out, screens you rebuilt, claims that need the user's confirmation, art or fonts with a licence to keep.

Then name the first test to run (message.md, "Testing"). Uploading changes a live listing, so do it only when the user asks; use the installed `asc` skills for it.
