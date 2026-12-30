# Construction

One HTML page per canvas. All panels sit side by side on one `.strip`, are captured together and then cut, so anything can cross a seam and still line up.

## Page contract

`shots.py new` writes the skeleton and copies two stylesheets beside it: `base.css` (structure) and `kit.css` (light, shadow, a finished phone, lifted cards). Read kit.css once; its comments say how each class is set.

```html
<body data-target="iphone" data-panels="8">
<div class="strip" style="--w:440px;--h:956px;--n:8">
  <img class="across" src="art/card.png" style="left:250px;top:330px;width:380px;z-index:2" alt="">
  <section class="panel" style="--i:0" data-pattern="span">
    <h2 data-headline>Your pet,<br><b>a card</b></h2>
    <p data-copy>Made from one photo</p>
    <div class="phone" data-ui style="--d:388px;left:26px;top:192px"><div class="screen"><img class="shot" src="captures/deck.png" alt=""></div></div>
  </section>
</div>
```

| Mark | Meaning |
|---|---|
| `data-headline` | The panel's caption, all its lines in one element. Measured, linted, hidden in the mute row |
| `data-copy` | Other marketing text: sub-lines, badges, quotes |
| `data-ui` | Real app UI: a capture, a faithful rebuild, or a call-out from either. Counts as "app in use"; mark only what is true |
| `data-key` | On `header`, `search`, `universal` and `feature`: art that must stay in the safe area |
| `data-soft` | A picture blurred or enlarged on purpose; skips the "enlarged" check |
| `data-bleed` | Text cut by an edge on purpose, such as a `wall` |
| `data-pattern`, `data-alt` | Pattern name; alt text for Google Play, 140 characters |
| `.across` | A child of the strip, positioned in strip coordinates, for art over several panels |

Panels have no stacking context, so `z-index` works across the whole strip. Set the ground on `.strip`, or per `.panel` when it changes.

Sizes are CSS px on the canvas from `shots.py targets`; the output is 2 or 3 times that. Use variables for the shared numbers (`--top`, `--head`, `--device-top`), so feature panels stay identical.

## Captures

Real screens in the listing's language. This is often the longest part of the job, so start it before the concepts:

1. Look for a build that is already installed on a simulator, emulator or phone, or for earlier captures. Build only when there is none.
2. Fill it with the data of a proud user: real-looking names, full lists, good photos the project has the rights to, no real person's data. An import file, a seed script or the app's own backup is faster than tapping.
3. Hide what a user never sees: developer menu, warnings, debug banners, "Open in app?" alerts. A release build has none of them.
4. Note what a simulator cannot do (camera, some Vision and Metal features, purchases) and take those screens on a phone, or list them as stand-ins to retake.
5. Take every screen on the same device, so the camera cut-out, status bar and corners match across the set.

```bash
# use the device's id: "booted" is ambiguous with two running. Save to a temp folder first, since writing to an external disk can hang
xcrun simctl status_bar "$ID" override --time 9:41 --batteryState discharging --batteryLevel 100 --cellularBars 4 --wifiBars 3
xcrun simctl io "$ID" screenshot "$TMPDIR/deck.png" && cp "$TMPDIR/deck.png" captures/

adb shell settings put global sysui_demo_allowed 1
adb shell am broadcast -a com.android.systemui.demo -e command clock -e hhmm 1230
adb shell am broadcast -a com.android.systemui.demo -e command battery -e level 100 -e plugged false
adb shell am broadcast -a com.android.systemui.demo -e command network -e wifi show -e level 4 -e mobile show -e datatype none
adb shell am broadcast -a com.android.systemui.demo -e command notifications -e visible false
adb exec-out screencap -p > captures/deck-android.png
```

If the app cannot run here, ask the user for captures. Rebuilding a screen from its real component is normal work here; direction.md, "Staging the UI", says what must stay true. A screen the app does not have gets the listing rejected. The current code beats old captures and old docs: check that the screen still looks and works that way.

A capture already contains its status bar. Look at the clock (some systems print 09:41 for `--time 9:41`; pass the full date form if so) and at the camera cut-out, which shows in some captures and not in others. Drawing a black pill over the same spot on every phone is quicker than retaking.

For camera and motion apps the best screen lasts a tenth of a second. Record the real phone (QuickTime, or the system recorder), step through the frames with `ffmpeg -ss <t> -i rec.mov -frames:v 1 frame.png`, and take the sharp one. Dress the set first: a plain bright room, no brands, no bystanders, nothing the user would not want public.

Captures must show the version that is on sale. Write down the build or date of each one, compare old ones with the current app, and list any you could not match.

When you redraw a detail larger (a damage number, a badge), remove or fully cover the original under it, and check that at full size.

When a panel shows a feature that needs a purchase, add a small `data-copy` line under the caption ("Some scenes need Pro"), readable at gallery size.

## Device

`.phone` in kit.css is a neutral drawn phone with a metal edge; `.screen.full` gives it full height for a rebuilt screen, `.island` and `.status` complete it. `.device` in base.css is the plain one. Set `--d`, `left`, `top`. Both crop, tilt and overlap freely. Keep one width for the whole set.

Apple's official bezels may be used only straight, whole, uncovered, without added shadow, and may not be put in a public repo. Google asks for no device frames at all on Play, where a bare rounded screen works well.

## Lifted call-out

Cut the row out of the full-size capture, then show it larger than on the phone:

```bash
magick captures/deck.png -crop 1180x210+70+1240 +repage art/row.png
```

```html
<div class="lift" data-ui style="left:24px;top:520px;width:392px;border-radius:22px;overflow:hidden;z-index:3"><img src="art/row.png" style="width:100%;display:block" alt=""></div>
```

Dim what is behind it: a `linear-gradient` overlay inside `.screen`, or `mask-image: linear-gradient(#000 55%, transparent)` on the device.

## Art

- First choice is what the app really makes, exported from the app at full size. Then photos the project owns or licensed. Then drawn SVG.
- `shots.py cut` lifts a subject from a photo (macOS). Check the edge at 200% on the final ground. Paint out printed logos with the cloth beside them. Combine person and prop once into one PNG, with the contact shadow between them, and use that file on every page.
- Characters: pose and dress them with the app's own rig or parts when the repo has them, instead of reusing one stock pose. A raised arm, a wide stance and a second outfit give three panels.
- App art drawn for a dark screen can vanish on a bright ground. Recolour the few fills that match the ground, close hairlines between shapes with a stroke in the same colour, and render SVG at 2 to 3 times its size on the canvas.
- `clip-path` also cuts a `drop-shadow` on the same element into a hard line: use negative insets, `inset(-80px -80px 24% -80px)`, or put the shadow on a parent.
- Image models suit one hero object, a hand, or a scene behind the UI. Follow the user's cost rules, prompt for the set's light direction and a plain ground, generate at 1K to 2K. App UI and lettering stay HTML.
- Apple's emoji art may not ship in pictures; Fluent Emoji (MIT) is free to use.
- Third-party logos, app icons and people need permission. Someone else's screenshots are for study: take the principle, never the art.

Shadow under a standing object: a blurred dark ellipse, wide and faint. Shadow of a transparent PNG: `filter: drop-shadow()`, since `box-shadow` draws the box.

## Fonts

`shots.py font "Name" -o fonts` downloads an OFL family from Google Fonts and prints its `@font-face` rules and languages. Paste the rules into the page. Keep the licence file. The render fails when a file is missing or a caption needs letters the font lacks.

Tracking: `letter-spacing` of -0.01 to -0.03em suits large type, up to -0.05em for a wide black; none for Arabic. Condensed faces need a little `word-spacing` (0.08em). Heavy faces touch first, so look at pairs such as "rd", "ca" and "fi" at full size, and loosen the line or switch off the ligature when they merge. Use `text-wrap: balance` for sub-lines and `<br>` for headlines.

## Render notes

- The render stops if the page moves between captures. No video, canvas loop or random values; pictures only.
- Keep `backdrop-filter` glass on a semi-opaque fill, so it still reads if the blur is weak.
- Output is sRGB without alpha. `--also WxH` resizes only to the same shape (`1206x2622`, `1290x2796`, `1284x2778`); another shape needs its own page.
- `review.png` shows the store's own gap between panels. Nothing is lost in that gap.
