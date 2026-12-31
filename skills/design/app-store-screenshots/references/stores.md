# Stores

Checked on 30 December 2026. Sizes change: with an App Store Connect login, `asc screenshots sizes --all` and `asc asset-library specs` give the current ones.

## App Store screenshots

- 1 to 10 per device size and language, PNG or JPEG, no alpha. Portrait shows three in search, landscape one.
- `iphone` at 1320x2868 scales down to other iPhones. Apple's page also asks for the medium size in one place, so add `--also 1206x2622`.
- `ipad` at 2064x2752 is required if the app runs on iPad.
- iPhone Duo screenshots (1398x2034 closed, 2007x2853 open) become required in April 2027 for apps built with the iOS 27.1 SDK or later. The shape is much squarer, about 1:1.4: give the headline a third of the height, or put copy beside the device on the open size.

Review rules that shape the design:

| Rule | Meaning |
|---|---|
| 2.3.3 App in use | More than half of the panels, per device, show the real app. A tiny phone behind big type does not count. One screen spread over several panels is fine |
| 2.3.7 | No prices, discounts or terms |
| 2.3.2 | Say so when a shown feature needs a purchase ("Pro") |
| 2.3.8 | Everything suits age 4+, whatever the app's rating. No "for kids" outside the Kids Category |
| 2.3.9 | Rights to all material; made-up names in accounts |
| 2.3.10 | No other mobile platform or store |
| Apple recognition | No Editor's Choice, App of the Day or Apple Design Award marks, and no Apple logo |
| Other claims | Verifiable, or out. Your own rating or user count is not covered by an Apple rule; use it only if true and current |

## Header and Search Results

Optional pictures or videos for iOS 27 and iPadOS 27 or later, live since 5 October 2026. The header sits at the top of the product page. The search asset takes the place of the screenshots in search. An approved one can be swapped on a live version without an app update.

| Page | Output | Format | Safe area |
|---|---|---|---|
| `header` | 3840x1646, 21:9 | PNG | 43% x 40%, centred |
| `search` | 3840x2560, 3:2 | PNG or JPEG | 56% x 40%, centred |
| `universal` | 5244x2950, 16:9 | PNG | 27% x 33%, centred across but at 39% of the height |

Make two pictures. The universal safe area is so small that it serves neither place well; use it only when the user wants one file.

- **Header**: one idea, for a first-time visitor who already sees the name and icon below it. Mostly brand art with the product as hero; words are optional. On iPhone it is cropped to about 1.5:1 and runs under the status bar and round buttons, so its top edge is background only.
- **Search**: the job of panel 1 in one landscape tile about 370 pt wide. State the obvious: what the app is and one look at it in use. A short phrase plus a phone or the product, letters at least 8% of the canvas height. A layout that fits (css px, canvas 1920x1280): headline of two or three lines at x 424, 440 to 560 wide, starting at y 386; phone or hero 480 to 520 wide at x 1080, running past the safe area at the bottom; loose objects cut by the outer edges.
- Fill the whole canvas with art; keep words, faces and the subject inside the safe area. Mark the subject with `data-key`. A phone may run past the safe area, as long as the part of its screen that makes the point is inside: put `data-key` on that part, not on the device.
- Same colours, type and hook as the screenshots, since people see them one after another.
- One world, one light. A wide canvas has room for the conflict in the hook, so stage it as a single scene: hero and opponent on the same ground, one light source behind them, every cut-out relit to match (rim light, contact shadow, haze with distance), and a clear difference in scale. Two halves with a ground each read as a collage at this size; keep the split for the `versus` panel.
- In search, show the app causing the result: a person or hero doing the action beside the phone, its effect on the screen, and one element breaking out of it. Someone who has never heard of the app should be able to say what it does from this tile alone.
- No prices, web addresses, copyright signs, awards not received, other platforms, or wording such as "download now". Text is localised per language.
- Video: 5 to 30 s at 30 or 60 fps, silent first, seamless loop, slow cuts, and a poster frame that works as the still. Finish the still first.

In App Store Connect: version page, Header and Search Results tab. With the API the placements are `PRODUCT_PAGE_HEADER_ASSET` and `APP_STORE_SEARCH_RESULTS_ASSET`.

## Google Play

| Asset | Rules |
|---|---|
| Phone | 2 to 8, up to 2.3:1, each side 320 to 3840 px, 8 MB, no alpha. Four or more at exact 9:16 and 1080x1920 or larger to qualify for recommendation formats, so use `play-phone`, not the iPhone files |
| Tablet | 4 to 8 per size, 16:9 or 9:16. Little or no added text; it gets cut |
| Foldable | 3 to 8, with one each of 1:1, 4:3 and 10:16. Required from April 2027 for new apps and listing updates. No stretching, no bars |
| Feature graphic | 1024x500, required. Google's cut-off zones measure about 15% per side. It is the picture most people see on the web store and the cover of the video, whose play button sits in the middle |
| Wear OS, TV | Plain UI only: no frame, no added text |

What changes from the App Store set:

1. Lay out again at 9:16: the canvas is about 18% shorter for its width. Shorten the art, never stretch.
2. Real Android captures. No iPhone frame, no iOS status bar, no Apple names, badges or ratings.
3. No device frame if the design allows it.
4. Out by policy or best practice: "#1", "Best", "Top", "Popular", award icons, prices, sales, "Editor's Choice". Google also asks to leave out "Free", "New", "Download now", testimonials and star ratings.
5. Tagline at 20% of the picture or less, and real UI in the first three.
6. Alt text for each picture, up to 140 characters, without "image of".
7. The feature graphic does not repeat the icon, holds little text, and avoids pure white, black or dark grey grounds.

If the Android app does not exist yet, build only what the user asks for and say that its captures are stand-ins.
