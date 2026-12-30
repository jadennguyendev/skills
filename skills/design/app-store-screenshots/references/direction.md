# Art direction

What separates agency work from a tidy first attempt. Read before the concepts; come back for each panel.

## The board

The board is the bar: whole live sets, seen large, next to ours. `shots.py shelf` shows what we compete with; `shots.py board` shows how good we must be.

```bash
shots.py board --app 1503524513 --app 6756827348 --app 1645639057 -o board          # benchmark
shots.py board --mine out/iphone --app 1503524513 --app 6756827348 -o board-check   # ours on top of it
```

Take 4 to 6 sets: any the user sent, then the ones below nearest in mood. They were live in December 2026 and change, so look before trusting one. Study only: take the principle, never the art, and keep the pictures out of any repo.

| App | Id | Study it for |
|---|---|---|
| Fortelling | 1503524513 | Blocks of colour that change per panel, one line joining panels, props on a desk, highlighted words |
| Cheat Day | 1438254150 | White ground, hands holding the product, one lifted card per panel, copy above and below |
| Refocus | 1645639057 | A dense dark UI reduced to one glowing row, a prop breaking out |
| WalkBlock | 6756827348 | Dark set with one accent, a 3D figure as hook, UI rebuilt to one control |
| Keepbox | 6742782490 | Tinted ground and tinted phone per panel, faded UI, the user's own things as hero |
| ElevenReader | 6479373050 | Photo of a person among floating UI, quiet and loud type sizes |
| CosmosTune | 6752117225 | Black set, one light effect used on type and cards |
| Raena | 6746026925 | A mascot across panels 1 and 2, copy split by the phone |
| Parrot | 6736955121 | A mascot that walks through every panel, a comparison panel |
| Any Distance | 1545233932 | Ground moving through one gradient, a phone cut by the seam, a wall of words |
| Cardora | 6762001564 | The object bursting out of its frame, a light beam across a seam |

For each, write one line: what is the hero, what happens to the UI, what is behind it. Those lines are your menu.

## Assets before layout

A set is as good as its hero. CSS cannot rescue a weak one, so collect these first and look at each alone, large:

1. **The app's own art**, exported at full quality: SVG, 3D, stickers, characters, the thing it makes. Find it in the repo before drawing anything. Trim it to its content (`magick in.png -trim +repage out.png`); app art is often drawn on a large empty canvas.
2. **A person, a hand or a real object** when the benefit happens to a person: exercise, food, sleep, pets, travel. Photo of the act itself, face visible, light from the side, whole limbs, plain clothes without a logo. Free licences for commercial use: Unsplash, Pexels, and CC0 collections. Where the first two refuse automated search, `https://wordpress.org/photos/wp-json/wp/v2/photos?search=cat` is an open CC0 API with large files; Wikimedia Commons and rawpixel's public domain set also work, with the licence checked per file. Look at 20, download 3, keep the licence and link in `assets.md`. `shots.py cut photo.jpg -o art/person.png` lifts the subject, fills pinholes and trims.
3. **Generated art** for what neither has: one prop, a texture, a scene. Follow the user's cost rules.
4. **Real captures** and the app's component code, for staging. An object the app makes (a card, a ticket, a plan) can be rebuilt once in HTML from that code and saved with `shots.py asset card.html -o art/card.png`.

No hero found? Say so to the user and name the one picture that would lift the set. Do not fill the hole with a composed pose, clip art or a crowd of small items.

## Layers

Every panel is built from back to front. Four layers at least; a flat ground and a phone is two.

| Layer | Job | Kit class |
|---|---|---|
| Ground | A tint, gradient or texture with a light and a dark end | `.grain` |
| Light | One soft source behind the hero, in the brand's warm or cool | `.bloom` `.haze` `.vignette` |
| Scenery | The app's world, large, cropped, low contrast | |
| Device | Cropped, faded or tilted, often behind the hero | `.phone` `.fade-out` `.torn` |
| Lifted UI | The one thing this panel is about, past the phone's edge | `.card` `.glow` `.glass` `.dim` |
| Hero or prop | In front, crossing an edge of the thing behind it | `.contact` for its shadow |
| Mark | A pill, a laurel, a connector to the next panel | `.pill` |

Write the list per panel in the storyboard before building it: "storm sky / gold bloom behind the boss / tower screen dimmed / boss card lifted / two bosses in front / no mark".

## Staging the UI

A phone screen shown at a third of its size says nothing. The benchmark sets **stage** it:

1. Pick the one part of the screen that proves the caption.
2. Rebuild it in HTML from the app's real component: its colours, radius, icons, font, wording and numbers that could really occur. Read the component's source; do not guess.
3. Make it 1.2 to 2 times larger than on the phone, so its text reads at gallery size, and let it pass the phone's edge.
4. Quiet the rest: remove rows, dim, blur, fade it into the ground.
5. Lay the hero over a corner of it.

Staging may leave things out and enlarge them. It may not add a feature, a number the app cannot reach, a control it lacks, or a result it does not give. When a screen is rebuilt, tell the user which one.

## Key visual

Panels 1 and 2 decide the set, and take half of the time. They hold the hero, the type and the light, and everything after copies them. Finish these two at full size, with every layer, before building panel 3.

- The hero fills 60% or more of panel 1 and overlaps something: the headline, a card, the seam.
- Two things in one picture tell the story: a person and a monster, a photo and the card it becomes, a burger and its number.
- Something leads into panel 2: an object across the seam, a line, a sentence, a look.

## Rhythm of a set of eight

- Grounds change in planned groups (day, night, day), never at random and rarely all alike.
- Copy sits at the top in most panels and at the bottom, or split, in two or three.
- At least two panels have no phone, and one is nearly empty or nearly all object.
- One device repeats in small: the mascot, a line, a highlight. That thread makes eight pictures a set.
- Two or three colours and the same type all through; the variety is in the staging.
