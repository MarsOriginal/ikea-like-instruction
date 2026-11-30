# Visual grammar

Build each illustration around the decision a reader must make with the object in hand.

## 1. One sheet, one idea

- A4 portrait. One step per sheet when the figure needs detail; two steps per sheet
  (`size: "half"`) when both are simple. Never three.
- The step number is the biggest thing on the sheet (top-left). The title sits next to it.
- Use the picture for position, movement and visible results. Put quantities, time, temperature,
  tool settings and other values beside the action where readers use them.
- Max 2 short lines of body text per step. More text means another step or a note.

## 2. The parts list is a counting tool

- In a controlled WI, each listed item appears once, with its source item number in a circled
  balloon, quantity (`6×`, `as req.`), part number, and torque if it applies.
- Show each part as a picture: a crop of the real part (`photo`) or an accurate drawing
  (`illustration`). Small hardware is shown at 1:1 scale when the scale is known, so it can be
  laid on the page and compared.
- Group hardware the way it arrives (bag, box, kit) when the source says so, and show the
  group's mark at the step where it is opened.
- For a short guide, list the materials and equipment on the cover if they fit in one line.
  Write quantities with their units (`3 g`, `200 mL`); reserve `×` for counts.

## 3. Each step lists what it consumes

- Under the figure: the items used in this step with quantity, and the tools with their
  setting (bit size, torque, nozzle). Quantities across steps must add up to the parts list
  (the build script checks this).
- Next to the location on the figure: the same quantity as `N×`, so the operator does not
  need to look away.

## 4. Draw the assembly action

Use the following conventions when the reader must align parts or understand a mechanism.
The cited drawings show how the conventions work on paper.

- **Make the moving piece legible at a glance.** Keep stationary faces white, use a light grey fill on the incoming piece if it would merge with its support, and give the motion arrow a heavier stroke than the edges. Aim it along the travel path. ALEX shows the drawer bottom sliding into the grooves with both side rails visible. [ALEX, p. 15, step 12](https://www.ikea.com/us/en/assembly_instructions/alex-drawer-unit-white__AA-2242840-5-100.pdf#page=15)
- **Explode the connection along its actual axis.** Leave a visible gap between the mating faces. A fine dashed centreline through the gap connects the part to its hole. In the UTESPELARE through-fastening detail, the screw, bracket hole and mating fastener line up. Curved arrows around the tool axes show the turning action. [UTESPELARE, p. 5, step 4](https://www.ikea.com/us/en/assembly_instructions/utespelare-gaming-desk-black__AA-2262321-2-2.pdf#page=5)
- **Show all locations and enlarge one operation.** Draw the repeated fixing points on the main view. Connect one point to a detail in clear space at the edge, crop tightly enough to see the contact, and put the count beside it. ALEX shows both panels and uses a single enlarged fitting marked `12×`. [ALEX, p. 7, step 5](https://www.ikea.com/us/en/assembly_instructions/alex-drawer-unit-white__AA-2242840-5-100.pdf#page=7)
- **Distinguish an action from its result.** When the two directions differ, show each where it occurs. UTESPELARE draws a curved arrow under the adjustable foot for turning and vertical arrows alongside it for the resulting change in height. For a guide, the same principle can show a brewer lowering onto a cup and liquid flowing from the outlet once seated. [UTESPELARE, p. 9, step 11](https://www.ikea.com/us/en/assembly_instructions/utespelare-gaming-desk-black__AA-2262321-2-2.pdf#page=9)

For a part identifier, connect a circled item number to the visible feature with a thin
leader. For a group of fixing points, a dashed box can enclose the whole region.

## 5. Show the wrong way next to the right way

- **Look-alike check**: when two parts look similar (screw lengths, dowel sizes, two
  sealants), show both side by side; cross out the wrong one. Put it on the step where the
  confusion happens, not in a general page.
- **✓ / ✕ pairs**: the correct result next to the most likely wrong result, same viewpoint.
  The ✕ caption names the consequence ("water gets under the base").
- Use these only for real failure modes from the source, QA history or the user.

## 6. Keep the viewpoint still

- Keep the same viewpoint across consecutive steps on the same assembly; when it must change,
  change it at a sub-assembly boundary or show a small orientation figure.
- Highlight what is new in this step (light grey fill in illustrations, a dashed outline or
  a balloon in photos). What was already done stays plain.
- Build sub-assemblies in their own section, then show them arriving at the main assembly.

### A change of state in a guide

Keep the reference surface in frame. For a steep-and-release brewer, the drawing needs to
show the brewer standing on the worktop while it steeps and resting on the rim of a cup
while it drains. Keep the handle facing the same direction so the changed support is
easy to spot. A liquid stream marks the open outlet. Use a close-up only if the normal
view hides the point of contact. Check the mechanism against its operating instructions.

## 7. People and handling

- Show a person only when handling matters: two people for heavy or long parts, a hand
  holding something in place, a protective surface under the work.
- A hand icon means "hold / press here". A finger-press icon with a click means "until it
  clicks".

## 8. Symbols with fixed meaning

| Symbol | Meaning |
|---|---|
| ⓘ | Information: correct orientation, what it should look like |
| ⚠ | Safety or damage risk — from the source only |
| ✓ / ✕ | Correct / wrong |
| ① ② … | Source item numbers |
| `N×` | Quantity at this location |
| ✓ in a box | Visible result to check |

## 9. Line, type and colour

- Use dark outlines on a light ground. Follow the user's established marking conventions
  for a controlled WI. In a schematic, one restrained accent can identify an ingredient,
  liquid or moving element. Shape, position or hatching must also identify it in greyscale.
- Overlay line weight is constant relative to the figure (the build script scales it).
- Overlay text always sits on a white backing so it stays legible on photos.
- Fonts: a plain sans-serif. Numbers tabular. Units always with a space: `10 mm`, `2.5 N·m`.

## 10. The last page finishes the task

End both editions on the last action and show the finished state. Controlled sheets carry
document number, title, revision and page count. Check the release status on the cover.
Keep source gaps, approvals and revision history in the job records. Everyday covers carry
only the facts the reader needs to start.
