"""Checks the toolbars and drawing tools in the newest sheet, using headless Chrome.

Run: python tests/test_sheet.py
Set CHROME to the browser's path if it isn't found.
"""
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CHECKS = r"""
<script>
addEventListener('load', async () => {
  const fails = [], q = s => document.querySelector(s), wait = ms => new Promise(r => setTimeout(r, ms));
  const ok = (pass, what) => { if (!pass) fails.push(what) };
  const T = t => `#dock [data-t=${t}]`;
  const names = {'#save': 'Save file', '#new': 'New character', '#redit': 'Edit', '#more': 'More', '#open': 'Open file', '#print': 'Print / PDF', '#dark': 'Dark mode', [T('select')]: 'Select', [T('draw')]: 'Draw', [T('arrow')]: 'Arrow', '#color': 'Color', '#thick': 'Thickness', '#trash': 'Delete', '#shrink': 'Hide the drawing bar', '#bback': 'Background',
    [T('erase')]: 'Erase', [T('text')]: 'Text', '#bpic': 'Add picture', '#undo': 'Undo', '#redo': 'Redo'};
  const tipText = () => q('#tip').hidden ? '' : q('#tip b').textContent;
  const hover = async s => { q(s).dispatchEvent(new PointerEvent('pointerover', {bubbles: true, pointerType: 'mouse', buttons: 0})); await wait(600); return tipText() };
  const shown = s => !!q(s) && getComputedStyle(q(s)).display !== 'none';
  addEventListener('error', e => fails.push('page error: ' + e.message));
  if (location.search === '?narrow') {
    await wait(300);
    ok(document.querySelectorAll('.mark').length === +localStorage.getItem('test-drawn'), 'drawings survive a reload');
    ok(innerWidth === 400, 'narrow window is 400px wide');
    ok(shown('#dark .sun') && !shown('#dark .moon'), 'dark mode comes back with the sun showing');
    q('#more').click(); q('#extra').getAnimations().forEach(a => a.finish()); q('#vboard').click(); await wait(100);
    for (const s of Object.keys(names)) {
      if (q(s).hidden) continue;   // Edit is only for finalized characters
      const r = q(s).getBoundingClientRect(), box = q(s).closest('#bar,#dbar').getBoundingClientRect();
      ok(r.width >= 34 && r.height >= 34, `${s} is big enough to click`);
      ok(r.left >= 0 && r.right <= innerWidth && r.bottom <= box.bottom + 1, `${s} fits a narrow window`);
    }
    return parent.postMessage(fails, '*');
  }
  try {
    ok(q('body').matches('.pts') && q('#points').childElementCount, 'a fresh sheet opens with the Points panel'); q('#pts').click();
    for (const [s, name] of Object.entries(names)) {
      const b = q(s);
      ok(b.matches('.icon') && b.querySelector('svg,.dot,.ln') && b.textContent.trim() === '' && b.getAttribute('aria-label') === name && !b.title, `${s} is a symbol named ${name}`);
    }
    for (const [s, t] of [['#vsheet', 'Sheet'], ['#vboard', 'Boards'], ['#vbook', 'Notebook']])
      ok(q(s).textContent === t, `${s} keeps its words`);
    ok(q('#pts').textContent.startsWith('Points'), '#pts keeps its words');

    const usable = s => shown(s) && getComputedStyle(q(s)).visibility === 'visible' && q(s).getBoundingClientRect().right <= q('#extra').getBoundingClientRect().right + 1, still = async () => { (q('#fold') || q('#extra')).getAnimations({subtree: true}).forEach(a => a.finish()); await wait(20) }, slide = async () => { q('#more').click(); await still() };
    ok(shown('#more') && !usable('#new') && q('#extra').getBoundingClientRect().width < 1, 'New character is tucked away');
    await slide(); ok(usable('#new') && !shown('#redit') && q('#more').getAttribute('aria-expanded') === 'true', '... slides it open');
    ok(q('#new').getBoundingClientRect().left >= q('#more').getBoundingClientRect().right, 'beside the ... button');
    const shade = () => q('#fold') && getComputedStyle(q('#fold')).backgroundColor, inside = x => { const f = q('#fold').getBoundingClientRect(), r = q(x).getBoundingClientRect(); return r.left >= f.left && r.right <= f.right };
    ok(shade() && shade() !== 'rgba(0, 0, 0, 0)' && shade() !== getComputedStyle(q('#new')).backgroundColor && inside('#more') && inside('#new'), 'one shaded region holds the ... and its options');
    await slide(); ok(!usable('#new') && q('#more').getAttribute('aria-expanded') === 'false', '... again closes it');
    ok(shade() === 'rgba(0, 0, 0, 0)', 'no shading while closed');
    await slide(); document.body.dispatchEvent(new PointerEvent('pointerdown', {bubbles: true})); await still(); ok(!usable('#new'), 'a click elsewhere closes it');
    await slide(); q('#more').dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true})); await still(); ok(!usable('#new'), 'Escape closes it');
    await slide();
    ok(await hover('#save') === 'Save file (Ctrl+S)', 'Save shows its shortcut');
    ok(await hover('#open') === 'Open file' && q('#tip p'), 'Open file shows its name and explanation');
    ok(shown('#dark .moon') && !shown('#dark .sun'), 'moon in light mode');
    document.documentElement.classList.add('dark');
    ok(shown('#dark .sun') && !shown('#dark .moon'), 'sun whenever the page is dark, without a click');
    document.documentElement.classList.remove('dark');
    q('#dark').click(); ok(shown('#dark .sun') && q('#dark').getAttribute('aria-pressed') === 'true', 'clicking turns dark mode on');
    q('#dark').click(); ok(shown('#dark .moon'), 'clicking again turns it off');

    // ---- New character warns about unsaved work ----
    const warned = () => { const w = q('#tip .lose'); return !q('#tip').hidden && !!w && /progress/.test(w.textContent) && /lost/.test(w.textContent) };
    ok(!q('#new').matches('.risk'), 'nothing to lose on a blank sheet'); await hover('#new'); ok(!warned(), 'so no warning');
    q('#p1 [data-k=birth]').value = 'Mara'; q('#p1 [data-k=birth]').dispatchEvent(new Event('input', {bubbles: true}));
    ok(q('#new').matches('.risk'), 'an unsaved character marks New character'); await hover('#save'); await hover('#new'); ok(warned(), 'hovering warns that progress will be lost');
    await hover('#save'); ok(!warned(), 'other buttons have no such warning');
    { const real = window.confirm; window.confirm = () => true; q('#new').click(); window.confirm = real } ok(!q('#new').matches('.risk'), 'starting over clears it'); ok(q('body').matches('.pts'), 'a new character opens the Points panel'); q('#pts').click(); await still(); ok(!usable('#new'), 'and closes the slide-out');

    // ---- drawing on the character sheet ----
    const pg = q('#p1'), sheet = () => JSON.parse(localStorage.getItem('aberrant-sheet:last')).notes;
    const fire = (type, x, y, on = pg) => { const r = pg.getBoundingClientRect(), u = r.width / 759;
      on.dispatchEvent(new PointerEvent(type, {bubbles: true, cancelable: true, isPrimary: true, pointerId: 7, pointerType: 'mouse', button: 0, buttons: type === 'pointerup' ? 0 : 1, clientX: r.left + x * u, clientY: r.top + y * u})) };
    const stroke = (...pts) => { fire('pointerdown', ...pts[0]); pts.slice(1).forEach(p => fire('pointermove', ...p)); fire('pointerup', ...pts[pts.length - 1]) };
    const dockOn = s => getComputedStyle(q(s)).display !== 'none' && q(s).getBoundingClientRect().width > 0;
    ok(!document.getAnimations().length, 'nothing moves when the computer asks for reduced motion');
    ok(!q('#add'), 'Add text has left the top bar');
    ok(dockOn('#dbar') && !dockOn('#bpic') && !dockOn('#bback'), 'the bar is on the sheet, without the board-only buttons');
    q(T('arrow')).click(); stroke([560, 520], [600, 480], [640, 460]);
    ok(document.querySelectorAll('#p1 .mark').length === 1 && sheet().length === 1, 'dragging draws one arrow and saves it');
    ok(q(T('arrow')).getAttribute('aria-pressed') === 'true', 'the arrow tool stays on');
    q('#undo').click(); ok(!q('#p1 .mark') && sheet().length === 0, 'Undo removes the arrow');
    q('#redo').click(); ok(document.querySelectorAll('#p1 .mark').length === 1, 'Redo brings it back');
    q(T('select')).click(); stroke([600, 490], [620, 490]);
    ok(Math.abs(sheet()[0].x - 580) < 2, `Select moves the arrow (x is ${sheet()[0].x})`);
    ok(document.querySelectorAll('#p1 .mh').length === 2, 'a selected arrow has a handle at each end');
    q('#color').click(); q('#dpop .sw').click(); ok(sheet()[0].c === '#111111', 'Color changes the selected arrow');
    const y0 = sheet()[0].y; [...document.querySelectorAll('.sm.plus')].find(b => b.getAttribute('aria-label') === 'Add an ability under Appearance').click(); await wait(50);
    ok(sheet()[0].y > y0 + 5, 'the arrow moves down with the rows when a line is added');
    ok(document.querySelectorAll('#p1 .mh').length === 2, 'the handles survive a redraw');
    const y1 = sheet()[0].y; q('#undo').click(); ok(sheet()[0].c !== '#111111' && Math.abs(sheet()[0].y - y1) < 1, 'Undo after adding a line keeps the arrow beside its row');
    const dot = q('#p1 .hit'), db = dot.getBoundingClientRect(), pr = pg.getBoundingClientRect(), k = 759 / pr.width;
    const dx = (db.left + db.width / 2 - pr.left) * k, dy = (db.top + db.height / 2 - pr.top) * k, n = sheet().length;
    q(T('draw')).click(); stroke([dx - 30, dy], [dx - 10, dy], [dx + 10, dy], [dx + 30, dy]); ok(sheet().length === n + 1, 'the pencil draws');
    q(T('select')).click(); fire('pointerdown', dx, dy, dot); fire('pointerup', dx, dy, dot); ok(!q('.mh'), 'a dot under a drawing gets the click');
    { const was = sheet().at(-1).x; fire('pointerdown', dx, dy, dot); fire('pointermove', dx + 10, dy, dot); fire('pointermove', dx + 30, dy); fire('pointerup', dx + 30, dy);
      ok(Math.abs(sheet().at(-1).x - was - 30) < 2, 'dragging from a dot picks up the drawing over it'); q('#undo').click(); }
    q(T('erase')).click(); stroke([dx - 20, dy - 20], [dx - 20, dy + 20]); ok(sheet().length === n, 'Erase removes the line it crosses');
    q(T('text')).click(); { const r = pg.getBoundingClientRect(); pg.dispatchEvent(new MouseEvent('click', {bubbles: true, clientX: r.left + 200, clientY: r.top + 300})) }
    const strip = [...document.querySelectorAll('.t .tb button')];
    ok(strip.length === 6 && strip.every(b => b.getAttribute('aria-label')), 'the text strip has six named buttons');
    ok(strip.map(b => b.textContent.trim()).join('|') === '|−|+|B||', `the text strip uses symbols (${strip.map(b => b.textContent.trim()).join('|')})`);
    ok(strip[0].querySelector('svg') && strip[4].querySelector('svg') && strip[5].querySelector('svg'), 'Move, Cover and Delete are drawings');
    for (const b of strip) { const i = b.querySelector('svg'), r = b.getBoundingClientRect(), g = i && i.getBoundingClientRect();
      ok(!i || g.left >= r.left && g.right <= r.right && g.top >= r.top && g.bottom <= r.bottom, `${b.getAttribute('aria-label')} is drawn inside its button`) }
    ok(q(T('select')).getAttribute('aria-pressed') === 'true', 'Text goes back to Select after placing a label');
    q('.t .tx').textContent = 'Hello'; q('.t .tx').dispatchEvent(new Event('input', {bubbles: true})); q('.t .tx').blur();
    ok(sheet().some(o => o.text === 'Hello'), 'a label is saved'); q('#undo').click(); ok(!sheet().some(o => o.text === 'Hello'), 'Undo removes the label');

    // ---- nova points buy some dots in packs ----
    q('#pts').click(); { const old = {}, five = k => { const g = q(`#p1 [data-k="${k}"]`), h = g.querySelectorAll('.hit')[4]; (h || g).dispatchEvent(new MouseEvent('click', {bubbles: true})) };
      const lines = () => [...document.querySelectorAll('#points li')].map(e => e.textContent), abil = ['Dexterity.0.d', 'Dexterity.1.d', 'Dexterity.2.d', 'Dexterity.3.d', 'Dexterity.4.d'];
      const has = t => lines().some(l => l.includes(t));
      abil.slice(0, 4).forEach(five); ok(has('1/6 ability dots'), `one dot of a pack of 6 (${lines().join(', ')})`);
      ok(has('7 ability dots') && !has('7/'), 'bonus points buy single dots, so they have no maximum');
      five(abil[4]); ok(has('3/6 ability dots'), 'three dots of the pack');
      ['Dexterity.5.d', 'Dexterity.6.d'].forEach(five); ok(has('7/12 ability dots'), `a second pack raises the maximum (${lines().join(', ')})`);
      [...abil, 'Dexterity.5.d', 'Dexterity.6.d'].forEach(k => { for (let i = 4; i >= 0; i--) q(`#p1 [data-k="${k}"]`).querySelectorAll('.hit')[i].dispatchEvent(new MouseEvent('click', {bubbles: true})) }) }
    q('#pts').click(); await wait(50);

    // ---- power levels and tainted dots look after themselves ----
    q('#pts').click(); {
      const V = () => JSON.parse(localStorage.getItem('aberrant-sheet:last')).v, panel = () => q('#points').textContent;
      const type = (k, t) => { const f = q(`#p1 [data-k="${k}"]`); f.value = t; f.dispatchEvent(new Event('input', {bubbles: true})) };
      const dots = (k, n) => { const h = q(`#p1 [data-k="${k}"]`).querySelectorAll('.hit'); if (n) h[n - 1].dispatchEvent(new MouseEvent('click', {bubbles: true})); else for (let i = (V()[k] || 0) - 1; i >= 0; i--) h[i].dispatchEvent(new MouseEvent('click', {bubbles: true})) };
      const nova = () => [...document.querySelectorAll('#points .meter')].find(m => m.textContent.startsWith('Nova')).querySelector('b').textContent;
      const adv = () => q('#points details'), inAdv = t => adv().textContent.includes(t), press = l => q(`#points [aria-label="${l}"]`).click();
      const picked = i => { const b = q(`#points [aria-label="Level of power ${i}"] [aria-pressed=true]`); return b && b.textContent };
      ok(adv() && !adv().open, 'Advanced starts closed');
      ok(inAdv('Extra Initiative') && inAdv('Extra Quantum Pool'), 'extras are in Advanced');
      type('pow.0', 'Flight'); dots('pow.d0', 1); ok(nova() === '3 of 30', `Flight is priced as level 2 from its name (${nova()})`);
      ok(!/Choose a level/.test(panel()) && adv().querySelector('.pw'), 'a listed power is not asked about');
      type('pow.0', 'Warp'); ok(nova() === '5 of 30' && picked(1) === '3', `renaming it changes the level (${nova()})`);
      adv().querySelector('summary').click(); await wait(20); ok(adv().open, 'Advanced opens');
      [...q('#points [aria-label="Level of power 1"]').children][0].click(); ok(nova() === '1 of 30' && adv().open, 'a level can be changed by hand, and Advanced stays open');
      type('pow.0', 'Flight'); ok(nova() === '3 of 30', 'a different listed power goes back to the book level');
      type('pow.0', 'Glow Hands'); const own = q('#points [aria-label="Level of power 1"]');
      ok(/Choose a level for Glow Hands/.test(panel()) && own && !own.closest('details'), 'a made-up power still asks, outside Advanced');
      [...document.querySelectorAll('.plus')].find(b => b.textContent === '+ Power').click(); type('pow.0', 'Flight'); dots('pow.d0', 5); type('pow.1', 'Warp'); dots('pow.d1', 3); ok(nova() === '30 of 30' && !Object.keys(V()).some(k => /^tn/.test(k) && V()[k]), 'nothing is tainted while it fits');
      dots('pow.d1', 5); ok(nova() === '30 of 30' && V()['tn.pow.d1'] === 5 && !V()['tn.pow.d0'], `the fewest dots are tainted to fit (${nova()}, ${JSON.stringify(V())})`);
      const note = q('#points .auto'); ok(note && !note.closest('details') && /5 dots/.test(note.textContent) && /Warp/.test(note.textContent), `the panel says so (${note && note.textContent})`);
      ok(/Taint is 5/.test(panel()), 'and shows the Taint');
      dots('pow.d1', 3); ok(!V()['tn.pow.d1'] && !q('#points .auto'), 'the taint goes away when it is not needed');
      press('More Flight'); dots('pow.d1', 5); ok(V()['tn.pow.d0'] === 1 && !V()['tn.pow.d1'] && /over by/.test(panel()), 'after a change by hand, tainted dots are left alone');
      [...document.querySelectorAll('#points button')].find(b => b.textContent === 'Choose for me').click(); ok(nova() === '30 of 30' && V()['tn.pow.d1'] === 5, 'Choose for me goes back to automatic');
      dots('pow.d0', 0); dots('pow.d1', 0); type('pow.0', ''); type('pow.1', ''); adv().querySelector('summary').click(); await wait(20); ok(!adv().open, 'Advanced closes');
    }
    q('#pts').click(); await wait(50);

    // ---- Equip sits at the end of the item's name ----
    { const f = l => q(`#p3 [aria-label="${l}"]`), box = l => f(l).getBoundingClientRect(), put = (l, t) => { f(l).value = t; f(l).dispatchEvent(new Event('input', {bubbles: true})) };
      put('Inventory 1 item', 'Grandfather\'s Old Cavalry Sabre'); const wide = box('Inventory 1 item').width;
      ok(f('Equip Inventory 1').hidden, 'no Equip button without damage');
      put('Inventory 1 damage', '5L'); const e = box('Equip Inventory 1'), n = box('Inventory 1 item'), y = box('Inventory 1 quantity');
      ok(!f('Equip Inventory 1').hidden && e.left >= n.right - 1 && e.right <= y.left && Math.abs((e.top + e.bottom) / 2 - (n.top + n.bottom) / 2) < 4, `Equip is between the name and Qty (${n.right}, ${e.left}-${e.right}, ${y.left})`);
      ok(f('Inventory 1 item').scrollWidth <= f('Inventory 1 item').clientWidth + 1, 'a long name shrinks to stay clear of it');
      put('Inventory 1 damage', ''); ok(Math.abs(box('Inventory 1 item').width - wide) < 1, 'the name gets its space back');
      put('Inventory 1 item', '') }

    // ---- a finalized character ----
    const named = (key, text) => { const f = q(`[data-k=${key}]`); f.value = text; f.dispatchEvent(new Event('input', {bubbles: true})); f.dispatchEvent(new Event('change', {bubbles: true})) };
    const button = (where, text) => [...document.querySelectorAll(where + ' button')].find(b => b.textContent === text), title = () => [...q('#points .done').querySelectorAll('h2,small')].map(e => e.textContent).join('|');
    q('#pts').click(); button('#points', 'Finalize character').click(); button('#pop', 'Finalize').click();
    ok(title() === 'Unnamed character', `no names yet (${title()})`);
    named('birth', 'Mara Quill'); ok(title() === 'Mara Quill', 'one name is the title on its own');
    named('nova', 'Vega'); ok(title() === 'Vega|Mara Quill', 'Nova name is the title and Birth name the subtitle');
    await slide(); ok(usable('#new') && usable('#redit') && q('#redit').getBoundingClientRect().width >= 34, 'a finalized character gets the Edit symbol as well'); await slide();
    ok(!/finalized/i.test(q('#points').textContent), 'the panel no longer says Character finalized');
    button('#points', 'Edit').click(); ok(!q('#points .done') && !shown('#redit'), 'Edit goes back to creation'); q('#pts').click(); await wait(50);

    // ---- shapes ----
    const pickShape = name => { q(T('arrow')).click(); q(`#dpop [aria-label="${name}"]`).click() };
    q(T('arrow')).click(); ok([...document.querySelectorAll('#dpop button')].map(b => b.getAttribute('aria-label')).join() === 'Arrow,Line,Square,Circle', 'the arrow button opens a menu of shapes');
    { const c = s => { const r = q(s).getBoundingClientRect(); return r.left + r.width / 2 }; ok(Math.abs(c('#dpop') - c(T('arrow'))) < 40, `the menu opens above its button (${c('#dpop') - c(T('arrow'))}px off)`) }
    q(T('arrow')).click(); ok(q('#dpop').hidden, 'and a second click closes it');
    for (const name of ['Square', 'Circle', 'Line']) {
      const n = sheet().length; pickShape(name); ok(q('#dpop').hidden && q(T('arrow')).getAttribute('aria-label') === name, `the button shows ${name}`);
      stroke([100, 700], [150, 720], [200, 740]); const o = sheet().at(-1);
      ok(sheet().length === n + 1 && Math.abs(o.x - 100) < 2 && Math.abs(o.w - 100) < 2 && Math.abs(o.h - 40) < 2, `${name} fills the area dragged`);
      q(T('select')).click(); ok(document.querySelectorAll('.mh').length === (name === 'Line' ? 2 : 4), `${name} has the right handles`);
      if (name !== 'Line') { const h = document.querySelectorAll('.mh')[3]; fire('pointerdown', 204, 744, h); fire('pointermove', 164, 824); fire('pointerup', 164, 824); const z = sheet().at(-1);
        ok(Math.abs(z.w - 60) < 2 && Math.abs(z.h - 120) < 2 && Math.abs(z.x - 100) < 2, `${name} can change proportions (${z.w} x ${z.h})`); q('#undo').click() }
      q('#undo').click(); ok(sheet().length === n, `Undo removes the ${name}`);
    }
    pickShape('Square'); { const r = pg.getBoundingClientRect(), u = r.width / 759, ev = (t, x, y) => pg.dispatchEvent(new PointerEvent(t, {bubbles: true, cancelable: true, isPrimary: true, pointerId: 9, button: 0, shiftKey: true, clientX: r.left + x * u, clientY: r.top + y * u}));
      ev('pointerdown', 100, 800); ev('pointermove', 180, 830); ev('pointerup', 180, 830); const o = sheet().at(-1); ok(Math.abs(o.w - o.h) < .5, 'Shift makes equal sides'); q('#undo').click() }
    pickShape('Arrow');

    // ---- typing, keys and labels ----
    const press = (key, more = {}, on = document.activeElement || document.body) => on.dispatchEvent(new KeyboardEvent('keydown', {key, bubbles: true, cancelable: true, ...more}));
    const active = () => q('#dock [data-t][aria-pressed=true]').dataset.t;
    const label = async text => { q(T('text')).click(); const r = pg.getBoundingClientRect(); pg.dispatchEvent(new MouseEvent('click', {bubbles: true, clientX: r.left + 200, clientY: r.top + 300}));
      const tx = [...document.querySelectorAll('.t .tx')].at(-1); tx.textContent = text; tx.dispatchEvent(new Event('input', {bubbles: true})); await wait(20); return tx };
    const anyColor = async v => { q('#color').click(); const i = q('#dpop input'); i.focus(); await wait(20); if (v) { i.value = v; i.dispatchEvent(new Event('change', {bubbles: true})) } else press('Escape'); await wait(20) };
    for (const [key, t] of Object.entries({p: 'draw', a: 'arrow', e: 'erase', t: 'text', v: 'select'})) { press(key, {}, document.body); ok(active() === t, `${key} picks ${t}`) }
    const count = sheet().length;
    let tx = await label('hi'); press('p'); ok(active() === 'select', 'letters typed in a label do not switch tools');
    await anyColor('#00aa88'); ok(sheet().at(-1).c === '#00aa88', 'Any color changes the label being typed');
    ok(document.activeElement === tx, 'and the cursor goes back into the label'); tx.blur(); await wait(20);
    tx = await label('one'); await anyColor(); document.activeElement.blur(); await wait(20);
    q(T('arrow')).click(); stroke([100, 700], [160, 740]); q('#undo').click();
    ok(sheet().some(o => o.text === 'one') && sheet().length === count + 2, 'Undo takes back the arrow but not the label before it');
    tx = await label(''); await anyColor(); document.activeElement.blur(); await wait(20); ok(sheet().every(o => o.d || o.text), 'an empty label is not left behind');
    tx = await label(''); const had = sheet().filter(o => o.d || o.text).length; q('#undo').click(); ok(sheet().length === had, 'Undo with an empty label open only closes it');
    q(T('arrow')).click(); stroke([100, 700], [160, 740]); q(T('select')).click(); ok(document.querySelectorAll('.mh').length === 2, 'Select picks up the arrow just drawn');
    { const h = document.querySelectorAll('.mh')[1], r = h.getBoundingClientRect(), before = sheet().at(-1); ok(r.width >= 22, `handles are easy to grab (${r.width}px)`);
      fire('pointerdown', 160, 740, h); fire('pointermove', 220, 720); fire('pointerup', 220, 720); const o = sheet().at(-1); ok(Math.abs(o.x + o.a[2] - 220) < 2 && Math.abs(o.x + o.a[0] - 100) < 2, 'dragging one end moves only that end') }
    press('z', {ctrlKey: true}, document.body); { const o = sheet().at(-1); ok(Math.abs(o.x + o.a[2] - 160) < 2, 'Ctrl+Z undoes it') }
    { const o = sheet().at(-1); stroke([130, 720], [131, 720]); fire('pointerdown', 130, 720); fire('pointerup', 130, 720) }
    const full = sheet().length; press('Delete', {}, document.body); ok(sheet().length === full - 1, 'Delete removes the selected arrow'); q('#undo').click();
    fire('pointerdown', 130, 720); fire('pointerup', 130, 720); q('#trash').click(); ok(sheet().length === full - 1, 'the trash can does too'); q('#undo').click();
    ok(parseFloat(getComputedStyle(document.documentElement).scrollPaddingBottom) >= 70, 'tabbing keeps the focused box above the bar');
    const drawn = document.querySelectorAll('.mark').length; ok(drawn > 0, 'there is a drawing to reload'); localStorage.setItem('test-drawn', drawn);

    q('#shrink').click(); ok(localStorage.getItem('aberrant-sheet:dockoff') === 'true', 'the shrunk bar is remembered'); ok(!dockOn('#dbar') && dockOn('#grow'), 'the bar shrinks'); q('#grow').click(); ok(dockOn('#dbar'), 'and comes back');

    q('#vboard').click(); await wait(100);
    ok(q('#btabs .add').textContent === '+' && await hover('#btabs .add') === 'New board', 'the new board button is just +, named on hover');
    ok(dockOn('#bpic') && dockOn('#bback'), 'boards add the picture and background buttons');
    q(T('arrow')).click(); { const f = q('#frame').getBoundingClientRect(), ev = (t, x, y) => q('#frame').dispatchEvent(new PointerEvent(t, {bubbles: true, cancelable: true, isPrimary: true, pointerId: 8, button: 0, clientX: f.left + x, clientY: f.top + y}));
      ev('pointerdown', 100, 100); ev('pointermove', 200, 160); ev('pointerup', 200, 160) }
    ok(document.querySelectorAll('#slide svg.ink').length === 1, 'arrows work on boards');
    q('#undo').click(); ok(!q('#slide svg.ink'), 'Undo works on boards');
    pickShape('Circle'); { const f = q('#frame').getBoundingClientRect(), ev = (t, x, y) => q('#frame').dispatchEvent(new PointerEvent(t, {bubbles: true, cancelable: true, isPrimary: true, pointerId: 8, button: 0, clientX: f.left + x, clientY: f.top + y}));
      ev('pointerdown', 100, 100); ev('pointermove', 200, 160); ev('pointerup', 200, 160); const e = q('#slide svg.ink'); ok(e && /A/.test(e.firstChild.getAttribute('d')), 'shapes work on boards'); q('#undo').click() }
    pickShape('Arrow'); q(T('select')).click(); q('#redo').click(); q('#undo').click();
    ok(await hover(T('draw')) === 'Draw (P)', 'hovering Draw shows Draw (P)');
    q('#btabs .add').click(); document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true})); await wait(50);
    ok(await hover('#undo') === 'Undo (Ctrl+Z)', 'Undo shows its name with nothing to undo');
    ok(q('#undo').getAttribute('aria-disabled') === 'true' && !q('#undo').disabled, 'Undo is faded but reachable');
    ok(+getComputedStyle(q('#undo')).opacity < 0.5, 'Undo looks faded');
    const before = q('#slide').innerHTML; q('#undo').click(); q('#redo').click();
    ok(q('#slide').innerHTML === before, 'empty Undo and Redo do nothing');
    q('#undo').blur(); q(T('erase')).focus(); await wait(50);
    ok(tipText() === 'Erase (E)', 'keyboard focus shows Erase (E)');
    q(T('erase')).blur(); ok(q('#tip').hidden, 'leaving hides the name');
    q(T('draw')).click(); ok(q(T('draw')).getAttribute('aria-pressed') === 'true', 'Draw still picks the tool');

    // ---- lists start with one line, receipts, house rules ----
    q(T('select')).click(); q('#vsheet').click(); q('#pts').click(); {
      const rows = t => [...document.querySelectorAll('.page input')].filter(f => new RegExp(`^${t}\\.\\d+$`).test(f.dataset.k)).length;
      ok(['bg', 'ab', 'mega', 'at', 'ar'].every(t => rows(t) === 1), `each list starts with one line (${['bg', 'ab', 'mega', 'at', 'ar'].map(rows)})`);
      const meter = n => [...document.querySelectorAll('#points .meter')].find(m => m.textContent.startsWith(n)), hit = (k, n) => q(`[data-k="${k}"]`).querySelectorAll('.hit')[n - 1].dispatchEvent(new MouseEvent('click', {bubbles: true}));
      const li = n => [...meter(n).querySelectorAll('li')].map(x => x.textContent).join();
      hit('Strength.0.d', 2); hit('bg.d0', 2); hit('a.Wits', 3); ok(/Brawl2/.test(li('Abilities')) && /Background2/.test(li('Backgrounds')) && /Wits2/.test(li('Mental')), `every meter has a receipt (${li('Abilities')} / ${li('Backgrounds')} / ${li('Mental')})`);
      const style = n => [...q('#points [aria-label="House rules style"]').children].find(b => b.textContent === n).click();
      style('No limits'); ok(/\u221e/.test(meter('Nova').textContent) && q('.house'), 'nova points can be unlimited');
      style('Epic'); ok(/of 50/.test(meter('Nova').textContent) && /of 30/.test(meter('Abilities').textContent), 'a style changes the totals');
      style('By the book'); ok(/of 30/.test(meter('Nova').textContent) && !q('.house'), 'and the book rules come back');
      hit('bg.d0', 2); hit('bg.d0', 1); hit('a.Wits', 3); hit('a.Wits', 2) }
    q('#pts').click();

    // ---- notebook ----
    q('#vbook').click(); await wait(100); {
      const D = q('#doc'), type = x => document.execCommand('insertText', false, x), strip = () => q('#kstrip').getClientRects().length > 0, tick = () => wait(30);
      ok(shown('#book') && !shown('main') && dockOn('#bpic') && !dockOn('#bback'), 'the notebook opens with the drawing bar');
      ok(!q('[aria-label="Clear formatting"]') && !strip(), 'no Clear formatting, and no table bar yet');
      D.focus(); type('My brawl is '); for (const c of '=Brawl') type(c); await tick(); D.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', bubbles: true, cancelable: true}));
      ok(q('#doc .fx') && q('#doc .fx').textContent === '2', `=Brawl brings in the number (${D.innerHTML})`);
      q('#kit [aria-label=Table]').click(); q('#pop [aria-label="3 by 2"]').click(); await tick(); ok(D.querySelectorAll('td').length === 6 && strip(), 'a table goes in, with its bar');
      q('#kstrip [data-w=row]').click(); ok(q('#doc table').rows.length === 3, 'rows can be added');
      D.blur(); await wait(50); ok(!strip(), 'the table bar goes away outside the table');
      { const r = document.createRange(); r.setStart(q('#doc td'), 0); D.focus(); getSelection().removeAllRanges(); getSelection().addRange(r); await wait(50) }
      ok(strip(), 'and comes back in it'); q('#kstrip [data-w=drop]').click(); await tick(); ok(!q('#doc table') && !strip(), 'its delete button deletes the table');
      q('#undo').click(); ok(q('#doc table'), 'Undo brings the table back');
      { const d = new DataTransfer(); d.setData('text/html', '<p onclick="pwn=1">Safe<script>pwn=1<\/script><img src=x onerror="pwn=1"><a href="javascript:pwn=1">link</a></p>'); d.setData('text/plain', 'x');
        D.focus(); D.dispatchEvent(new ClipboardEvent('paste', {clipboardData: d, bubbles: true, cancelable: true})); await wait(50);
        ok(/Safelink/.test(D.textContent) && !/onclick|onerror|javascript|script/.test(D.innerHTML), 'a paste keeps its words and loses anything that could run') }
      q(T('arrow')).click(); const P = q('#pb'), r = P.getBoundingClientRect(), ev = (n, x, y) => P.dispatchEvent(new PointerEvent(n, {bubbles: true, cancelable: true, isPrimary: true, pointerId: 9, button: 0, clientX: r.left + x, clientY: r.top + y}));
      ev('pointerdown', 300, 500); ev('pointermove', 400, 560); ev('pointerup', 400, 560); ok(document.querySelectorAll('#pb .mark').length === 1 && !q('main .mark:not([data-id])'), 'arrows work in books');
      q(T('select')).click(); q('#ktabs .add').click(); document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true})); await wait(50); ok(q('#ktabs').children.length === 3 && !q('#doc table') && !q('#pb .mark'), 'a second book starts empty');
      q('#ktabs button').click(); await tick(); ok(q('#doc table') && q('#pb .mark') && q('#doc .fx').textContent === '2', 'the first book is as it was left') }
    q('#vboard').click(); await wait(100); q(T('draw')).click();

    // the picked tool stays readable under the mouse: turn :hover rules into a class, which weighs the same
    const css = document.createElement('style');
    css.textContent = [...document.querySelectorAll('style')].map(x => x.textContent).join('\n').replaceAll(':hover', '.hovered');
    document.head.append(css);
    const look = () => { const c = getComputedStyle(q(T('draw'))); return c.color + ' on ' + c.backgroundColor };
    const picked = look(); q(T('draw')).classList.add('hovered');
    ok(look() === picked, `picked tool keeps its colors under the mouse (${look()}, not ${picked})`);
    css.remove();

    // a real 400px window, opened while dark mode is on
    q('#dark').click(); await wait(300);
    const reply = new Promise(r => addEventListener('message', e => r(e.data)));
    const frame = document.createElement('iframe'); frame.style.cssText = 'position:fixed;left:0;top:0;border:0;width:400px;height:800px';
    frame.src = location.href + '?narrow'; document.body.append(frame);
    fails.push(...await Promise.race([reply, wait(5000).then(() => ['the narrow window never answered'])]));
  } catch (e) { fails.push('error: ' + e.message) }
  const out = document.createElement('pre'); out.id = 'result'; out.textContent = fails.length ? 'FAIL\n' + fails.join('\n') : 'PASS';
  document.body.append(out);
});
</script>
"""


# A second page load, with animations on: things that open or change must move, and must not be left behind.
MOTION = r"""
<script>
addEventListener('load', async () => {
  const fails = [], q = s => document.querySelector(s), ok = (pass, what) => { if (!pass) fails.push(what) }, wait = ms => new Promise(r => setTimeout(r, ms));
  const moves = s => { const e = q(s); return !!e && e.getAnimations({subtree: true}).length > 0 };
  addEventListener('error', e => fails.push('page error: ' + e.message));
  try {
    await wait(500); q('#pts').click(); document.getAnimations().forEach(a => a.finish());
    q('#pts').click(); ok(moves('#points'), 'the Points panel slides in');
    document.getAnimations().forEach(a => a.finish());
    q('#p1 [data-k="a.Strength"]').querySelectorAll('.hit')[2].dispatchEvent(new MouseEvent('click', {bubbles: true}));
    ok(moves('#p1 [data-k="a.Strength"]'), 'dots fill in'); ok(moves('#points .track'), 'the point bars glide');
    document.getAnimations().forEach(a => a.finish());
    q('#points .info').click(); ok(moves('#pop'), 'pop-ups ease in');
    document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true}));
    ok(q('#pop') && q('#pop').inert, 'and ease out, unusable meanwhile'); await wait(400); ok(!q('#pop'), 'then are gone');
    q('#points .info').click(); q('#points .info').click(); ok(document.querySelectorAll('#pop').length === 1, 'reopening never leaves two');
    q('#pts').click(); ok(moves('#points'), 'the panel slides out');
    q('#color').click(); ok(moves('#dpop'), 'the palette rises'); q('#color').click(); ok(moves('#dpop') && q('#dpop').childElementCount, 'and drops away with its colors');
    q('#shrink').click(); ok(moves('#grow'), 'the shrunk bar appears softly'); q('#grow').click(); ok(moves('#dbar'), 'and so does the full bar');
    { const was = document.documentElement.matches('.dark'); document.startViewTransition = f => { setTimeout(f, 60) }; q('#dark').click(); q('#dark').click(); await wait(300); delete document.startViewTransition; ok(document.documentElement.matches('.dark') === was && q('#dark').getAttribute('aria-pressed') === String(was), 'two quick clicks on dark mode cancel out') }
    q('#more').click(); ok(moves('#fold'), 'the folder slides');
    q('#vboard').click(); await wait(50); ok(moves('#board'), 'boards fade in'); q('#vsheet').click(); ok(moves('main'), 'and so does the sheet');
  } catch (e) { fails.push('error: ' + e.message) }
  const out = document.createElement('pre'); out.id = 'result'; out.textContent = fails.length ? 'FAIL\n' + fails.join('\n') : 'PASS'; document.body.append(out);
});
</script>
"""


def find_chrome():
    places = [os.environ.get("CHROME"), shutil.which("google-chrome"), shutil.which("chromium"),
              r"C:\Program Files\Google\Chrome\Application\chrome.exe",
              "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]
    return next((p for p in places if p and Path(p).exists()), None)


def newest_sheet():
    def version(path):
        found = re.search(r"V(\d+(?:\.\d+)*)$", path.stem)
        return tuple(map(int, found[1].split("."))) if found else ()
    return max(ROOT.glob("Aberrant Character Sheet V*.html"), key=version)


def main():
    chrome = find_chrome()
    if not chrome:
        sys.exit("Chrome wasn't found. Set CHROME to its path.")
    sheet = newest_sheet()
    head, tail = sheet.read_text(encoding="utf-8").rsplit("</body>", 1)
    failed = False
    # the main checks run with "reduce motion" on, so every change is finished as soon as it is made
    for name, script, flags in (("checks", CHECKS, ["--force-prefers-reduced-motion"]), ("motion", MOTION, [])):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            page = Path(tmp, "sheet.html")
            page.write_text(head + script + "</body>" + tail, encoding="utf-8")
            run = subprocess.run(
                [chrome, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={Path(tmp, 'profile')}",
                 "--host-resolver-rules=MAP * ~NOTFOUND", "--window-size=1500,1000", "--virtual-time-budget=30000", *flags,
                 "--dump-dom", page.as_uri()],
                capture_output=True, text=True, encoding="utf-8", timeout=90)
        found = re.search(r'<pre id="result">(.*?)</pre>', run.stdout, re.S)
        result = html.unescape(found[1]) if found else "FAIL\nthe checks never finished\n" + run.stderr[-1000:]
        print(f"{sheet.name}, {name}: {result}")
        failed |= result != "PASS"
    sys.exit(failed)


if __name__ == "__main__":
    main()
