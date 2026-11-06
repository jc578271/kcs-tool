# Cống tròn — catalog, confirmed quantities, and other components

Keep three different things separate: a drawing/PDF catalog, a confirmed quantity for the pipe barrel, and quantities for headwalls, wings, aprons, bedding, or other components. A catalog is not a concrete-volume calculation, and a pipe-wall formula does not cover those other components.

## Source and confirmation rules

Read dimensions from traceable workspace sources: identify the file and sheet/cell, drawing/page, or other exact locator. Confirm the route/type, number of barrels, inner diameter `D`, wall thickness `t`, and barrel length `L`, with consistent units. Missing values stay missing. Do not infer zero, select a nearby size, or derive a detail that is not supported by the source.

A catalog may report only fields it actually extracts, such as diameter, station, and opening count. It must not be presented as a concrete quantity. Review and approve proposed geometry or extracted fields before using them in a quantity calculation.

## Pipe-barrel annulus

For a confirmed circular pipe whose inner diameter is `D` and wall thickness is `t`, the outer diameter is `D + 2t`. The barrel-wall volume is:

```text
V = (π / 4) × ((D + 2t)² − D²) × L × n
```

where `n` is the confirmed number of barrels. Convert units before calculation, keep the calculation in the shared `kcs_core` quantity path, and apply its documented `Decimal` rounding rule. Record the inputs, unit conversions, formula, source locators, rounding, and approval in the audit result.

This result covers only the pipe-wall annulus. Headwalls, wing walls, aprons, bedding, foundations, joints, coatings, and other materials require separately sourced dimensions and a separately documented method. Never add an unsupported allowance or reuse a rate, coefficient, or material assumption from another job.

## Review and output

Keep proposed and approved quantities distinguishable. A person must resolve ambiguous dimensions, multiple candidate sources, and component scope before totals are accepted. Preserve the source workbook/drawing read-only; write any catalog or quantity workbook to a new, workspace-contained output path. Keep component quantities and units separate, and link totals to their source rows or calculations.
