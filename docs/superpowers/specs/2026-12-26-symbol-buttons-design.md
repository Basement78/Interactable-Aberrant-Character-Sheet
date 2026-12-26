# Symbol buttons: short design

**Status:** the approach and the button list were approved in chat on 2026-12-26. Items marked *(my call)* were added while writing this up.

## Why

Make the toolbars less wordy without making any button harder to understand. (The "why" is an assumption stated in chat and not corrected.)

## What changes

| Where | Symbol only | Keeps its words |
|---|---|---|
| Top bar | Save file (floppy disk), Open file (folder), New character (two people), More (...), Print / PDF (printer), Dark mode (moon in light mode, sun in dark mode) | Sheet / Boards, Add text, Points |
| Board tools | Select (arrow), Draw (pencil), Erase (eraser), Text (T), Add picture (image), Undo and Redo (curved arrows) | Background, board names, + New board |
| Sheet and Points panel | Nothing new: ×, −, + and (i) stay | + Specialty, + Ability, Buy, Finalize character |

- Hovering over a symbol, or reaching it with Tab, shows its name and any shortcut, such as "Draw (P)". Screen readers get the name.
- The symbols are one matching set of line drawings inside the HTML file. No emoji, icon font or download.
- The README's button instructions and screenshots are updated to match.

## Details

- Names use the sheet's existing dark hint bubble, replacing the browser's plain tooltips on these buttons. *(my call)*
- Undo and Redo still look faded when there is nothing to undo, but can be hovered and tabbed to so their names appear. *(my call)*
- This ships as V2.4, replacing the V2.3 file, as V2.3 replaced V2.1. The update check only notices a higher number. *(my call)*

## Not included

- No other layout, color or behavior changes.
- No hint bubbles on touchscreens. The chosen symbols are the familiar ones for that reason.

## Approaches

Save file, New character and More first kept their words. The user later asked for symbols on those too.

1. **Mix (chosen):** symbols for familiar tools, words for the rest. Less wordy, nothing to decode.
2. **Board tools only:** the safest option, but leaves the top bar as it is.
3. **Symbols everywhere:** the cleanest look, but Points and Save become guesswork, especially on touchscreens.

## Left to the builder

Exact spacing and small adjustments to the drawings, as long as they stay one matching set.
