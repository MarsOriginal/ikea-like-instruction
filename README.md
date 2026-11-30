# ikea-like-instruction

**Instructions people actually follow.** An agent skill that turns a procedure, a recipe,
an Excel work instruction, photos or CAD views into a picture-first A4 booklet in the
spirit of flat-pack furniture manuals: big step numbers, item balloons, `6×` counts, zoom
circles, crossed-out wrong ways, and as few words as possible.

![Pages from the instant-noodle guide and the toilet-roll work instruction](docs/images/hero.png)

It builds self-contained HTML and a print-ready A4 PDF from the same layout, then
renders every page so the agent can check its own work before you see it.

Not affiliated with or endorsed by IKEA. The product names on the example covers are
invented.

## Examples

All three are built from the files in [`examples/`](examples/). Open the PDF to see the
printed result, or the HTML for the same booklet in a browser.

### NUDELNÖD: instant noodles in a cup

A `guide` with original schematic drawings: a "before you start" page, a zoom on the
fill line, a hot-water warning, and a ✓ 3 minutes / ✕ 1 minute check.
[PDF](examples/instant-noodles/out/Instant-noodles-in-a-cup.pdf) ·
[HTML](examples/instant-noodles/out/Instant-noodles-in-a-cup.html) ·
[source](examples/instant-noodles/instruction.json)

![Instant-noodle guide, all six pages](docs/images/instant-noodles.png)

### RULLBYTE: toilet roll replacement, as a controlled work instruction

The `work` profile on a job everyone has done: document number, revision, part numbers
running up the side of the hardware page, a look-alike check (toilet roll ✓, kitchen roll
✕) and isometric illustrations rendered from millimetre models by `iso.py`. One open item,
"over / under orientation not specified, escalated to management (third time)", keeps it
stamped **DRAFT** until someone signs it off. Exactly as it should.
[PDF](examples/toilet-roll/out/WI-WC-001-Toilet-roll-replacement.pdf) ·
[HTML](examples/toilet-roll/out/WI-WC-001-Toilet-roll-replacement.html) ·
[source](examples/toilet-roll/instruction.json) · [models](examples/toilet-roll/models/)

![Toilet-roll work instruction pages](docs/images/toilet-roll.png)

### TEKOPP: Jin Jun Mei in a Clever Dripper

A calm one: a single cup of tea with the quantities on the cover and every step sourced
from the brewer's and the tea seller's directions.
[PDF](examples/clever-dripper-tea/out/Jin-Jun-Mei-in-a-Clever-Dripper.pdf) ·
[HTML](examples/clever-dripper-tea/out/Jin-Jun-Mei-in-a-Clever-Dripper.html) ·
[source](examples/clever-dripper-tea/instruction.json)

![Clever Dripper tea guide pages](docs/images/clever-dripper-tea.png)

## What makes it feel like a flat-pack manual

- **Cover**: a big product name and the finished object, nothing else to read.
- **Before you start**: framed scenes with the wrong way crossed out: tools you need,
  one person struggling ✕ vs two people ✓, bare floor ✕ vs rug ✓, and who to call when stuck.
- **Hardware page**: parts drawn on their own, the count underneath, the part number
  running up the side.
- **Steps**: one big number per action, a hardware-bag mark when a bag opens, a two-person
  mark when it takes two, zoom circles for the detail, `4×` beside the location.
- **ⓘ and ⚠ panels**: framed, the symbol in the corner.
- **✓ / ✕ pairs and look-alike checks**: the right result next to the likely mistake.
- **Booklet folios**: page numbers on the outer corner.

## Two profiles, three kinds of figures

| Profile | For | Adds |
|---|---|---|
| `guide` | recipes, household jobs, device setup, cleaning | cover facts (amounts, times, settings), "have ready" list |
| `work` (default) | assembly, production, inspection | document number and revision on every page, source reference per step, part numbers, torque, release status and a DRAFT bar while anything is unresolved |

| Figures | How they are made | Rule |
|---|---|---|
| `photo` | real photos, cropped and tone-corrected by `prep_photo.py` | the subject is never retouched; every edit is logged with checksums |
| `illustration` | CAD views, or millimetre models rendered by `iso.py` | needs real geometry; estimated geometry becomes an open item |
| `schematic` (guides) | original simplified line drawings | must match the real object's features and motion |

## Quick start

Copy the skill into your Claude Code skills folder:

```powershell
Copy-Item -Recurse skills\ikea-like-instruction $HOME\.claude\skills\
```

Install Python 3.10+ dependencies (PDF export uses Microsoft Edge or Google Chrome headless):

```powershell
python -m pip install -r requirements.txt
```

Then ask for one:

> Make an ikea-like instruction for descaling our office coffee machine. Funny, but correct.

> Turn `WI-012.xlsm` into an ikea-like work instruction, photo mode.

> Rebuild the toilet-roll example with our real part numbers.

To rebuild an example yourself from the repository root:

```powershell
python skills/ikea-like-instruction/scripts/build.py examples/instant-noodles/instruction.json
```

```powershell
python skills/ikea-like-instruction/scripts/export_pdf.py examples/instant-noodles/out/Instant-noodles-in-a-cup.html
```

## How it works

```
source ─▶ read_wi.py / prep_photo.py / iso.py ─▶ instruction.json ─▶ build.py ─▶ HTML ─▶ export_pdf.py ─▶ PDF + page renders
            (extract, prepare, draw)             (one file per booklet) (validate)                    (check every page)
```

`build.py` refuses what a real document control would refuse: a photo without an edit
log, an illustration without a geometry source, a balloon for a part that is not in the
parts list, quantities that do not add up across steps. `export_pdf.py` fails the build if
a page overflows or spills onto a second sheet.

## Repository layout

```
skills/ikea-like-instruction/
├── SKILL.md                    workflow for the agent
├── reference/                  visual grammar, photo mode, illustration mode, content model, QA checklist
├── assets/template.html        A4 print template, symbol library, layout self-check
└── scripts/
    ├── read_wi.py              Excel WI -> source.json + images (with balloon targets)
    ├── prep_photo.py           photo processing with an edit log
    ├── map_points.py           carry coordinates onto a prepared photo
    ├── iso.py                  millimetre model -> isometric line illustration
    ├── build.py                instruction.json -> HTML, with a validation report
    └── export_pdf.py           HTML -> A4 PDF, page checks, page images for review
examples/                       buildable booklets with their figures and outputs
docs/images/                    the previews on this page
```

## Keep company data out of this repository

Work on private jobs outside the repository, or in its ignored `work/` and `local/`
folders. Only the examples and the skill itself belong here.

## License

MIT — see [LICENSE](LICENSE). The license covers the skill (code, template, documentation
and examples), not the instructions you produce with it or the source material you feed it.
