# Construction

## Source SVG contract

```svg
<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 1024 1024">
  <defs>
    <linearGradient id="tile" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#ff9a4a"/><stop offset="1" stop-color="#ff5a2e"/>
    </linearGradient>
    <path id="body" fill-rule="evenodd" d="...outline... Z ...left eye... Z ...right eye... Z"/>
    <clipPath id="in"><use xlink:href="#body" clip-rule="evenodd"/></clipPath>
  </defs>
  <rect id="bg" width="1024" height="1024" fill="url(#tile)" data-dark="#5a2413,#2b0f08"/>
  <g id="layer-body">...</g>
  <g id="layer-badge">...</g>
</svg>
```

- `bg` is square and full-bleed: a hex fill or a top-to-bottom gradient. The system rounds the corners. A grid, scene or second colour goes in its own `layer-`.
- `data-dark` (optional) sets the tile in iOS Dark mode: one or two hex colours, top then bottom.
- Everything visible sits in a top-level `<g id="layer-NAME">`, back to front. Two or three layers is plenty; split only where parts should float apart.
- Baked lighting carries `class="fx"`. Filters and masks appear only there.
- Features are holes: put them as subpaths in the body path with `fill-rule="evenodd"`. Paint a feature only when it needs its own colour, and give it `class="cut"` so Android's one-tone icon shows it as a hole.
- `evenodd` turns overlaps into holes too. Keep limbs and other overlapping parts as separate paths in the same layer, and leave only true holes in the body path.
- A body that runs off the tile is drawn well past 0 and 1024, so Android's parallax shows no cut edge.
- Text becomes paths.

Lean a subject with one `rotate(a 512 512)` on a group inside the layer. Oval hole centred at (cx, cy): `M cx-rx cy A rx ry 0 1 0 cx+rx cy A rx ry 0 1 0 cx-rx cy Z`.

Wedge-cut eye, centred on 0,0, looking right:
`M0 -78 A52 78 0 1 0 0 78 A52 78 0 0 0 49 28 L6 4 L51 -16 A52 78 0 0 0 0 -78 Z`

**Folded or overlapping parts**: one path per part, back to front. Give each its own `layer-` when they should float apart in iOS; keep parts of one surface in one layer. Separate them with a real tone step in the flat fill (the hidden or folded face 15-25% darker), then add an `fx` shadow clipped to the part behind. iOS drops the `fx` shadow, so the tone step must hold alone.

Keep curves clean: few anchors, tangents continuous through smooth joins, and corners rounded by at least 6 units even when they should look sharp.

## Finishes

The snippets go inside a `layer-` group, in this order.

**Lit body** - the default. Tinted shadow, white-to-tint gradient, thin rim that fades downward.

```svg
<use class="fx" xlink:href="#body" transform="translate(0 30)" fill="TILE_HUE_DARK" opacity=".55" filter="url(#blur26)"/>
<use xlink:href="#body" fill="url(#white-to-tile-tint)"/>
<g class="fx" clip-path="url(#in)"><use xlink:href="#body" fill="none" stroke="url(#rim)" stroke-width="14"/></g>
```

`rim` is a top-to-bottom gradient from white to white at 15% opacity: an even rim looks like wire at full size. For a coloured body the rim is a lighter tone of the body, not white. For volume, add a blurred darker ellipse, clipped to the body, along its lower edge.

**Sticker** - thick outline, flat fill, no rim. Stroke the body with `stroke-width="96"` and round joins behind the fill: 48 units show, 4-5% of the tile.

**Iridescent** - pale body, then 3-4 circles clipped to it, each a radial gradient from one hue to the same hue at zero opacity. Neighbouring hues, one of them dominant, with the top left pale. Radial gradients rather than blurs, because they survive the iOS export. Add the lit body's shadow and rim.

**Flat** - body fill with at most a 10% lightness shift. For glyphs and negative-space ideas.

Blur: `<filter id="blur26" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="26"/></filter>`

## Appearances

iOS adds its own rim, highlight and shadow to each layer, recolours the art in clear and tinted modes, and swaps the tile in Dark. Android themed icons keep only one tone.

| Seen in appearances.png | Fix |
|---|---|
| Black outline or black body disappears in Dark | Set `data-dark` to a mid-tone of the tile's hue instead of near-black |
| Dark tile is muddy (the light tile was cream or white) | Set `data-dark` to a deep, saturated tone of the body's hue or its opposite, such as navy |
| The tell is gone in tinted or themed modes | Cut the feature as a hole; for Android alone, `class="cut"` is enough |
| Whole icon is dim in TintedDark | Lighten the body: its lightness becomes the glow |
| Two parts merge into one blob | Raise their lightness difference, or cut a gap of 2% or more between them |
| Default looks muddy or double-lit | A highlight or shadow lacks `class="fx"` |
| Body looks empty next to the 1024 PNG | Move real colour, such as gradients, out of `fx` into the flat layer |

Glass strength, translucency and per-mode tweaks are done by hand in Icon Composer: open the `.icon` file there. `export` refuses to overwrite an existing `.icon` for that reason; `--force` replaces it.
