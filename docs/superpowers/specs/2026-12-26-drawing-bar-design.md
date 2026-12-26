# Drawing bar: short design

**Status:** the user approved the mockup in chat on 2026-12-26 and asked for symbols on the text strip. Items marked *(my call)* were added while building.

## Why

Let people draw arrows and notes on the character sheet itself, with the tools always at hand, and make boards work the same way. The model is the small floating markup bar in the Claude app.

## The bar

One dark bar floats at the bottom of both the sheet and boards: Select (V), Draw (P), Arrow (A), Text (T), Erase (E), color, thickness, Undo, Redo, Delete. Boards also get Add picture and Background. The last button shrinks the bar to one circle, and the sheet remembers that choice.

## On the character sheet

- With Select on, dots, boxes and text lines work as before and win over a drawing on top of them.
- Arrows are dragged from tail to tip. A selected arrow has a handle at each end; a selected pencil line has corner handles.
- Drawings are stored with the text labels, so they save, print and shift with the rows when lines are added.
- The Text tool replaces the Add text button. Old labels stay.
- Undo and Redo cover drawings and labels, not dots.
- New marks start red. Black follows the theme, so it is white in dark mode and black in print. *(my call)*

## On boards

- The old toolbar rows are gone; board names stay on top.
- Size, bold, front, back and duplicate appear above the bar when something is selected.

## The text strip

Move is a four-way arrow, A− and A+ become − and +, Bold stays B, Cover is a half-filled square and Delete is a trash can. *(Cover and Delete: my call)*

## Not included

Shape tools, rotating drawings on the sheet, and moving a drawing from one page to another.

## Approaches

1. **Store drawings with the sheet's text labels (chosen):** saving, printing and shifting already work for those.
2. **Run the whole board engine on the sheet:** more features, but it assumes one fixed-size page, and the sheet has three that grow.
