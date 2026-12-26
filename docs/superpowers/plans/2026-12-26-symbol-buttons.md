# Symbol Buttons Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the words on ten familiar toolbar buttons with symbols that show their names on hover and keyboard focus.

**Architecture:** Inline SVGs go straight into the existing static buttons, so saved character files (which copy the page source) include them. Names live in `aria-label`, and the existing `#tip` hint bubble reads them.

**Tech Stack:** One HTML file with plain CSS and JavaScript. Tests use the Python 3 standard library and installed Chrome in headless mode.

**Spec:** `docs/superpowers/specs/2026-12-26-symbol-buttons-design.md`

## Global Constraints

- One HTML file that works offline: no emoji, icon font, library or download.
- Button ids, `data-t` values and keyboard shortcuts do not change.
- Words stay on Save file, New character, More, Sheet, Boards, Add text, Points, Background, board names and + New board.
- Work on a branch, not `main`. Commit only if the user has agreed to commits, and never push without being asked.

## Review Focus

1. Undo/Redo with nothing to undo: name still appears, clicking does nothing.
2. Keyboard-only use: Tab shows the name; moving on hides it.
3. Dark mode restored on load: the sun shows immediately, without a click.
4. A saved character file: symbols are present when it is reopened.
5. A narrow window (400px): buttons wrap, with nothing cut off.

---

### Task 1: Symbols and their names

**Files:**
- Rename: `Aberrant Character Sheet V2.3.html` to `Aberrant Character Sheet V2.4.html` (`git mv`), and set `APP='2.4'`
- Modify: the toolbar CSS, `#bar` and `#btools` markup, `UI`, `hintFor`, the hint listeners, and the `#undo`/`#redo` state line
- Test: `tests/test_symbols.py`

**Interfaces:**
- Produces: class `icon` on each symbol button; `aria-label` holds the name; optional `data-key` holds the shortcut shown in brackets.

| Button | `aria-label` | `data-key` | SVG contents |
|---|---|---|---|
| `#open` | Open file | | `<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>` |
| `#print` | Print / PDF | | `<path d="M7 9V3h10v6M7 17H5a2 2 0 0 1-2-2v-4a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v4a2 2 0 0 1-2 2h-2M7 14h10v7H7z"/>` |
| `#dark`, `.moon` | Dark mode | | `<path d="M20 14.5A8.5 8.5 0 1 1 9.5 4a7 7 0 0 0 10.5 10.5z"/>` |
| `#dark`, `.sun` | | | `<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>` |
| `[data-t=select]` | Select | V | `<path d="M5 3l14 8-6 2-3 6z"/>` |
| `[data-t=draw]` | Draw | P | `<path d="M4 20l1-5L16 4l4 4L9 19zM13.5 6.5l4 4"/>` |
| `[data-t=erase]` | Erase | E | `<path d="M9 20l-5-5a2 2 0 0 1 0-2.8L12.2 4a2 2 0 0 1 2.8 0l5 5a2 2 0 0 1 0 2.8L11.8 20zM8 8.2l7.8 7.8M9 20h11"/>` |
| `[data-t=text]` | Text | T | `<path d="M5 7V4h14v3M12 4v16M9 20h6"/>` |
| `#bpic` | Add picture | | `<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="8.5" cy="9.5" r="1.5"/><path d="M21 16l-5-5L6 20"/>` |
| `#undo` | Undo | Ctrl+Z | `<path d="M8 4L3 9l5 5M3 9h11a6 6 0 0 1 0 12h-3"/>` |
| `#redo` | Redo | Ctrl+Y | `<path d="M16 4l5 5-5 5M21 9H10a6 6 0 0 0 0 12h3"/>` |

Each SVG has `viewBox="0 0 24 24"` and `aria-hidden="true"`: 20px square, no fill, `currentColor` stroke 2px wide, round caps and joins.

- [ ] **Step 1: Write the failing test.** `tests/test_symbols.py` finds the highest-numbered sheet, injects a check script before the final `</body>` of a temporary copy, and opens it with Chrome using `--headless=new --dump-dom --virtual-time-budget=10000`, a temporary profile, and `--host-resolver-rules="MAP * ~NOTFOUND"`. The script writes failures to `<pre id="result">`; Python exits 1 unless it reads `PASS`. Checks:

```js
const names={'#open':'Open file','#print':'Print / PDF','#dark':'Dark mode','[data-t=select]':'Select','[data-t=draw]':'Draw','[data-t=erase]':'Erase','[data-t=text]':'Text','#bpic':'Add picture','#undo':'Undo','#redo':'Redo'};
// for each, scoped to #bar or #btools:
ok(b.matches('.icon') && b.querySelector('svg') && b.textContent.trim()==='' && b.getAttribute('aria-label')===name && !b.title);
// words kept
for (const [s,t] of [['#save','Save file'],['#new','New character'],['#add','Add text'],['#bback','Background']]) ok(q(s).textContent===t);
ok(q('#pts').textContent.startsWith('Points'));
// after q('#vboard').click(): dispatch a mouse pointerover, wait 600ms, read '#tip b'
ok(tipAfterHover('#btools [data-t=draw]')==='Draw (P)');
ok(tipAfterHover('#undo')==='Undo (Ctrl+Z)' && q('#undo').getAttribute('aria-disabled')==='true');
ok(tipAfterFocus('#btools [data-t=erase]')==='Erase (E)');  // and #tip is hidden after blur()
q('#undo').click();                                          // no error, board unchanged
// theme symbols, using getComputedStyle(...).display
ok(shown('.moon') && !shown('.sun')); q('#dark').click(); ok(shown('.sun') && !shown('.moon'));
// narrow: with document.body.style.width='400px', no .icon in the bar or board tools is under 34px wide or outside its toolbar
```

- [ ] **Step 2: Run it.** `python tests/test_symbols.py`. Expected: FAIL, naming `#open` first.
- [ ] **Step 3: Rename the file, set `APP`, and add the markup and CSS.** Remove the old `title` attributes from these buttons. `.icon` buttons are inline-flex, centered, and at least 36px wide and 34px high. Choose moon or sun with `:root.dark`, not JavaScript.
- [ ] **Step 4: Show the names.**
  - Put `.icon` first in `HOVER`, and handle `.icon` first in `hintFor(e)`. Otherwise the board tools fall into its `data-t` branch, which is for attribute headings.
  - Return `{...uiHint(label), n: key ? `${label} (${key})` : label}`, which keeps the existing Open and Print explanations.
  - On `focusin`, call `showTip` at once if the target matches `.icon:focus-visible`. On `focusout`, call `noTip`.
- [ ] **Step 5: Keep Undo and Redo reachable.** Set `aria-disabled` to `'true'` or `'false'` instead of `disabled`. Give `[aria-disabled=true]` the current faded, no-hover style. `restore()` already ignores an empty history.
- [ ] **Step 6: Run the test.** Expected: `PASS`.
- [ ] **Step 7: Look at it in a browser.** Check both views in light and dark, at 1500px and 400px wide. Reload in dark mode and confirm the sun shows. Use Save file, open the saved file, and confirm the symbols and character are there. Confirm V, P, E, T, Ctrl+Z and Ctrl+Y still work.
- [ ] **Step 8: Commit if agreed.** `git add -- "Aberrant Character Sheet V2.4.html" tests/test_symbols.py`, then `git commit -m "Use symbols for familiar toolbar buttons"`.

### Task 2: README

**Files:**
- Modify: `README.md`, `docs/sheet.png`, `docs/combat.png`, `docs/shop.png`, `docs/vision-board.png`

**Interfaces:**
- Consumes: the names and symbols from Task 1.

- [ ] **Step 1: Update the instructions.** Describe the symbol the first time each section tells the reader to click one:
  - Saving: "click **Open file** (the folder)"
  - Printing: "Click **Print / PDF** (the printer)"
  - Boards: "**Add picture** (the picture frame)" and "**Text** (the T)"
  - Hover for help: add "Buttons that are only a symbol show their name when you hover over them or reach them with Tab."
  - Change the example version in "Updating" and "Releasing" from V2.4 to V2.5.
- [ ] **Step 2: Retake the four screenshots** at their current sizes, with the same character and views. This needs the original Mara Quill save file from the user. Without it, leave the images alone and tell the user they still show the old buttons. `hover-help.png` shows no toolbar and stays.
- [ ] **Step 3: Check.** Run `git diff --check`, and confirm every image linked from the README exists.
- [ ] **Step 4: Commit if agreed.** `git add -- README.md docs/*.png`, then `git commit -m "Update README for symbol buttons"`.
