# Aberrant Character Sheet

A character sheet for the first edition of **Aberrant** that does the math for you. It is one HTML file: download it, double-click it, and start clicking dots. There is nothing to install and no account to make.

![The character sheet with the Points panel open](docs/sheet.png)

**What it does**

- Works out dice pools, Initiative, movement, soak and Quantum Pool as you fill in the sheet
- Tracks every point during character creation, then prices upgrades in XP once you're playing
- Has a shop for weapons, armor and vehicles that you can equip straight onto the combat page
- Explains almost everything on the sheet when you hover over it, with rulebook page numbers
- Lets you write formulas like `=Intelligence+Mental Blast` in any number box
- Gives you boards for pictures, drawings and notes
- Prints cleanly, has a dark mode, and saves your whole character in one file

## Contents

- [Get started](#get-started)
- [Saving your character](#saving-your-character)
- [Filling in the sheet](#filling-in-the-sheet)
- [Hover for help](#hover-for-help)
- [Creating a character](#creating-a-character)
- [Playing and spending XP](#playing-and-spending-xp)
- [Combat](#combat)
- [Formulas](#formulas)
- [Inventory and the shop](#inventory-and-the-shop)
- [Boards](#boards)
- [Printing](#printing)
- [Updating to a new version](#updating-to-a-new-version)
- [Questions](#questions)

## Get started

1. In the file list above, click the **Aberrant Character Sheet** file with the highest version number.
2. Click the **Download raw file** button (the arrow pointing down).
3. Double-click the file you downloaded. It opens in your web browser.

It works offline. Chrome and Edge give the smoothest saving, because they can update the same file each time.

## Saving your character

There are two kinds of saving, and it's worth using both.

| | What it does | Good for |
|---|---|---|
| **Autosave** | Every change is kept in your browser. Reopen the sheet in the same browser and it's all there. | Everyday use |
| **Save file** (or `Ctrl+S`) | Makes a file named after your character, like `Mara Quill - Vega.html`, with everything inside it, boards included. | Backups, sharing, moving to another computer, keeping several characters |

> [!IMPORTANT]
> Clearing your browser data erases the autosave. Use **Save file** for any character you want to keep.

To load a character, click **Open file** and choose its save file. You can also double-click a save file to open it directly.

## Filling in the sheet

- **Dots and squares:** click one to set that rating. Click the highest filled one again to go down by one.
- **Text:** click any line or box and type. You can reword the printed ability names too.
- **More lines:** the **+** bubbles add backgrounds, powers, attacks, health levels and more. A small **×** removes a line you added.
- **Specialties:** click **+ Specialty** and pick the ability it belongs to. Each ability can have up to three.
- **Enhancements:** name a Mega-Attribute and **+ Enhancement** appears beside it, with a list to choose from.
- **Quantum Pool:** the maximum fills in by itself. Click the squares below the circles to mark points you've spent.
- **Free text:** **Add text** puts a movable label anywhere on the page. The number between **A−** and **A+** is its font size, and you can type a new one.

Grey numbers are worked out for you. To use your own, type over one. To go back to automatic, clear the box.

## Hover for help

![A hint explaining Mega-Intelligence](docs/hover-help.png)

Rest your mouse on almost anything for a moment and a short explanation appears. It works on headings, attributes, abilities, backgrounds, Mega-Attributes, enhancements, quantum powers, combat boxes and the Points panel.

- **Page numbers** are the ones printed in the first edition core rulebook. In a PDF, the page may be one higher.
- **Powers** also show their level and the lowest Quantum rating you need.
- **Totals** such as dice pools, soak and Initiative show how the number was worked out.

The explanations are short summaries, so check the book for the full rules. Hints need a mouse or trackpad, so they don't appear on touchscreens.

## Creating a character

Click **Points** at the top right, then stay on the **Creating** tab.

1. Choose which of Physical, Mental and Social gets **7**, **5** and **3** dots.
2. Fill in dots on the sheet. The panel counts what you've used from each pool.
3. Extra dots are paid for automatically, with bonus points first and nova points after that. The **(i)** buttons list what everything costs.
4. Under **Power levels**, set the level of each quantum power so its cost is right.
5. If you want tainted traits, set them under **Tainted dots**. Your Taint goes up to match.
6. Click **Finalize character** when you're done.

The panel warns you if you overspend or break a limit. Finalizing is not permanent: **Edit creation** brings everything back.

## Playing and spending XP

After you finalize, the **Points** button shows your unspent XP.

1. Type the XP you earned and click **Add XP**.
2. Click any dot on the sheet that you want to buy. A window shows the price.
3. Choose to buy it, buy it tainted for half price if that's allowed, or set it without spending XP.

The panel keeps a history, and **Undo** takes back the latest entry. Lowering a dot you bought offers a refund. If your Taint reaches 4, the sheet reminds you to add aberrations.

## Combat

![The combat page with a formula being typed](docs/combat.png)

- **Attacks and armor:** type them in, or equip them from your inventory.
- **Soak:** includes Stamina, Mega-Stamina and every piece of armor you're wearing.
- **Initiative:** adds Dexterity, Wits, Mega-Dexterity and Mega-Wits. Mega-Dexterity also adds to Run and Sprint.
- **BULK:** holds the armor penalty, which comes off your Dexterity dice pools.
- **Health:** click a box once for `/` (bashing), again for `X` (lethal), and again to empty it. **Clear** wipes all the marks.

## Formulas

Start any number box with `=` and use names from your sheet. The result updates whenever a score changes. Suggestions appear as you type, and Enter picks one.

| You want | Type |
|---|---|
| An attack pool | `=Intelligence+Mental Blast` |
| A pool with a weapon bonus | `=Dexterity+Firearms+2-Armor penalty` |
| Range in meters | `=(Quantum+Mental Blast) x 10 "m"` |
| Damage dice | `=Strength+5 "d10 L"` |
| Half a score, rounded down | `=Stamina/2` |

You can use attributes, abilities, quantum powers, Mega-Attributes, backgrounds, Quantum, Willpower, Taint, Quantum Pool, Initiative, Bashing soak, Lethal soak and Armor penalty. Capital letters don't matter. Text in quotes is added to the end of the result.

A red **?** means a name wasn't found. Click the box to see the formula and fix it.

## Inventory and the shop

![The shop open over the inventory page](docs/shop.png)

- **Buy:** click **+ Buy items** and choose a tab. Prices are compared with your **Resources** background, so add one to see what you can afford.
- **Something else:** use the box at the bottom of the shop, or type on an empty line. More lines appear as you fill them.
- **Equip:** moves an item to your attack or armor table with its numbers filled in.
- **Unequip:** a link above the item's name on the combat page puts it back in your inventory.

## Boards

![A board with pictures, notes and an arrow](docs/vision-board.png)

Click **Boards** at the top. Make as many as you like with **+ New board**. Click the open board's name to rename, duplicate or delete it.

- **Pictures:** paste them, drag in files from your computer, or click **Add picture**. For a picture on a website, right-click it, choose Copy image, then paste.
- **Moving:** drag to move, use the corner dots to resize, and the dot on top to rotate.
- **Text:** click **Text**, then click the board. Double-click text to edit it again. The number between **A−** and **A+** is the font size, and you can type a new one.

| Key | Does |
|---|---|
| `V` `P` `E` `T` | Select, draw, erase, text |
| `Ctrl+Z` / `Ctrl+Y` | Undo / redo |
| `Ctrl+C` / `Ctrl+V` | Copy / paste |
| `Ctrl+D` | Duplicate |
| `Ctrl+A` | Select everything |
| `Shift`+click | Select several things |
| Arrow keys | Nudge (hold `Shift` for bigger steps) |
| `Delete` | Delete |

On a Mac, use `Cmd` instead of `Ctrl`.

## Printing

Click **Print / PDF**. The sheet prints black on white even in dark mode, and buttons are left out. The inventory page only prints if there's something on it. To print a board, open it first.

To make a PDF, choose **Save as PDF** as the printer.

## Updating to a new version

From V2.2 on, the sheet checks this page when you open it. If there's a newer version, a green button such as **Get V2.4** appears at the top.

1. Click **Save file** in your current sheet.
2. Download the new version from this page and open it.
3. Click **Open file** and choose your character.

New versions open save files from every earlier version. Going the other way isn't guaranteed, so don't open a newer save in an older sheet.

## Questions

**Is my character sent anywhere?**
No. Everything stays on your computer. The only thing the sheet contacts is GitHub, to read the list of files on this page when it checks for a new version. If you're offline, it skips the check.

**My character is gone.**
Autosave belongs to one browser on one computer. Open the sheet in the browser you used before, or use **Open file** with your save file.

**A number doesn't match my book.**
Type over it. Some rules came from charts and fan references, so your book and your Storyteller have the final say.

**Can I keep more than one character?**
Yes. Use **Save file** for each one, then **Open file** to switch.

## Releasing a new version

Add the new file to the top level of this repository, named like this:

```
Aberrant Character Sheet V2.4.html
```

The update check looks for the highest number in these file names, so `V2.10` counts as newer than `V2.9`. Older versions can stay or go.

---

This is an unofficial fan project. Aberrant was created by White Wolf, and this project isn't affiliated with or endorsed by its publishers. You'll need the rulebook to play.
