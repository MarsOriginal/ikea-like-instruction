# ikea-like-instruction

An agent skill for building picture-first instruction booklets, from a controlled
assembly procedure to a recipe you can follow at the kitchen counter. It produces
self-contained HTML and an A4 portrait PDF from the same layout.

Not affiliated with or endorsed by IKEA.

## Choose a booklet

| Profile | Example | What readers see |
|---|---|---|
| `work` (default) | Assembly from an Excel WI, CAD drawing or shop-floor photos | Document and revision identifiers, release status, numbered operations and source references. Parts, specified tools and inspection criteria appear where needed. |
| `guide` | Brewing tea, setting up a device or cleaning equipment | A cover with the essentials, illustrated actions and observable results. Quantities, settings and preparation can go directly on the cover. |

Both profiles support photos with edit provenance and geometry-based technical
illustrations. Guides also support original schematics of an action or state change.
Numbered steps, motion arrows, zooms and quantity marks carry the instructions.
Both exports end at the final step. Open items, revision and approval details stay
in the job records.

## Install

Claude Code — copy the skill folder into your skills directory:

```powershell
Copy-Item -Recurse skills\ikea-like-instruction $HOME\.claude\skills\
```

Python 3.10+ with:

```powershell
python -m pip install -r requirements.txt
```

PDF export uses Microsoft Edge or Google Chrome in headless mode.

## Use

> Make an ikea-like instruction from `WI-012.xlsm`, photo mode.

> 用中文做一份用聪明杯泡金骏眉的图解。画清楚浸泡时滤杯放在哪里，以及怎样开始出汤。

The [Clever Dripper example](examples/clever-jinjunmei/) includes an editable Chinese
guide and its schematic figures. Open the [printable PDF](examples/clever-jinjunmei/out/用聪明杯泡金骏眉.pdf)
or the [self-contained HTML](examples/clever-jinjunmei/out/用聪明杯泡金骏眉.html).
To rebuild it from the repository root, run
`python skills/ikea-like-instruction/scripts/build.py examples/clever-jinjunmei/instruction.json`,
then pass the resulting HTML path to `python skills/ikea-like-instruction/scripts/export_pdf.py`.
The exporter writes the PDF beside the HTML and renders each page for review.

## Layout

```
skills/ikea-like-instruction/
├── SKILL.md                    workflow and non-negotiables
├── reference/
│   ├── visual-grammar.md       the picture language and why each rule exists
│   ├── photo-mode.md           allowed edits, traceability, how to shoot source photos
│   ├── illustration-mode.md    geometry sources, iso.py model format, camera
│   ├── content-model.md        instruction.json schema, overlays, symbols
│   └── qa-checklist.md         source audit and release checks
├── assets/template.html        A4 print template, symbol library, layout self-check
└── scripts/
    ├── read_wi.py              Excel WI -> source.json + images (with balloon targets)
    ├── prep_photo.py           photo-mode processing with edit log
    ├── map_points.py           carry coordinates onto a prepared photo
    ├── iso.py                  millimetre model -> isometric line illustration
    ├── build.py                instruction.json -> HTML, with validation report
    └── export_pdf.py           HTML -> A4 PDF, page checks, page images for review
```

## Keep company data out of this repository

Keep private job inputs and exports outside the repository or in its ignored `work/` or
`local/` folders. The public example can be rebuilt from its checked-in assets.

## License

MIT — see [LICENSE](LICENSE). The license covers the skill (code, template and documentation),
not the instructions you produce with it or the source material you feed it.
