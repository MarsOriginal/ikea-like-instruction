# Content model: `instruction.json`

`build.py` resolves file paths relative to `instruction.json`. Set the **top-level**
`profile` to `"guide"` for everyday instructions or `"work"` for a controlled WI.
Existing files without this field use `work`. Set `doc.lang` to `"en"` (default) or
`"zh-CN"` for the generated labels. Write the supplied text and diagram labels in
the reader's language.

## Everyday guide

```json
{
  "profile": "guide",
  "doc": {
    "lang": "zh-CN",
    "title": "用聪明杯泡金骏眉",
    "mode": "schematic",
    "subtitle": "一人份浸泡式红茶",
    "facts": [{ "label": "投茶量", "value": "3 g" }],
    "preparation": "准备聪明杯、适配的滤纸、茶杯和计时器。"
  },
  "steps": [
    {
      "title": "让茶汤流入杯中",
      "figure": {
        "src": "figures/04-drain.svg",
        "alt": "滤杯放在茶杯上，茶汤从底阀流入杯中。"
      },
      "checks": ["底部的茶汤已流尽。"]
    }
  ]
}
```

The example above shows the shape of one step. Supply a local figure file for each
step. See the repository's `examples/clever-jinjunmei/` directory for a complete
buildable booklet. Required fields are `doc.title`, `doc.mode`, and at least one
step with a title and figure. Choose `schematic`, `photo` or `illustration` and
use the corresponding figure rules below.

The guide cover accepts optional `doc.cover_figure`, `subtitle`, `facts` and
`preparation`. Use facts for the settings someone needs at a glance and preparation for
the items to have ready. Omit empty inventories. Use the shared `parts` and `tools`
fields below when a separate materials sheet helps. Part numbers are optional in a guide.
Use a step's optional `source` to record an equipment reference, recipe or authored
test setting in the build report.

## Controlled work instruction

Fields marked * are required for this profile.

```jsonc
{
  "doc": {
    "number": "WI-001",            // * document number, printed on every sheet
    "title": "Antenna Installation", // * printed on every sheet
    "revision": "V1",              // *
    "mode": "photo",               // * "photo" | "illustration"
    "name": "ANTENNA",             //   big cover name (default: title in capitals)
    "date": "2026-11-30",
    "company": "Example Co.",      //   printed in the document block
    "models": ["Model A", "Model B"],
    "source": "WI-001.xlsm, sheets 1-5",  // what this document was built from
    "badges": ["9 steps", "1 operator"],  // cover badges — facts from the source only
    "cover_figure": { /* figure */ }
  },

  "parts": [
    {
      "item": 1,                   // * source item number — never renumber
      "name": "Antenna base",      // *
      "qty": 1,                    // * number or text ("as req.")
      "part_no": "",               //   blank → open item for controlled work
      "torque": "",                //   e.g. "2.5 N·m"; blank is fine if not applicable
      "note": "",
      "image": "img/part-1.png",   //   picture of the part (crop or drawing)
      "symbol": "screw"            //   or a built-in symbol if no picture exists
    }
  ],

  "tools": [
    { "id": "drill", "name": "Drill", "spec": "Ø10 mm bit", "symbol": "drill" }
  ],

  "steps": [
    {
      "title": "Drill one Ø10 mm hole in the base",   // * imperative, ≤ 60 characters
      "source": "Sheet 01 · Req. 1",                   // * where this step comes from
      "size": "full",                                  //   "full" (default) | "half"
      "text": "Confirm the hole position first.",      //   ≤ 200 characters
      "figure": { /* figure */ },                      // *
      "inset": {                                       //   optional action sketch
        "src": "img/fixing-detail.svg",
        "caption": "One screw per mounting hole",
        "source": "Sheet 02 · Req. 3"
      },
      "uses": [ { "item": 1, "qty": 1 } ],             //   items consumed or worked on
      "tools": ["drill"],                              //   tool ids
      "notes": ["…"],                                  //   ⓘ information
      "warnings": ["…"],                               //   ⚠ from the source only
      "checks": ["Hole edge is free of burrs"],        //   ✓ quality checks
      "lookalike": [                                   //   look-alike part check
        { "label": "Screw 4.2 × 19", "image": "img/screw-19.png" },
        { "label": "Screw 4.2 × 25", "image": "img/screw-25.png", "wrong": true }
      ],
      "compare": {                                     //   ✓ / ✕ pair
        "ok": { "caption": "One unbroken bead", "figure": { } },
        "no": { "caption": "Gaps let water under the base", "figure": { } }
      }
    }
  ],

  "open_items": [ { "text": "Torque for item 3 not specified", "source": "Parts list" } ],
  "revisions":  [ { "rev": "V1", "date": "", "by": "", "change": "First issue" } ],
  "signoff": {
    "prepared": { "name": "", "date": "" },
    "checked":  { "name": "", "date": "" },
    "approved": { "name": "", "date": "" }
  }
}
```

For each item with a numeric `qty`,
the sum of `uses[].qty` over all steps must equal `parts[].qty` (items worked on in several
steps without being consumed again can set `"count": false` on the later uses).

The printed booklet ends on the final operation. The production cover reflects release
status. The build report and job JSON preserve open items with their sources, figure
references, revisions and approval metadata.

## Figure

```jsonc
{
  "src": "img/step-01.jpg",   // * local .jpg/.png or .svg for line artwork
  "kind": "photo",            //   defaults to doc.mode
  "unedited": false,          //   photo used as shot, no prep_photo.py → no edit log needed
  "geometry": "measured",     //   illustration: "cad" | "measured" | "estimated"
  "crop": [x, y, w, h],       //   show only this part of the image (in image pixels)
  "caption": "",
  "alt": "Drill bit aligned with the marked centre",
  "overlays": [ /* overlay */ ]
}
```

For a schematic, set `doc.mode` to `"schematic"` in a guide. The figure describes
the motion or state of the object. Omit `geometry`; that field describes the dimensional
evidence behind a technical illustration. For a photo, mark an original as `unedited`
or supply the edit log created by `prep_photo.py`. Use `alt` to describe the action and
its distinguishing feature. Add a visible `caption` only if it adds information.

## Overlays

Coordinates are in the figure's own pixels (photos) or viewBox units (SVG), measured on the
*uncropped* image. Sizes (line weight, balloon radius, text) are scaled automatically so they
look the same on paper whatever the image resolution.

| `t` | fields | draws |
|---|---|---|
| `balloon` | `n`, `at` [x,y], optional `to` [x,y] | circled item number, leader line to `to` |
| `arrow` | `from`, `to`, optional `bend` (−1…1), `dash` | motion arrow (curved if `bend`) |
| `rotate` | `at`, `r`, `dir` "cw"/"ccw" | rotation arrow around a point |
| `zoom` | `from` [x,y,r], `at` [x,y,R] | magnifier circle of the same image |
| `box` | `rect` [x,y,w,h] | dashed region |
| `circle` | `at`, `r`, optional `dash` | ring around a point |
| `count` | `text` ("6×"), `at` | quantity mark |
| `label` | `text`, `at`, optional `anchor` start/middle/end | text on a white backing |
| `bead` | `points` [[x,y]…], optional `closed` | sealant / adhesive path |
| `line` | `points`, optional `dash` | plain or dashed line work |
| `mark` | `ok` true/false, `at` | ✓ or ✕ badge |
| `cross` | `rect` | large ✕ over an area (wrong example) |
| `svg` | `markup` | raw SVG in figure coordinates (last resort) |

## Built-in symbols

`drill`, `driver`, `caulk-gun`, `tape`, `knife`, `wrench`, `hand`, `screw`, `person`, `two-person`.
