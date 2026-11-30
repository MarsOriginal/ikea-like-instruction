# QA checklist

Review the applicable source checklist before drafting. Inspect the rendered pages at their
printed size before delivering.

## Controlled work sources

- [ ] Every part has an item number, name, quantity.
- [ ] Every part has a part / drawing number.
- [ ] Every threaded fastener has a torque, or the source says why not.
- [ ] Every consumable (sealant, adhesive, tape) has a product/spec and an amount or bead size
      whose meaning is clear (width × height? diameter?).
- [ ] Every position ("drill here", "fix here") has a dimension or a reference feature.
- [ ] Cure / wait times are stated where a later step loads the joint.
- [ ] The model / variant list has no duplicates or typos.
- [ ] Record unresolved decisions in `open_items` with their source. Preserve a specified operator inspection as a step check. Put a source hold that affects the next action on the step itself.
- [ ] Title block: document number, revision, date, prepared / checked / approved.
- [ ] Photos show the variant this document covers.
- [ ] Reconcile populated source requirements, values, callouts and exceptions with the
      steps that implement them. Record those mappings in the job folder.

## Everyday guide sources

- [ ] The preparation list matches what the steps use. Amounts and settings have units and
      timing starts at a named action where that matters.
- [ ] Model-specific actions match the equipment reference. Distinguish the recipe author's
      chosen settings from a manufacturer's operating directions.
- [ ] The figure shows the before and after states needed to follow each action.

## Built document

- [ ] One PDF page per sheet; nothing clipped (`export_pdf.py` checks overflow).
- [ ] Page numbers match the reading order. In a controlled WI, each sheet also has a
      document number, title and revision, and every step has its source reference.
- [ ] Balloon numbers exist in the parts list; quantities on figures match the step's `uses`.
- [ ] Quantities add up across steps (`build.py` cross-check has no errors).
- [ ] Every photo figure has an edit log or is marked unedited.
- [ ] Each technical illustration has a geometry source. Estimated geometry is an open
      item. In a guide schematic, check recognising features, orientation, movement and
      contact points against the source object or operating directions.
- [ ] Arrows point to the right feature; zoom circles show the right detail.
- [ ] No overlay hides the thing the operator needs to see.
- [ ] Warnings come from the source, word for word in meaning.
- [ ] Check each inset at actual print size for a legible action and an unobscured main figure.
- [ ] All reader-facing labels use the selected language. Inspect the actual PDF for missing
      glyphs and confirm the illustrated action still reads in greyscale.
- [ ] Both HTML and PDF end at the final operation. Open-item details and sources are in
      the build report. For a controlled WI, verify the cover status against unresolved
      items and recorded approval.
