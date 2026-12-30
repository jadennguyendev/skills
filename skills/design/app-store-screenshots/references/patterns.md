# Patterns

Measured in December 2026 on 32 reference panels from strong agency sets and 39 live App Store sets. The numbers describe what good sets look like. No data ties them to installs, so break one on purpose when the hook asks for it.

W is panel width, H panel height. Letter height means the capitals, not the font size.

## Proportions

| Part | Feature panel | Panel 1 |
|---|---|---|
| Letter height | 3 to 4% H (7 to 9% W) | 5 to 8% H, 1.5 to 2.5 times the feature size |
| Lines | 2 | 3, or 2 top and 2 bottom |
| Line height | 1.0 for heavy faces, 1.12 for regular | 0.92 to 1.0 |
| First letters from the top | 5 to 7% H | 5 to 10% H |
| Text width | up to 0.75 W | up to 0.84 W, about 9 or 10 characters a line at full size |
| Sub-line | 45 to 60% of the headline size | same |
| Headline to device | 4 to 6% H | 4% H, or the object overlaps the type |
| Device width | 0.74 to 0.85 W | 0.70 to 0.80 W, or no device |
| Trust mark | small, 5 to 7% H above the bottom edge | 0.6 to 0.75 W wide |

A phone under a two-line caption starts at 19 to 22% H. At 0.78 W it then ends near 93% H: almost whole, with a thin strip below, which looks like a mistake. Choose one:

- **Widen it** to 0.90 to 1.0 W, so the bottom edge cuts it. The default, and it makes the UI bigger.
- **Lower it** to 27% H or more, only with something in the band above: a sub-line, an object breaking out of the screen, a call-out. An empty band over 7% H between caption and phone reads as unfinished.
- **Show it whole**, smaller, with real space on all sides.

## Compositions

Use five or more different ones in a set of eight, never the same one three times running. Write the name in `data-pattern`.

| Pattern | Use when | Build |
|---|---|---|
| `hero` | Panel 1: the app has a result, a character or a face | Cut-out 0.7 to 1.1 W, overlapping the headline or a UI card behind it, one ground shadow, cut or faded at the bottom |
| `bleed-bottom` | The top half of the screen makes the point | Headline, then a device running off the bottom |
| `bleed-top` | The point is a sheet, tab bar or toast | Device hangs from above and ends at 60 to 67% H, copy below |
| `span` | Panels 1 and 2, seen side by side | One object across the seam. Words, eyes and numbers stay off the seam |
| `lift` | One row of a dense screen is the benefit | That row at 1.1 to 1.3 times, 2 to 10% W past the device edge, 7 to 15% H tall, over a dimmed or faded screen |
| `object` | The output is nicer than the interface | The thing itself at 0.75 to 0.93 W, no phone. A subject breaking out of its own frame is the strongest version |
| `pop-out` | The subject belongs to a frame: a card, a photo, a window | Two copies of one cut-out: the lower clipped by the frame's window, the upper showing only the head and one limb, past the frame's edge. The body never leaves the frame, so no cut edge shows |
| `tilt` | A change of pace, twice a set at most | The whole phone group rotated |
| `before-after` | The app transforms something | One picture split by a hard line at 45 to 65%, not two phones |
| `grid` | Range: themes, items, a collection | 3 columns, outer ones cut by the edges, one cell may hold text. More than about 12 items turn to noise at search size: a few big, the rest a quiet texture |
| `lineup` | The app has characters, outfits or products | Three figures, the main one in front and lower, the others larger or higher behind, cut by the edges |
| `versus` | A match, a race, before against after | Ground split on a diagonal in two colours, one figure each side, contact point in the middle, the score as lifted UI below |
| `number` | One true number is the benefit | Digits 0.15 to 0.30 W tall, nothing competing |
| `quote` | Real proof exists | Half a panel beside a picture, quote at headline size |
| `wall` | "Works with all of these" | A list at headline size fading from full to 40% opacity |

When what the app makes is an object (a card, a photo, a plan), that object is the hero and the phone is second. Card apps that shrink cards into phones lose the appeal of the cards.

Endings for a phone other than a plain cut: a fade into the ground with the trust mark in it, a torn edge, a hill or table line in front, blurred lower rows.

## Type

One pairing for the whole set. The contrast sits inside the headline: set-up words quiet, benefit words loud, letter heights equal. One ink colour, no outline and no drop shadow on the letters. Tight lines make descenders hit the line below ("Slay" over "monsters"): keep at least 6 css px clear.

| Voice | Pairing | Free fonts (OFL; V = Vietnamese) |
|---|---|---|
| Loud, blunt | Condensed black over wide black | Archivo at `font-stretch: 62%` and `125%` (V) |
| Editorial, premium | High-contrast italic serif over heavy grotesque | Playfair Display italic (V), Instrument Serif italic; with Archivo (V) |
| Crafted, warm | Soft serif with mono capitals | Fraunces (V) with Geist Mono (V) |
| Calm | Heavy grotesque over light text serif | Hanken Grotesk (V) with Source Serif 4 (V) |
| Friendly | Rounded geometric, two weights | Nunito 900 (V), Baloo 2 (V), Lexend (V), Fredoka |
| Neutral, many languages | One family, light then bold | Inter Tight (V), Plus Jakarta Sans (V), Bricolage Grotesque (V) |
| Sporty, posters | Condensed capitals with a small serif | Anton (V), League Gothic (V), Big Shoulders (V) |

The app's brand typeface comes first if its licence allows marketing pictures. San Francisco is licensed for interface mock-ups, so it stays inside real captures.

## Colour and depth

- Two or three colours: ground, ink, one accent. The accent marks the loud word, one call-out and the trust mark.
- One ground for the whole set, or a planned change per panel with type and layout held still.
- Pick the ground against the shelf: it should be the colour the neighbours do not have, and still be the brand's.
- Depth comes from the layers in direction.md, then one light direction and soft wide shadows. A call-out on a dark ground glows in its own colour.
- Dim or fade the screen behind a lifted call-out.
- One big object crosses a seam once, at the front. A thin connector (line, arrow, hill, texture) may run behind everything.

## Tells of a template or of AI

- The same centred phone on every panel, whole, with empty bands above and below.
- Purple to blue gradient, glowing blobs or sparkles that have nothing to do with the app.
- A small pill above every headline; a sub-line that repeats it; two floating chips on every phone.
- Feature names as captions.
- Raw captures shrunk into the phone with nothing enlarged; or the whole screen blurred, so nothing on it is real.
- A flat ground with nothing behind the phone.
- Thick outlines on type; every panel in capitals.
- A wall of small items (monsters, icons, avatars) in place of one strong one.
- Things that nearly touch: a letter and an arm, a crown and a word, a tile and its row.
- A photo cut-out with a printed logo, a stepped edge or a bright rim.
- Items shown beside a character that are not the ones it wears.
- One word alone on the last line; headline size drifting between panels.
- Generated art whose light, line or finish differs from its neighbours; broken letters or hands.
- Laurels around something that is not an award.
