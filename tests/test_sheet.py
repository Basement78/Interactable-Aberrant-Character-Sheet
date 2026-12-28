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
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CHECKS = r"""
<script>
addEventListener('load', async () => {
  const fails = [], q = s => document.querySelector(s), wait = ms => new Promise(r => setTimeout(r, ms));
  const ok = (pass, what) => { if (!pass) fails.push(what) };
  const T = t => `#dock [data-t=${t}]`;
  const names = {'#file': 'File', '#save': 'Save file', '#new': 'New character', '#redit': 'Edit', '#gear': 'Settings', '#history': 'History', '#open': 'Open file', '#print': 'Print / PDF', '#d20': 'Roll dice', '#wbtn': 'Wiki', '#keep': 'Backups', '#dark': 'Dark mode', '#sound': 'Sounds', '#home': 'Dice at home', [T('select')]: 'Select', [T('draw')]: 'Draw', [T('arrow')]: 'Arrow', '#color': 'Color', '#thick': 'Thickness', '#trash': 'Delete', '#shrink': 'Hide the drawing bar', '#bback': 'Background',
    [T('erase')]: 'Erase', [T('text')]: 'Text', '#bpic': 'Add picture', '#undo': 'Undo', '#redo': 'Redo'};
  const tipText = () => q('#tip').hidden ? '' : q('#tip b').textContent;
  const undoTop = () => { if (q('#pop')) q('#pop .x').click(); q('#history').click(); const b = q('#pop .back'); if (b) b.click(); if (q('#pop')) q('#pop .x').click() };
  // a scroll hides hints, and one from an earlier step can be reported late here, so a hint that went is asked for once more
  const hover = async s => { const at = e => e.dispatchEvent(new PointerEvent('pointerover', {bubbles: true, pointerType: 'mouse', buttons: 0})); at(q(s)); await wait(600); if (q('#tip').hidden) { at(document.body); at(q(s)); await wait(600) } return tipText() };
  const shown = s => !!q(s) && getComputedStyle(q(s)).display !== 'none';
  addEventListener('error', e => fails.push('page error: ' + e.message));
  if (location.search === '?narrow') {
    await wait(300);
    ok(document.querySelectorAll('.mark').length === +localStorage.getItem('test-drawn'), 'drawings survive a reload');
    ok(innerWidth === 400, 'narrow window is 400px wide');
    ok(![...document.querySelectorAll('#bar *')].some(e => getComputedStyle(e).position === 'absolute' && e.getBoundingClientRect().right > document.documentElement.clientWidth), 'nothing put away in the bar makes the page scroll sideways');
    ok(shown('#dark .sun') && !shown('#dark .moon'), 'dark mode comes back with the sun showing');
    { const at = () => { const r = q('#gear').getBoundingClientRect(); return [r.left, r.top].map(Math.round) }, done = () => q('#fold').getAnimations({subtree: true}).forEach(a => a.finish()), a = at(); q('#gear').click(); done(); const b = at(); q('#gear').click(); done(); ok(Math.abs(a[0] - b[0]) < 8 && Math.abs(a[1] - b[1]) < 8, `... stays put in a narrow window (${a} to ${b})`) }
    q('#vboard').click(); await wait(100);
    for (const s of Object.keys(names)) {
      const f = q(s).closest('.extra'); if (f && !f.matches('.open')) { f.previousElementSibling.click(); f.parentNode.getAnimations({subtree: true}).forEach(a => a.finish()) }
      if (q(s).hidden) continue;   // Edit is only for finalized characters
      const r = q(s).getBoundingClientRect(), box = q(s).closest('#bar,#dbar,#sides').getBoundingClientRect();
      ok(r.width >= 34 && r.height >= 34, `${s} is big enough to click`);
      if (s === '#sound') { const v = q('#vol').getBoundingClientRect(), m = q('#fold').getBoundingClientRect(); ok(v.left >= 0 && v.right <= innerWidth && v.top >= m.bottom - 1 && v.left < r.right && v.right > r.left - 40, `the volume slider drops under the menu in a narrow window (${[v.left, v.right, v.top, m.bottom].map(Math.round)})`) }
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

    const usable = s => shown(s) && getComputedStyle(q(s)).visibility === 'visible' && q(s).getBoundingClientRect().right <= q('#extra').getBoundingClientRect().right + 1, still = async () => { (q('#fold') || q('#extra')).getAnimations({subtree: true}).forEach(a => a.finish()); await wait(20) }, slide = async () => { q('#gear').click(); await still() };
    ok(shown('#gear') && !usable('#history') && q('#extra').getBoundingClientRect().width < 1, 'History is tucked away');
    await slide(); ok(usable('#history') && q('#gear').getAttribute('aria-expanded') === 'true', '... slides it open'); ok(['#history', '#sound', '#home', '#dark'].every(s => { const r = q(s).getBoundingClientRect(), b = q('#extra').getBoundingClientRect(); return r.left >= b.left - 1 && r.right <= b.right + 1 }), 'every button in the folder shows in full');
    ok(q('#history').getBoundingClientRect().right <= q('#gear').getBoundingClientRect().left, 'to the left of the ... button');
    const shade = () => q('#fold') && getComputedStyle(q('#fold')).backgroundColor, inside = x => { const f = q('#fold').getBoundingClientRect(), r = q(x).getBoundingClientRect(); return r.left >= f.left && r.right <= f.right };
    ok(shade() && shade() !== 'rgba(0, 0, 0, 0)' && shade() !== getComputedStyle(q('#history')).backgroundColor && inside('#gear') && inside('#history'), 'one shaded region holds the ... and its options');
    await slide(); ok(!usable('#history') && q('#gear').getAttribute('aria-expanded') === 'false', '... again closes it');
    ok(shade() === 'rgba(0, 0, 0, 0)', 'no shading while closed');
    await slide(); document.body.dispatchEvent(new PointerEvent('pointerdown', {bubbles: true})); await still(); ok(!usable('#history'), 'a click elsewhere closes it');
    await slide(); q('#gear').dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true})); await still(); ok(!usable('#history'), 'Escape closes it');
    { // Save, Open and Print share a File folder
      const box = s => q(s).getBoundingClientRect(), held = ['#save', '#open', '#print', '#new'], out = () => held.filter(s => getComputedStyle(q(s)).visibility === 'visible' && box(s).right <= box('#files').right + 1).length, done = async () => { document.querySelectorAll('.fold').forEach(f => f.getAnimations({subtree: true}).forEach(a => a.finish())); await wait(20) }, press = async s => { q(s).click(); await done() };
      ok(q('#file') && q('#files') && held.every(s => q(s).closest('#files')), 'one File folder holds Save, Open, Print and New'); ok([...document.querySelectorAll('#files button')].map(b => b.id).join() === 'open,save,new,print' && q('#redit').closest('#extra'), 'in the order Open, Save, New, Print, with Edit in the settings'); ok([...q('#extra').children].map(b => b.id).join() === 'keep,history,redit,home,dark,sound,vol', 'the settings run Backups, History, Edit, Dice at home, Dark mode, Volume'); { const l = q('#steps > i').getBoundingClientRect(); ok(l.height > 10 && l.width >= 1 && l.left > box('#tredo').right && l.right < box('#gear').left && Math.abs(l.top + l.bottom - box('#gear').top - box('#gear').bottom) < 2, `a divider sits between redo and the gear (${l.width}x${l.height})`) };
      if (q('#files')) {
        ok(out() === 0 && box('#files').width < 1, 'tucked away at first'); await press('#file'); ok(out() === 4 && q('#file').getAttribute('aria-expanded') === 'true', 'File slides them open');
        await press('#gear'); ok(out() === 0 && usable('#history'), 'opening the other folder closes this one'); await press('#file'); ok(out() === 4 && !usable('#history'), 'and the other way around');
        document.body.dispatchEvent(new PointerEvent('pointerdown', {bubbles: true})); await done(); ok(out() === 0, 'a click elsewhere closes it'); await press('#file'); q('#file').dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true})); await done(); ok(out() === 0, 'and so does Escape');
        ok(box('#file').left < box('#d20').left && box('#d20').right < box('#status').left && !q('#more') && q('#keep').closest('#extra') && q('#views').getBoundingClientRect().top >= q('#bar').getBoundingClientRect().bottom && Math.abs(q('#views').getBoundingClientRect().left + q('#views').getBoundingClientRect().right - q('#sides').getBoundingClientRect().left - q('#sides').getBoundingClientRect().right) < 4 && box('#gear').left > box('#status').left && q('#pts').getBoundingClientRect().top >= q('#bar').getBoundingClientRect().bottom && q('#wbtn').getBoundingClientRect().top >= q('#bar').getBoundingClientRect().bottom && box('#wbtn').left < 60 && box('#pts').right > innerWidth - 60 && q('#dark').closest('#extra'), 'File and the d20 sit on the left, the gear on the right with dark mode and backups in it, Wiki, the views and Points in a row below'); { const v = s => getComputedStyle(q(s)).visibility === 'visible' && box(s).right <= box('#files').right + 1; ok(!v('#new'), 'New character is tucked away'); await press('#file'); ok(v('#new') && out() === 4 && !usable('#dark') && box('#new').left >= box('#file').right, 'File slides out New character'); await press('#file'); ok(!v('#new'), 'and puts them away') } { const x = box('#gear').left; await press('#gear'); ok(Math.abs(box('#gear').left - x) < 8, 'and ... stays put when it opens'); await press('#gear') }
        const was = print; let n = 0; window.print = () => n++; await press('#file'); await press('#print'); window.print = was; ok(n === 1 && out() === 0, 'choosing one does its job and closes the folder') }
    }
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
    { const y1 = sheet()[0].y; q('#undo').click(); ok(Math.abs(sheet()[0].y - y0) < .01 && sheet()[0].c === '#111111', `Undo takes the line away again and the arrow moves back with it (${y0}, ${sheet()[0].y})`); q('#undo').click(); ok(sheet()[0].c !== '#111111', 'the next Undo takes back the color'); q('#redo').click(); q('#redo').click(); ok(Math.abs(sheet()[0].y - y1) < .01 && sheet()[0].c === '#111111', 'Redo goes forward through both'); q('#undo').click(); q('#undo').click(); [...document.querySelectorAll('.sm.plus')].find(b => b.getAttribute('aria-label') === 'Add an ability under Appearance').click(); await wait(50); ok(q('#redo').getAttribute('aria-disabled') === 'true', 'a new change ends the redo line') }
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
      { const li = [...document.querySelectorAll('#points .part')]; ok(li.length === 1 && /3\/6 ability dots/.test(li[0].textContent), `an unfinished pack is marked (${li.map(x => x.textContent)})`);
        li[0].dispatchEvent(new PointerEvent('pointerover', {bubbles: true, pointerType: 'mouse', buttons: 0})); await wait(700); const s = q('#tip').hidden ? '' : q('#tip').textContent; ok(/6 ability dots/.test(s) && /3 more/.test(s) && /free/.test(s), `and hovering explains it (${s})`);
        document.body.dispatchEvent(new PointerEvent('pointerover', {bubbles: true, pointerType: 'mouse'})) }
      ['Dexterity.5.d', 'Dexterity.6.d'].forEach(five); ok(has('7/12 ability dots'), `a second pack raises the maximum (${lines().join(', ')})`);
      [...abil, 'Dexterity.5.d', 'Dexterity.6.d'].forEach(k => { for (let i = 4; i >= 0; i--) q(`#p1 [data-k="${k}"]`).querySelectorAll('.hit')[i].dispatchEvent(new MouseEvent('click', {bubbles: true})) }) }
    q('#pts').click(); await wait(50);

    // ---- power levels and tainted dots look after themselves ----
    q('#pts').click(); {
      const V = () => JSON.parse(localStorage.getItem('aberrant-sheet:last')).v, panel = () => q('#points').textContent;
      const type = (k, t) => { const f = q(`#p1 [data-k="${k}"]`); f.value = t; f.dispatchEvent(new Event('input', {bubbles: true})) };
      const dots = (k, n) => { const h = q(`#p1 [data-k="${k}"]`).querySelectorAll('.hit'), hit = e => { e.dispatchEvent(new MouseEvent('click', {bubbles: true})); const yes = [...document.querySelectorAll('#pop button')].find(b => /^Remove (dot|\d+ dots)$/.test(b.textContent)); if (yes) yes.click() }; if (n) hit(h[+q(`#p1 [data-k="${k}"]`).getAttribute('aria-valuenow') > n ? n : n - 1]); else for (let i = (V()[k] || 0) - 1; i >= 0; i--) hit(h[i]) };   // a finalized character asks before a dot goes
      const nova = () => [...document.querySelectorAll('#points .meter')].find(m => m.textContent.startsWith('Nova')).querySelector('b').textContent;
      const adv = () => q('#points details'), inAdv = t => adv().textContent.includes(t), press = l => q(`#points [aria-label="${l}"]`).click();
      const picked = i => { const b = q(`#points [aria-label="Level of power ${i}"] [aria-pressed=true]`); return b && b.textContent };
      ok(adv() && !adv().open, 'Advanced starts closed');
      ok(inAdv('Extra Initiative') && inAdv('Extra Quantum Pool'), 'extras are in Advanced');
      const rule = on => [...q('#points [aria-label="Mega-Attributes and powers need high enough scores"]').children].find(b => b.textContent === (on ? 'On' : 'Off')).click(), said = () => q('#toast') ? q('#toast').textContent : document.body.textContent;
      const level = (k, n) => { const now = V()[k] ?? 1; if (now !== n) dots(k, n) }, name = (k, t) => { const f = q(`#p1 [data-k="${k}"]`), go = e => f.dispatchEvent(new FocusEvent(e, {bubbles: true})); go('focusin'); f.value = t; f.dispatchEvent(new Event('input', {bubbles: true})); go('focusout') };
      const marked = k => q(`#p1 [data-k="${k}"]`).matches('.halt'), text = k => q(`#p1 [data-k="${k}"]`).value;
      {   // ---- limits stop you ----
        type('pow.0', 'Warp'); dots('pow.d0', 2); ok(!V()['pow.d0'] && marked('quantum') && /Warp needs Quantum 3/.test(said()), `a power needs its Quantum first (${V()['pow.d0']})`);
        dots('quantum', 3); dots('pow.d0', 2); ok(V()['pow.d0'] === 2 && !marked('quantum'), 'and then it can be bought');
        dots('quantum', 2); ok(V().quantum === 3 && /Warp needs Quantum 3/.test(said()), 'Quantum cannot drop below what a power needs');
        dots('pow.d0', 0); type('mega.0', 'Mega-Strength'); dots('mega.d0', 3); ok((V()['mega.d0'] || 0) <= 1 && marked('a.Strength') && /Strength 2/.test(said()), `a Mega-Attribute stops at its attribute (${V()['mega.d0']})`);
        dots('a.Strength', 3); dots('mega.d0', 3); ok(V()['mega.d0'] === 3, 'raising the attribute makes room');
        dots('a.Strength', 1); ok(V()['a.Strength'] === 3 && marked('mega.d0'), 'which then cannot be lowered under it');
        name('mega.0', 'Mega-Wits'); ok(text('mega.0') === 'Mega-Strength' && /Mega-Wits 3 needs Wits 3/.test(said()), `renaming cannot break the rule either (${text('mega.0')})`);
        dots('mega.d0', 0); type('mega.0', ''); dots('a.Strength', 1);
        type('pow.0', 'Glow Hands'); dots('pow.d0', 3); q('#points [aria-label="Level of power 1"]').children[0].click(); name('pow.0', 'Nothing Like It'); ok(text('pow.0') === 'Nothing Like It', 'a legal new name is kept');
        q('#points [aria-label="Highest starting Taint"]').value = '2'; q('#points [aria-label="Highest starting Taint"]').onchange(); press('More Nothing Like It'); press('More Nothing Like It'); press('More Nothing Like It'); ok(V()['tn.pow.d0'] === 2, `Taint has a limit too (${V()['tn.pow.d0']})`);
        [...document.querySelectorAll('#points button')].find(b => b.textContent === 'By the book').click(); [...document.querySelectorAll('#points button')].find(b => b.textContent === 'Choose for me').click(); dots('pow.d0', 0); type('pow.0', '');
        dots('quantum', 1); rule(0); type('pow.0', 'Warp'); dots('pow.d0', 1); ok(V()['pow.d0'] === 1, 'the house rule lifts it'); rule(1);
        ok(/Warp needs Quantum 3/.test(panel()), 'a sheet that no longer fits says why'); [...document.querySelectorAll('#points button')].find(b => b.textContent === 'Finalize character').click();
        ok(/Warp needs Quantum 3/.test(q('#pop').textContent) && ![...document.querySelectorAll('#pop button')].some(b => b.textContent === 'Finalize'), 'and cannot be finalized'); [...document.querySelectorAll('#pop button')].find(b => b.textContent === 'Keep editing').click();
        [...q('#points [aria-label="Mode"]').children][1].click(); ok(V().mode !== 'play', 'or switched to playing'); if (q('#pop')) [...document.querySelectorAll('#pop button')].find(b => b.textContent === 'Keep editing').click();
        dots('pow.d0', 0); type('pow.0', ''); rule(0);
      }
      {   // ---- Extras on powers ----
        const ex = () => q('#p1 .sm.ext'), chip = t => [...document.querySelectorAll('#pop .chip')].find(b => b.textContent === t), xp = () => q('#points .big').firstChild.value, shut = () => { if (q('#pop')) q('#pop .x').click() };
        ok(ex() && ex().hidden, 'an empty line has no Extra button');
        type('pow.0', 'Claws'); dots('pow.d0', 3); ok(!ex().hidden && ex().textContent === '+ Extra' && nova() === '3 of 30', `a level 1 power can take an Extra (${nova()})`);
        ex().click(); chip('+ Area').click(); ok(nova() === '9 of 30' && ex().textContent === 'Area', `one Extra makes it level 2 (${nova()}, ${ex().textContent})`);
        chip('+ Homing').click(); ok(nova() === '15 of 30' && ex().textContent === '2 Extras' && /Area, Homing/.test(text('pow.0.b')), `two make it level 3 (${nova()}, ${text('pow.0.b')})`);
        ok(!chip('+ Range') && /no more/i.test(q('#pop').textContent), 'and that is as many as it can have'); chip('Homing ×').click(); ok(nova() === '9 of 30' && chip('+ Range'), 'removing one lowers the price'); shut();
        ok(/Claws \(Area\)/.test(panel()), 'the receipt names it');
        name('pow.0', 'Warp'); ok(text('pow.0') === 'Claws' && /level 3/.test(said()), `a level 3 power cannot have one (${text('pow.0')})`);
        type('pow.0', 'Quantum Bolt'); dots('pow.d0', 5); ok(nova() === '25 of 30', `level 2 with an Extra costs as level 3 (${nova()})`); ex().click(); ok(!chip('+ Homing'), 'and level 2 takes one'); shut();
        ex().click(); chip('Area ×').click(); shut(); q('#points [aria-label="Taint dots when nova points run out"]').children[0].click();
        const more = [...document.querySelectorAll('.plus')].find(b => b.textContent === '+ Power'); if (!q('#p1 [data-k="pow.1"]')) more.click();
        type('pow.1', 'Flight'); dots('pow.d1', 5); ok(nova() === '30 of 30', `full (${nova()})`); ex().click(); chip('+ Area').click();
        ok(!V()['px.0'] && [...document.querySelectorAll('#points .meter.stop')].length === 1 && nova() === '30 of 30', 'an Extra you cannot afford is stopped'); shut();
        dots('pow.d1', 0); type('pow.1', ''); type('pow.0', 'Claws'); dots('pow.d0', 3);
        [...q('#points [aria-label="Mode"]').children][1].click(); ok(V().mode === 'play', 'playing'); { const i = q('#points .award input'); i.value = 50; i.closest('form').dispatchEvent(new Event('submit', {bubbles: true, cancelable: true})) }
        const buy = t => [...document.querySelectorAll('#pop button')].find(b => b.textContent.startsWith(t));
        ex().click(); chip('+ Area').click(); ok(buy('Buy for 9 XP') && buy('Buy tainted for 5 XP'), `in play it costs the difference (${q('#pop').textContent})`);
        const had = V()['taint.b'] || 0; buy('Buy tainted').click(); shut(); ok(xp() === '45' && ex().textContent === 'Area' && V()['taint.b'] === had + 1, `tainted, it is half and adds one Taint (${xp()}, ${V()['taint.b']})`);
        undoTop(); ok(xp() === '50' && ex().textContent === '+ Extra' && !V()['taint.b'], `undo gives both back (${xp()})`);
        { // the tracker above it
          const type = (k, v) => { const e = q(`.page [data-k="${k}"]`); e.value = v; e.dispatchEvent(new Event('input', {bubbles: true})) }, P = t => [...document.querySelectorAll('#points button')].find(b => b.textContent === t || b.getAttribute('aria-label') === t), chip = t => [...document.querySelectorAll('#pop button')].find(b => b.textContent === t), row = n => [...document.querySelectorAll('#points .vital')].find(e => e.dataset.n === n), said = n => row(n).querySelector('.row b').textContent, real = Math.random, undo = () => q('#toast button').click(), marks = () => Object.keys(V()).filter(k => /^hp\.\d+\.x$/.test(k) && V()[k]).sort((a, b) => a.split('.')[1] - b.split('.')[1]).map(k => k.split('.')[1] + ['', '/', 'X'][V()[k]]).join(' ');
          ok(['Health', 'Quantum', 'Willpower'].every(row), 'the panel tracks health, quantum and Willpower'); { const y = s => [...document.querySelector('#points').children].findIndex(e => e.matches(s)); ok(q('#points .wallet .store') && y('.wallet') >= 0 && y('.wallet') < y('.track1'), 'the shop is inside the XP box, above the tracker') }
          if (row('Health')) {
            ok(/Unhurt/.test(said('Health')), `health says how you are (${said('Health')})`); if (P('Fill in the usual levels')) P('Fill in the usual levels').click(); ok(q('[data-k="hp.3"]').value === 'Wounded' && q('[data-k="hp.3.p"]').value === '-2', 'the usual health levels can be filled in');
            P('Take damage').click(); chip('Lethal').click(); chip('1').click(); P('Take damage').click(); chip('Bashing').click(); chip('2').click(); ok(marks() === '0X 1/ 2/' && /Injured/.test(said('Health')) && /−1/.test(said('Health')), `damage marks levels, lethal first (${marks()}, ${said('Health')})`);
            P('Take damage').click(); chip('Lethal').click(); chip('1').click(); ok(marks() === '0X 1X 2/ 3/' && /Wounded.*−2/.test(said('Health')), `lethal pushes bashing down (${marks()})`); undo(); ok(marks() === '0X 1/ 2/', 'and can be undone');
            P('Take damage').click(); chip('Bashing').click(); chip('5').click(); ok(marks() === '0X 1X 2/ 3/ 4/ 5/ 16/' && /Incapacitated/.test(said('Health')), `a full chart turns bashing into lethal (${marks()})`);
            P('Heal').click(); chip('All bashing').click(); ok(marks() === '0X 1X', `healing takes marks off (${marks()})`); P('Heal').click(); chip('Everything').click(); ok(!marks() && /Unhurt/.test(said('Health')), 'all of them if you like');
            const full = () => said('Quantum').split(' of ').map(Number), [now, max] = full(); ok(now === max && max === 20 + 2 * (V().quantum || 1) + (V()['pool.b'] || 0), `quantum counts what is left (${now} of ${max})`);
            for (let i = 0; i < 12; i++) P('Spend 1 Quantum').click(); ok(full()[0] === max - 12 && V()['pool.s'] === 12, 'spending marks the boxes'); P('Spend 1 Willpower').click(); const wp = said('Willpower');
            P('Rest').click(); ok(/4 an hour/.test(q('#pop').textContent), 'rest shows its rate'); [...document.querySelectorAll('#pop button')].find(b => /^Take it easy/.test(b.textContent)).click(); ok(full()[0] === max - 10, `an easy hour gives 2 back (${full()})`); P('Rest').click(); [...document.querySelectorAll('#pop button')].find(b => /^Rest fully/.test(b.textContent)).click(); ok(full()[0] === max - 6, 'full rest gives 4');
            P('Rest').click(); [...document.querySelectorAll('#pop button')].find(b => /^Sleep/.test(b.textContent)).click(); ok(full()[0] === max && said('Willpower') !== wp && !V()['will.s'], `a night fills it and returns 1 Willpower (${full()}, ${said('Willpower')})`); undo(); ok(full()[0] === max - 6 && said('Willpower') === wp, 'which can be undone');
            Math.random = () => .7; P('Roll initiative').click(); ok(+q('#pop .rolled b').textContent === 8 + +q('[data-k="init"]').value, `initiative is a die and your score (${q('#pop .rolled').textContent})`); shut();
            P('Roll an ability').click(); [...document.querySelectorAll('#pop .good')].find(e => e.querySelector('b').textContent === 'Endurance').querySelector('button').click(); { const n = +q('[data-k="Stamina.0.n"]').value; ok(+q('#pop .rolled b').textContent === n && /success/.test(q('#pop .rolled').textContent), `abilities roll their pool (${q('#pop .rolled').textContent})`) } shut();
            { ok(row('Taint') && /^0 of 10/.test(said('Taint')) && !q('#points .abs'), `Taint is tracked (${row('Taint') && said('Taint')})`);
              if (row('Taint')) { const d = q('#p1 [data-k="taint"]').querySelectorAll('.hit'); d[4].dispatchEvent(new MouseEvent('click', {bubbles: true})); ok(/^5 of 10/.test(said('Taint')) && /2 more/.test(row('Taint').textContent), `it says how many aberrations are missing (${row('Taint').textContent})`);
                type('ab.0', 'Scales, Third eye'); const l = [...document.querySelectorAll('#points .abs>*')]; ok(l.map(e => e.textContent).join() === 'Scales,Third eye' && !/more/.test(row('Taint').textContent), `and lists yours (${l.map(e => e.textContent)})`); document.activeElement.blur(); await wait(300); document.body.dispatchEvent(new PointerEvent('pointerover', {bubbles: true, pointerType: 'mouse'})); const chip1 = q('#points .abs>*'); chip1.dispatchEvent(new PointerEvent('pointerover', {bubbles: true, pointerType: 'mouse', buttons: 0})); await wait(800); ok(!q('#tip').hidden && /hardened/.test(q('#tip').textContent), `with what each one means (${q('#tip').hidden}, ${q('#tip').textContent}, ${chip1.isConnected}, ${!!q('#pop')})`);
                P('Gain 1 temporary Taint').click(); ok(V()['taint.s'] === 1 && /1 temporary/.test(row('Taint').textContent), 'temporary Taint has its own count'); P('Lose 1 temporary Taint').click(); ok(!V()['taint.s'], 'up and down'); type('ab.0', ''); { const drop = () => { d[0].dispatchEvent(new MouseEvent('click', {bubbles: true})); const yes = [...document.querySelectorAll('#pop button')].find(b => /^Remove (dot|\d+ dots)$/.test(b.textContent)); if (yes) yes.click() }; drop(); if (V()['taint.b']) drop() } } }
            const left = full()[0]; const use = [...document.querySelectorAll('#points .deed')].find(e => /Claws/.test(e.textContent)); ok(use, 'powers are listed'); if (use) { use.querySelector('button').click(); ok(full()[0] === left - 1, `using one spends its quantum (${full()}, was ${left})`); shut() }
            { const on = s => { const b = q(s); return b && !b.hidden ? b : null }, u = on('.page .deedp'); ok(u && u.textContent === 'Use, 1', `the sheet has a Use button by the power (${u && u.textContent})`); if (u) { const bg = e => getComputedStyle(e).backgroundColor, pu = [...document.querySelectorAll('#points .deed button')].find(b => /^Use/.test(b.textContent)); await wait(300); ok(bg(u) === 'rgb(71, 77, 198)' && pu && bg(pu) === bg(u), `Use stands out on the sheet and in the panel (${bg(u)}, ${pu && bg(pu)})`); const l = full()[0]; u.click(); ok(full()[0] === l - 1 && /spent/.test(q('#toast').textContent), 'which does the same thing'); undo(); ok(full()[0] === l, 'and undoes'); shut() }
              ok(!on('.page .deeda'), 'an empty attack line has no button'); type('at.0', 'Claws'); type('at.acc0', '5'); type('at.dmg0', '4d10 L'); await wait(30); const a = on('.page .deeda'); ok(a && a.textContent === 'Attack, 1', `attacks have one too (${a && a.textContent})`);
              { const n = q('.page [data-k="at.0"]').getBoundingClientRect(), r = a.getBoundingClientRect(), mid = r.top + r.height / 2; ok(mid > n.top && mid < n.bottom && r.right <= n.left + 1, `it sits in front of the name (${[n.right, r.left, n.top, mid, n.bottom].map(Math.round)})`) }
              for (const s of ['.page .deedp:not([hidden])', '.page .deeda:not([hidden])']) { const b = q(s), r = b.getBoundingClientRect(), u = b.closest('.page').getBoundingClientRect().width / 759, near = [...b.closest('.page').querySelectorAll('svg path[stroke-width="1.2"]')].map(e => e.getBoundingClientRect()).filter(l => l.height < 2 && l.left < r.right && l.right > r.left).map(l => { const y = (l.top + l.bottom) / 2; return y > r.top + r.height / 2 ? y - r.bottom : r.top - y }).sort((x, y) => x - y)[0] / u; ok(near >= 2.5 && ![...b.closest('.page').querySelectorAll('svg path[stroke-width="1.2"]')].some(e => { const l = e.getBoundingClientRect(); return l.height < 2 && l.left < r.right && l.right > r.left && l.top > r.top && l.top < r.bottom + 6 * u }) && getComputedStyle(b).boxShadow === 'none', `the button keeps clear of the lines (${s}: ${near && near.toFixed(1)})`) }
              { const gap = (b, k) => { const n = q(`.page [data-k="${k}"]`).getBoundingClientRect(), r = b.getBoundingClientRect(); return [n.left - r.right, r.width, r.height, (n.top + n.bottom - r.top - r.bottom) / 2].map(v => Math.round(v)) }, p = q('.page .deedp:not([hidden])'), g = [gap(a, 'at.0'), p && gap(p, 'pow.0')]; ok(p && g[0].every((v, i) => Math.abs(v - g[1][i]) <= 1), `powers have the same button in the same place (${JSON.stringify(g)})`); const x = q('.page .ext:not([hidden])').getBoundingClientRect(), m = q('.page [data-k="pow.0.b"]').getBoundingClientRect(); ok(x.left >= m.right - 1 && x.top >= m.top - 1, 'and Extras sit at the end of the notes') }
              if (a) { const see = async e => { e.dispatchEvent(new PointerEvent('pointerover', {bubbles: true, pointerType: 'mouse', buttons: 0})); await wait(600); const s = q('#tip').hidden ? '' : q('#tip').textContent; e.dispatchEvent(new PointerEvent('pointerout', {bubbles: true, pointerType: 'mouse'})); q('#tip').hidden = true; return s }, red = e => getComputedStyle(e).backgroundColor;
                const pb = [...document.querySelectorAll('#points .deed .hitb')].find(b => /Claws/.test(b.getAttribute('aria-label')));
                for (const [w, e] of [['sheet', a], ['panel', pb]]) { ok(e && e.matches('.hitb'), `Attack stands out on the ${w}`); const s = e ? await see(e) : ''; ok(/Rolls 5 dice/.test(s) && /4 dice of lethal damage/.test(s) && /1 quantum point/.test(s) && s.includes('You have ' + full()[0]), `hovering it says what will happen, on the ${w} (${s})`) }
                ok(red(a) === red(pb) && red(a) !== red([...document.querySelectorAll('.page .plus')].find(b => !b.hidden && !b.matches('.hitb'))), 'in its own color') }
              if (a) { const l = full()[0]; a.click(); ok(full()[0] === l - 1 && q('#pop .rolled') && [...document.querySelectorAll('#pop button')].some(b => /^Roll damage/.test(b.textContent)), 'it rolls to hit, then damage'); undo(); shut() }
              { const chip = t => [...document.querySelectorAll('#pop button')].find(b => b.textContent === t), text = () => q('#pop').textContent, pressed = () => [q('#home').getAttribute('aria-pressed'), JSON.parse(localStorage.getItem('aberrant-sheet:home'))].join(); q('#home').click(); await wait(300); ok(pressed() === 'true,true', 'Dice at home turns on in settings and is remembered');
                on('.page .deeda').click(); ok(q('#pop .rolled b').textContent === '5d10' && chip('0') && chip('5') && !chip('6') && /7 or more/.test(text()), `an attack says what to roll (${text()})`);
                chip('3').click(); ok(q('#pop .rolled b').textContent === '3' && chip('Roll damage, 6 dice'), `your result carries on to damage (${text()})`); chip('Change').click(); ok(chip('5'), 'you can change it'); chip('3').click(); chip('Roll damage, 6 dice').click(); ok(q('#pop .rolled b').textContent === '6d10', 'damage says what to roll too'); chip('4').click(); ok(q('#pop .rolled b').textContent === '4' && /lethal/.test(text()), 'and adds it up'); undo(); shut();
                P('Roll initiative').click(); ok(q('#pop .rolled b').textContent === '1d10' && chip('10') && !chip('0'), 'initiative asks what the die showed'); chip('8').click(); ok(+q('#pop .rolled b').textContent === 8 + +q('[data-k="init"]').value, 'and adds your score'); chip('Change').click(); chip('Roll for me').click(); ok(chip('Roll again'), 'the sheet can still roll one for you'); shut();
                q('#d20').click(); ok(q('#pop .home').getAttribute('aria-pressed') === 'true', 'the dice menu has the same switch'); const see = e => [getComputedStyle(e).backgroundColor, getComputedStyle(e.querySelector('svg > .off')).display, e.textContent].join(), lit = [see(q('#home')), see(q('#pop .home'))]; ok(lit.every(s => s === 'rgb(255, 214, 102),none,'), `both are only a symbol, lit while dice are at home (${lit.join(' / ')})`); q('#pop .home').dispatchEvent(new PointerEvent('pointerover', {bubbles: true, pointerType: 'mouse'})); await wait(900); ok(!q('#tip').hidden && /Dice at home/.test(q('#tip').textContent), 'hovering explains it'); q('#pop .home').click(); ok(pressed() === 'false,false', 'and either one changes both'); ok([q('#home'), q('#pop .home')].every(e => /,(inline|block),$/.test(see(e)) && !/255, 214/.test(see(e))), `crossed out while the sheet rolls (${see(q('#pop .home'))})`); shut(); on('.page .deeda').click(); ok(chip('Roll again'), 'off, the sheet rolls again'); undo(); shut() }
              { const p = on('.page .deedp'); ok(p && p.textContent === 'Attack, 1', 'a power with its own attack line attacks'); if (p) { p.click(); ok(q('#pop .rolled'), 'from there as well'); undo(); shut() } }
              const under = k => { const n = q(`.page [data-k="${k}"]`), p = n.closest('.page'), P = p.getBoundingClientRect(), u = P.width / 759, r = n.getBoundingClientRect(), l = [...p.querySelectorAll('svg path[stroke-width="1.2"]')].map(e => e.getBoundingClientRect()).filter(l => l.height < 2 && l.left < r.right - 4 && l.right > r.right - 4 && l.top > r.top + r.height / 2).sort((x, y) => x.top - y.top)[0]; return Math.round((l.left - P.left) / u) }, both = () => [under('pow.0'), under('at.0')], playingAt = both();
              dispatchEvent(new Event('beforeprint')); const printed = both(); dispatchEvent(new Event('afterprint')); await wait(30); ok(playingAt.every((v, i) => Math.abs(v - printed[i] - 49) <= 1) && both().join() === playingAt.join(), `the underline starts after the button, and is whole on paper (${playingAt} / ${printed} / ${both()})`);
              [...document.querySelectorAll('#points [aria-label="Mode"] button')][0].click(); await wait(30); ok(both().join() === printed.join(), `and is whole again without the button (${both()})`); ok(!on('.page .deeda') && !on('.page .deedp'), 'they wait until you are playing'); [...document.querySelectorAll('#points [aria-label="Mode"] button')][1].click(); await wait(30); ok(on('.page .deeda'), 'and come back') }
            type('at.0', 'Test blade'); type('at.acc0', '5'); type('at.dmg0', '4d10 L [2]'); await wait(30); const hit = [...document.querySelectorAll('#points .deed')].find(e => /Test blade/.test(e.textContent)); ok(hit, 'so are attacks'); if (hit) { hit.querySelector('button').click(); ok(+q('#pop .rolled b').textContent === 5, `an attack rolls its accuracy (${q('#pop .rolled').textContent})`); [...document.querySelectorAll('#pop button')].find(b => /^Roll damage/.test(b.textContent)).click(); ok(+q('#pop .rolled b').textContent === 10 && /8 dice/.test(q('#pop').textContent) && /soak/.test(q('#pop').textContent), `then damage, with a die for each extra success (${q('#pop').textContent})`); shut() }
            P('Take damage').click(); chip('Lethal').click(); chip('4').click(); [...document.querySelectorAll('#points .deed')].find(e => /Test blade/.test(e.textContent)).querySelector('button').click(); ok(+q('#pop .rolled b').textContent === 3, `being Wounded takes 2 dice off (${q('#pop').textContent})`); shut(); P('Heal').click(); chip('Everything').click(); Math.random = real;
            for (const k of ['at.0', 'at.acc0', 'at.dmg0']) type(k, ''); while (full()[0] < max) P('Regain 1 Quantum').click(); while (V()['will.s']) P('Regain 1 Willpower').click();
          }
        }
        { // the history
          const H = () => JSON.parse(localStorage.getItem('aberrant-sheet:last')).hist || [], line = x => x.filter(y => y !== undefined && y !== '').join('|'), last = () => H().length ? H().at(-1).l.map(line).join(' ; ') : '', put = (k, v) => { const e = q(`.page [data-k="${k}"]`); e.focus(); e.value = v; e.dispatchEvent(new Event('input', {bubbles: true})); document.activeElement.blur() }, P = t => [...document.querySelectorAll('#points button')].find(b => b.textContent === t || b.getAttribute('aria-label') === t), chip = t => [...document.querySelectorAll('#pop button')].find(b => b.textContent === t), rows = () => [...document.querySelectorAll('#pop .jot')], open = () => { shut(); q('#history').click() }, note = () => q('#pop .note') ? q('#pop .note').textContent : '', flatV = () => JSON.stringify(Object.entries(V()).filter(([k, v]) => v !== '' && v !== 0 && k !== 'buys').sort((a, b) => a[0] < b[0] ? -1 : 1)), left = () => +q('#points .big').firstChild.value;
          ok(![...document.querySelectorAll('#points h2')].some(e => e.textContent === 'History'), 'the XP window has no list of its own');
          const start = flatV(), xp0 = left(), series = q('.page [data-k="series"]').value, n0 = H().length;
          { const e = q('.page [data-k="series"]'); e.focus(); for (const v of ['A', 'Ab', 'Abc']) { e.value = v; e.dispatchEvent(new Event('input', {bubbles: true})) } document.activeElement.blur() } ok(H().length === n0 + 1 && /^Series/.test(last()) && /Abc$/.test(last()), `typing is one entry (${last()})`);
          P('Spend 1 Quantum').click(); ok(/^Quantum spent\|0\|1$/.test(last()), `spending is recorded (${last()})`);
          P('Take damage').click(); chip('Lethal').click(); chip('1').click(); ok(/^Bruised.*lethal$/.test(last()), `so is damage (${last()})`);
          { const i = q('#points .big input'); i.focus(); i.value = xp0 + 7; i.dispatchEvent(new Event('change', {bubbles: true})); ok(left() === xp0 + 7 && /^XP earned\|\d+\|\d+$/.test(last()), `XP can be typed in (${left()}, ${last()})`); q('#points .big input').value = 'x'; q('#points .big input').dispatchEvent(new Event('change', {bubbles: true})); ok(left() === xp0 + 7, 'but only as a number') }
          { const real = window.confirm; window.confirm = () => true; [...document.querySelectorAll('.page .plus')].find(b => b.textContent === '+ Attack').click(); const ks = [...document.querySelectorAll('.page [data-k]')].map(e => e.dataset.k).filter(k => /^at\.\d+$/.test(k)); put(ks.at(-1), 'Old spear'); [...document.querySelectorAll('.page .rm')].filter(b => /^Remove Attack/.test(b.getAttribute('aria-label'))).at(-1).click(); window.confirm = real; ok(/^Removed attack\|Old spear$/.test(last()), `removing a line says what went (${last()})`);
            open(); ok(/Old spear/.test(rows()[0].textContent) && /Today/.test(q('#pop').textContent) && /\d:\d\d/.test(rows()[0].querySelector('time').textContent) && /\d{4}/.test(rows()[0].querySelector('time').textContent), `newest first, each with its date and time (${rows()[0].textContent})`);
            ok(document.querySelectorAll('#pop .back').length === 1 && !q('#pop .jot .back'), 'there is one Undo, for the newest change') }
          { const key = (k, o = {}) => (document.activeElement || document.body).dispatchEvent(new KeyboardEvent('keydown', {key: k, ctrlKey: true, bubbles: true, cancelable: true, ...o})), n = H().length, end = flatV(), spear = () => Object.values(V()).includes('Old spear');
            q('#pop .back').click(); ok(spear() && H().length === n - 1 && !/Removed/.test(last()) && q('#pop .jot'), `Undo takes back the newest change and drops it from the list (${last()})`); ok(/Redo/.test(q('#pop .redo').textContent) && !q('#pop .redo').disabled, 'then Redo is offered'); q('#pop .redo').click(); ok(!spear() && H().length === n && flatV() === end, 'Redo puts both back'); shut(); document.activeElement.blur();
            const steps = H().length - n0; for (let i = 0; i < steps; i++) key('z'); ok(flatV() === start && H().length === n0 && left() === xp0, `Ctrl+Z walks all the way back (${steps} steps, ${H().length - n0} left, ${flatV() === start})`); ok(q('.page [data-k="series"]').value === series, 'on the page too');
            for (let i = 0; i < steps; i++) i % 2 ? key('y') : key('Z', {shiftKey: true}); ok(flatV() === end && H().length === n, 'Ctrl+Y and Ctrl+Shift+Z walk forward again');
            { const e = q('.page [data-k="series"]'); e.focus(); e.value = 'Typed'; e.dispatchEvent(new Event('input', {bubbles: true})); key('z'); ok(V().series === 'Abc' && q('.page [data-k="series"]').value === 'Abc' && document.activeElement.dataset.k === 'series', `it works while the cursor is in a box (${V().series})`); key('y'); ok(V().series === 'Typed', 'redo as well'); key('z'); document.activeElement.blur() }
            { P('Spend 1 Quantum').click(); const m = H().length; q('#toast button').click(); ok(H().length === m - 1 && V()['pool.s'] === 1, 'the Undo in a message is the same undo') }
            { const off = s => q(s).getAttribute('aria-disabled') === 'true', m = H().length; await wait(20); ok(!off('#tundo') && !off('#tredo') && q('#tredo').getBoundingClientRect().right <= q('#gear').getBoundingClientRect().left, 'Undo and Redo are in the top bar, left of the ...'); q('#tredo').click(); await wait(20); ok(H().length === m + 1 && off('#tredo'), 'Redo there works, and fades with nothing left'); q('#tundo').click(); ok(H().length === m, 'so does Undo') }
            { const had = q('.page [data-k="nova"]').value; put('nova', 'The Curio'); ok(q('#pts .nm').textContent === 'The Curio' && q('#pts .xpb').textContent === `${left()} XP`, `the XP button carries the Nova Name (${q('#pts').textContent})`); key('z'); ok(q('.page [data-k="nova"]').value === had && (had || q('#pts').textContent === `${left()} XP`), 'or only the XP without one') }
            P('Spend 1 Quantum').click(); const m = H().length; key('y'); ok(H().length === m, 'a new change ends the redo line'); key('z');
            open(); { const r = rows().find(e => /Abc/.test(e.textContent)); r.querySelector('.to').click(); ok(V().series === 'Abc' && !V()['pool.s'] && !V()['hp.0.x'] && left() === xp0 && H().length === n0 + 1, `rolling back undoes everything after it (${H().length - n0})`); while (!q('#pop .redo').disabled) q('#pop .redo').click(); ok(V()['pool.s'] === 2, 'and Redo can bring it all back, with what was undone before'); q('#pop .back').click(); ok(flatV() === end, 'step by step') }
            shut(); document.activeElement.blur(); while (H().length > n0) key('z'); ok(flatV() === start, 'and the sheet is back where it began') }
          { const e = q('.page [data-k="series"]'); e.focus(); e.value = series + ' '; e.dispatchEvent(new Event('input', {bubbles: true})); e.blur(); undoTop() }
          ok(H().every(e => e.t && (e.l || []).every(x => x[0] && !/undefined|null|\.d\d|NaN/.test(x[0]))), `every entry has a readable name (${H().flatMap(e => e.l || []).map(x => x[0]).filter(x => !x || /undefined|null|\.d\d|NaN/.test(x))})`); ok(q('.page [data-k="series"]').value === series, 'the page shows it');
        }
        { // sounds, on a pretend speaker that writes down what it is asked to play
          const heard = [], param = () => ({value: 0, setValueAtTime(v) { this.value = v; return this }, linearRampToValueAtTime() { return this }, exponentialRampToValueAtTime() { return this }, cancelScheduledValues() { return this }, setTargetAtTime(v) { this.top = Math.max(this.top || 0, v); return this }}), node = o => ({connect(x) { return x }, disconnect() {}, start() {}, stop() {}, gain: param(), frequency: param(), Q: param(), ...o});
          const keepA = window.AudioContext; window.AudioContext = class { constructor() { this.currentTime = 0; this.sampleRate = 8000; this.state = 'running'; this.destination = node() } resume() { return Promise.resolve() } createGain() { return node() } createBiquadFilter() { return node() } createBuffer(a, n) { return {getChannelData: () => new Float32Array(n)} } createBufferSource() { heard.push('noise'); return node() } createOscillator() { const n = node(); heard.push(n.frequency); return n } }; Object.defineProperty(navigator, 'userActivation', {value: {hasBeenActive: true}, configurable: true});
          const after = async go => { await wait(80); heard.length = 0; go(); await wait(80); return heard.map(x => x === 'noise' ? x : Math.round(x.value)).join() }, P = t => [...document.querySelectorAll('#points button')].find(b => b.textContent === t || b.getAttribute('aria-label') === t), chip = t => [...document.querySelectorAll('#pop button')].find(b => b.textContent === t), key = k => document.body.dispatchEvent(new KeyboardEvent('keydown', {key: k, ctrlKey: true, bubbles: true, cancelable: true}));
          const s = {}; document.activeElement.blur(); s.spend = await after(() => P('Spend 1 Quantum').click()); s.undo = await after(() => key('z')); s.redo = await after(() => key('y')); s.back = await after(() => P('Regain 1 Quantum').click()); s.open = await after(() => P('Take damage').click()); s.hurt = await after(() => chip('2').click()); P('Heal').click(); s.some = await after(() => (chip('1 bashing') || chip('1 lethal')).click()); P('Heal').click(); s.heal = await after(() => chip('Everything').click());
          { const i = q('#points .award input'); i.value = 1; s.earn = await after(() => q('#points .award button').click()); } s.dice = await after(() => P('Roll initiative').click()); s.close = await after(() => q('#pop .x').click()); s.tab = await after(() => [...document.querySelectorAll('#points [aria-label="Mode"] button')][1].click());
          ok(Object.values(s).every(Boolean), `everything makes a sound (${JSON.stringify(s)})`); ok(new Set(Object.values(s)).size === Object.keys(s).length, `each its own (${JSON.stringify(s)})`);
          { const put = (k, v) => { const e = q(`.page [data-k="${k}"]`); e.focus(); e.value = v; e.dispatchEvent(new Event('input', {bubbles: true})); e.blur() }, rand = Math.random, look = () => ['at.0', 'at.acc0', 'at.dmg0', 'at.1'].map(k => { const e = q(`.page [data-k="${k}"]`); return e ? e.value : '-' }).join('|'), before = look(); put('at.0', 'Claws'); put('at.acc0', '3'); put('at.dmg0', '4d10 L'); await wait(60); Math.random = () => .75;
            const roll = () => [...document.querySelectorAll('#pop button')].find(b => /^Roll damage/.test(b.textContent)), hit = s => /\b170\b/.test(s) && /noise/.test(s), swing = (put('at.0', 'Bat'), await wait(60), await after(() => q('.page .deeda').click())); q('#pop .x').click(); put('at.0', 'Revolver'); put('at.rng0', '30'); const bang = await after(() => q('.page .deeda').click()); ok(/,196,/.test(swing) && /,150,/.test(bang) && swing !== bang, `attacking swings, or bangs with a gun (${swing} / ${bang})`); await wait(60); const a = await after(() => roll().click()); ok(hit(a), `rolling damage lands with a thud (${a})`); q('#pop .x').click();
            q('#home').click(); q('.page .deeda').click(); chip('2').click(); await wait(60); roll().click(); const b = await after(() => chip('3').click()); ok(hit(b), `with your own dice too (${b})`); q('#pop .x').click(); q('#home').click(); Math.random = rand; for (let i = 0; i < 30 && (look() !== before || q('.page [data-k="at.rng0"]').value); i++) { document.activeElement.blur(); key('z'); await wait(20) } ok(look() === before, `undo puts the sheet back (${look()})`); ok(/523.*659.*784.*1047/.test(s.heal), `healing chimes upward (${s.heal})`); ok(s.some && !/523.*659.*784/.test(s.some), `but not while some damage is left (${s.some})`) }
          { // powers whose damage is counted from successes, and the sound each kind makes
            const rand = Math.random, set = (k, v) => { const e = q(`.page [data-k="${k}"]`); e.focus(); e.value = v; e.dispatchEvent(new Event('input', {bubbles: true})); e.dispatchEvent(new Event('change', {bubbles: true})); e.blur() }, text = () => q('#pop').innerText.replace(/\s+/g, ' '), was = q('.page [data-k="pow.0"]').value, seen = {}, past = () => JSON.parse(localStorage.getItem('aberrant-sheet:last')).hist.length, h0 = (document.activeElement.blur(), await wait(500), past());
            const use = async name => { set('pow.0', name); await wait(60); const b = q('.page .deedp:not([hidden])'); if (!b) return ''; const word = b.textContent, s = await after(() => b.click()); seen[name] = s.replace(/\bnoise\b,?/g, ''); return word }, shut = () => { if (q('#pop')) q('#pop .x').click(); key('z') };
            Math.random = () => .75; const mode = n => [...document.querySelectorAll('#points [aria-label="Mode"] button')][n].click(); set('pow.0', 'Quantum Bolt'); mode(0); await wait(60); q('#p1 [data-k="pow.d0"]').querySelectorAll('.hit')[1].dispatchEvent(new MouseEvent('click', {bubbles: true})); mode(1); await wait(60); try {
            const w = await use('Mental Blast'), hits = parseInt(q('#pop .rolled b').textContent); ok(/^Attack/.test(w) && +q('#pop .dealt b').textContent === hits && /bashing/.test(text()), `Mental Blast works out its damage (${w}: ${text()})`);
            [...document.querySelectorAll('#pop .dealt button')].find(b => b.textContent === '+').click(); ok(+q('#pop .dealt b').textContent === hits - 1, `less what the target resists (${text()})`); shut();
            q('#home').click(); await use('Mental Blast'); ok(!q('#pop .dealt'), 'with your own dice it asks first'); chip('1').click(); ok(q('#pop .dealt b').textContent === '1', `then works it out (${text()})`); shut(); q('#home').click();
            await use('Stun Attack'); { const h = parseInt(q('#pop .rolled b').textContent); ok(+q('#pop .dealt b').textContent > h && /stun/.test(text()), `Stun Attack adds your Quantum (${text()})`) } shut();
            await use('Disintegration'); ok(/aggravated/.test(text()) && +q('#pop .dealt b').textContent > parseInt(q('#pop .rolled b').textContent), `so does Disintegration (${text()})`); shut();
            await use('Quantum Bolt'); ok(/bashing/.test(text()) && /lethal/.test(text()), `Quantum Bolt asks which kind (${text()})`); shut();
            for (const x of ['Force Field', 'Claws', 'Teleport', 'Healing', 'Flight', 'Shapeshift', 'Bioluminescence', 'Quantum Leech', 'Elemental Mastery']) { const w = await use(x); if (x === 'Force Field') ok(/^Use/.test(w), 'other powers still say Use'); shut() }
            const heardBy = Object.entries(seen).filter(([, s]) => s); ok(heardBy.length >= 9 && new Set(heardBy.map(([, s]) => s)).size === heardBy.length, `each kind of power has its own sound (${JSON.stringify(seen)})`);
            } catch (e) { ok(false, `power checks: ${e.stack.slice(0, 300)} (${q('#toast').textContent}; ${q('.page .deedp').textContent})`) } Math.random = rand; if (q('#pop')) q('#pop .x').click(); document.activeElement.blur(); await wait(500); for (let i = past() - h0; i > 0; i--) key('z'); await wait(500); ok(past() === h0 && q('.page [data-k="pow.0"]').value === was, `undo clears it all away (${past()}, ${h0})`) }
          ok(!(await after(() => { const e = q('.page [data-k="series"]'); e.focus(); e.value += 'x'; e.dispatchEvent(new Event('input', {bubbles: true})) })), 'typing is quiet'); key('z'); document.activeElement.blur();
          { const till = s => /2093/.test(s) && /3136/.test(s) && /noise/.test(s), head = q('#points .storehead'), was = head.getAttribute('aria-expanded'), i = q('#points .award input'); i.value = 5; q('#points .award button').click(); if (was !== 'true') q('#points .storehead').click();
            [...document.querySelectorAll('#points .shoprow button')].find(b => b.getAttribute('aria-label') === 'Buy Quantum Pool').click(); const xs = await after(() => [...document.querySelectorAll('#pop button')].find(b => /^Buy for/.test(b.textContent)).click()); ok(till(xs), `the XP shop goes cha-ching (${xs})`); key('z'); key('z'); if (was !== 'true') q('#points .storehead').click(); if (q('#pop')) q('#pop .x').click();
            [...document.querySelectorAll('.page button')].find(b => b.textContent === '+ Buy items').click(); const is = await after(() => q('#pop [aria-label^="Buy "],#pop [aria-label^="Add anyway"]').click()); ok(till(is), `and so does the item shop (${is})`); key('z'); if (q('#pop')) q('#pop .x').click(); key('z'); document.activeElement.blur() }
          { const real = Math.random, luck = v => { Math.random = () => v }, press = t => [...document.querySelectorAll('#pop .chips button')].find(b => b.textContent === t).click(), own = t => { const i = q('#pop .own input'); i.value = t; q('#pop .own').requestSubmit() }, got = {}; q('#d20').click();
            for (const s of [6, 10, 20]) { luck(.9999); got[s] = await after(() => press('D' + s)); ok(q('#pop .rolled').matches('.ace' + s) && q('#pop .cheer').textContent === `Perfect ${s}!`, `a perfect ${s} is celebrated (${q('#pop .rolled').textContent})`); await wait(400); ok(matchMedia('(prefers-reduced-motion: reduce)').matches || document.querySelectorAll('#sparks i').length > 9, `with sparks for a ${s}`) }
            for (const s of [6, 20]) { luck(0); got['1 on ' + s] = await after(() => press('D' + s)); ok(q('#pop .rolled').matches('.flop') && !q('#pop .ace') && q('#pop .cheer').textContent === 'Natural 1!', `a 1 on a d${s} is gloomy (${q('#pop .rolled').textContent})`); await wait(400); ok(matchMedia('(prefers-reduced-motion: reduce)').matches || document.querySelectorAll('#sparks s').length > 9, 'with a rain cloud') }
            luck(.5); const plain = await after(() => press('D20')); ok(!q('#pop .flop') && !q('#pop .ace') && !q('#pop .cheer') && new Set([plain, ...Object.values(got)]).size === 6, `each has its own sound and an ordinary roll has neither (${JSON.stringify(got)})`);
            { let i = 0; Math.random = () => i++ ? 0 : .9999 } const some = await after(() => own('3d10')); ok(!q('#pop .ace') && [...document.querySelectorAll('#pop .tray .top')].map(e => e.textContent).join() === '10' && document.querySelectorAll('#pop .tray .low').length === 2 && getComputedStyle(q('#pop .tray .top')).boxShadow !== 'none' && some !== plain, `one 10 among several glints (${q('#pop .rolled').innerHTML})`);
            luck(.9999); own('2d20'); ok(q('#pop .cheer').textContent === 'All 20s!', 'all of them is perfect'); own('1d8'); ok(!q('#pop .cheer'), 'other dice are not'); luck(0); own('3d10'); ok(q('#pop .cheer').textContent === 'All 1s!' && q('#pop .tray .low'), 'nor is a handful of 1s'); luck(.9999); q('#pop .x').click();
            P('Roll initiative').click(); ok(q('#pop .ace10'), 'rolls from the tracker celebrate too'); q('#pop .x').click(); Math.random = real; await wait(2600); ok(!q('#sparks'), 'the sparks clear themselves away') }
          { const pg = q('#p1'), r = pg.getBoundingClientRect(), at = (t, x, y, el = pg) => el.dispatchEvent(new PointerEvent(t, {bubbles: true, cancelable: true, pointerId: 1, isPrimary: true, button: t === 'pointermove' ? -1 : 0, clientX: r.left + x, clientY: r.top + y}));
            q('#dock [data-t=draw]').click(); let during = ''; const all = await after(() => { at('pointerdown', 100, 100); for (let i = 1; i < 8; i++) at('pointermove', 100 + i * 9, 100 + i * 4); during = heard.join(); at('pointerup', 172, 132) });
            ok(during === 'noise' && all === 'noise', `the pencil scratches while it draws, and that is all (${during} / ${all})`);
            const rubbed = s => s === 'noise,noise,noise'; q('#dock [data-t=erase]').click(); const miss = await after(() => { at('pointerdown', 400, 300); at('pointermove', 440, 300); at('pointerup', 440, 300) }), gone = await after(() => { at('pointerdown', 130, 60); at('pointermove', 130, 180); at('pointerup', 130, 180) }); await wait(300); ok(rubbed(gone) && !miss, `rubbing out a drawing sounds like an eraser, and missing is quiet (${gone} / ${miss})`); key('z'); q('#dock [data-t=select]').click(); key('z') }
          for (const s of ['#vboard', '#views button:last-child', '#views button']) { const h = await after(() => q(s).click()); ok(/^noise(,noise){3,}$/.test(h), `switching views ruffles a page (${s}: ${h})`) }
          { const v = q('#vol'), was = v.value, set = async n => after(() => { v.value = n; v.dispatchEvent(new Event('input', {bubbles: true})); v.dispatchEvent(new Event('change', {bubbles: true})) }); ok(was === '50' && getComputedStyle(v).opacity === '1', 'a volume slider sits by the speaker'); ok(await set(80), 'moving it plays the new level'); ok(JSON.parse(localStorage.getItem('aberrant-sheet:volume')) === 80, 'and it is remembered'); ok(getComputedStyle(v).appearance === 'none' && v.style.getPropertyValue('--v') === '0.8', 'its track fills up to the handle'); await set(was) }
          q('#sound').click(); ok(q('#sound').getAttribute('aria-pressed') === 'false' && !(await after(() => P('Spend 1 Quantum').click())), 'sounds can be turned off'); await wait(300); ok(getComputedStyle(q('#sound')).backgroundColor === 'rgb(196, 40, 31)' && /10px/.test(getComputedStyle(q('#sound')).boxShadow), 'and the button glows red while they are'); ok(getComputedStyle(q('#vol')).visibility === 'hidden', 'and the slider is put away'); ok(JSON.parse(localStorage.getItem('aberrant-sheet:sound')) === false, 'and stay off'); key('z'); ok(await after(() => q('#sound').click()), 'turning them on plays one'); window.AudioContext = keepA; delete navigator.userActivation;
          const e = q('.page [data-k="series"]'); while (/x$/.test(e.value)) { e.value = e.value.slice(0, -1); e.dispatchEvent(new Event('input', {bubbles: true})) } { const i = q('#points .big input'); i.value = +i.value - 1; i.dispatchEvent(new Event('change', {bubbles: true})) }
        }
        { // the XP shop in the panel
          const head = [...document.querySelectorAll('#points h2')].map(h => h.textContent); ok(head.includes('XP Shop') && !head.includes('Extras') && !head.includes('Taint') && !/Taint is/.test(panel()), `the panel has a shop, not Extras and Taint (${head})`);
          const line = n => [...document.querySelectorAll('#points .shoprow')].find(e => e.dataset.n === n), go = n => line(n) && line(n).querySelector('button').click(), good = n => [...document.querySelectorAll('#pop .good')].find(e => e.querySelector('b').textContent === n);
          const what = ['Quantum Pool', 'Initiative', 'Willpower', 'Quantum', 'Attribute', 'Ability', 'Specialty', 'Background', 'Mega-Attribute', 'Enhancement', 'Quantum power', 'Power Extra'], gone = what.filter(n => !line(n)); ok(!gone.length, `everything XP buys is there (${gone})`);
          if (!gone.length) {
            const xp = () => +q('#points .big').firstChild.value, n0 = xp(), v0 = V();
            const shut2 = () => document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true}));
            { const tint = e => { const [r, g, b] = getComputedStyle(e).color.match(/[\d.]+/g).map(Number); return g > r && g > b ? 'green' : r > g && r > b ? 'red' : 'gray' }, cost = n => line(n).querySelector('.price');
              ok(cost('Quantum Pool').textContent === '3 XP' && tint(cost('Quantum Pool')) === 'green' && tint(cost('Attribute')) === 'green' && /^from \d+ XP$/.test(cost('Attribute').textContent), `prices are green (${cost('Quantum Pool').textContent}, ${cost('Attribute').textContent})`);
              ok([...document.querySelectorAll('#points .shoprow')].every(e => e.querySelector('svg')), 'everything has a picture'); go('Quantum power'); ok(tint(q('#pop .good .price')) === 'green' && /XP/.test(q('#pop .purse').textContent), 'and so are the lists, which show your XP'); shut();
              const i = q('#points .award input'); i.value = 1; const n = q('#points .big').firstChild.value; ok(n === String(xp()), `the wallet shows what you have (${n})`); i.value = '' }
            { const b = () => q('#points .storehead'), shelves = () => q('#points .shelves'), tall = () => shelves().getBoundingClientRect().height; ok(b(), 'the shop is a dropdown');
              if (b()) { ok(b().getAttribute('aria-expanded') === 'false' && tall() < 1 && shelves().inert, `closed at first (${tall()})`); b().click(); await wait(50); ok(b().getAttribute('aria-expanded') === 'true' && tall() > 400 && !shelves().inert, `a click opens it (${tall()})`) } }
            go('Quantum Pool'); buy('Buy for 3 XP').click(); ok(!q('#points .storehead') || q('#points .storehead').getAttribute('aria-expanded') === 'true', 'it stays open while you buy'); ok(V()['pool.b'] === (v0['pool.b'] || 0) + 1 && xp() === n0 - 3, `a pool point costs 3 (${xp()} from ${n0})`);
            { const i = +q('[data-k="init"]').value; go('Initiative'); ok(buy(`Buy for ${i} XP`), `Initiative costs its rating (${q('#pop').textContent})`); buy('Buy for').click(); ok(+q('[data-k="init"]').value === i + 1, 'and goes up by 1') }
            { const r = getComputedStyle(line('Attribute').querySelector('button')).borderRadius; ok(r === getComputedStyle(q('#points .award button')).borderRadius, `shop buttons are shaped like the others (${r})`) }
            go('Ability'); { const bg = n => getComputedStyle(good(n).querySelector('button')).backgroundColor, lum = c => { const [r, g, b] = c.match(/[\d.]+/g).map(v => (v /= 255) <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4); return .2126 * r + .7152 * g + .0722 * b }, clear = n => { const s = getComputedStyle(good(n).querySelector('button')), [a, b] = [lum(s.color), lum(s.backgroundColor)]; return (Math.max(a, b) + .05) / (Math.min(a, b) + .05) };
              for (const m of ['light', 'dark']) { ok(bg('Brawl') !== bg('Gambling') && clear('Brawl') > 4.5 && clear('Gambling') > 4.5, `Raise and Add have their own readable colors (${m}: ${clear('Brawl').toFixed(1)}, ${clear('Gambling').toFixed(1)})`); document.documentElement.classList.toggle('dark') } } shut();
            go('Attribute'); ok(good('Strength') && document.querySelectorAll('#pop .good').length === 9, 'you choose which attribute'); { const s = V()['a.Strength'] || 1; good('Strength').querySelector('button').click(); ok(buy(`Buy for ${s * 4} XP`), `at its own price (${q('#pop').textContent})`); buy('Buy for').click(); ok(V()['a.Strength'] === s + 1, 'and it goes up') }
            go('Ability'); ok(good('Brawl') && good('Gambling'), 'abilities can be raised or added'); shut(); ok(!q('#pop'), 'and closed');
            go('Background'); good('Allies').querySelector('button').click(); ok(buy('Buy for 2 XP') && /Allies/.test(q('#pop').textContent), 'a new background is bought with its first dot'); const lines = () => Object.keys(V()).filter(k => /^bg\.\d+$/.test(k) && V()[k]).length, had = lines(); shut2(); ok(lines() === had - 1 && !Object.values(V()).includes('Allies'), 'backing out leaves nothing behind'); ok(!/Allies/.test(JSON.stringify(JSON.parse(localStorage.getItem('aberrant-sheet:last')).hist.slice(-2))), 'not even in the history');
            go('Background'); good('Allies').querySelector('button').click(); buy('Buy for 2 XP').click(); { const k = Object.keys(V()).find(k => V()[k] === 'Allies'); ok(k && V()[k.replace('.', '.d')] === 1, 'buying keeps it') }
            go('Specialty'); ok(good('Brawl'), 'a specialty asks for its ability'); shut(); go('Quantum power'); ok(good('Warp') || good('Flight'), 'powers are listed'); shut();
            const was = xp(); undoTop(); ok(xp() === was + 2, `and Undo gives the XP back (${was}, ${xp()})`); const said = []; for (let i = 0; i < 9 && xp() < n0; i++) said.push(undoTop()); { const gone = v => JSON.stringify(Object.entries(v).filter(([k, x]) => x && k !== 'buys' && String(x) !== '0').sort((a, b) => a[0] < b[0] ? -1 : 1)); const w = JSON.parse(gone(v0)), z = JSON.parse(gone(V())); ok(gone(v0) === gone(V()), `undoing every purchase leaves nothing behind (before ${JSON.stringify(w.filter(x => !z.some(y => '' + y === '' + x)))}, after ${JSON.stringify(z.filter(x => !w.some(y => '' + y === '' + x)))}, xp ${n0} to ${xp()}, ${said.join(' / ')})`) } { const k = Object.keys(V()).find(k => V()[k] === 'Allies'); if (k) type(k, '') }
          }
        }
        ex().click(); chip('+ Area').click(); buy('Buy for 9').click(); shut(); [...q('#points [aria-label="Mode"]').children][0].click();
        ok(nova() === '3 of 30', `experience is not charged to nova points as well (${nova()})`);
        ex().click(); chip('Area ×').click(); shut(); q('#points [aria-label="Taint dots when nova points run out"]').children[1].click(); dots('pow.d0', 0); type('pow.0', ''); ok(ex().hidden, 'the button goes with the power');
        document.querySelectorAll('#p1 .sm.rm').forEach(b => { if (/Quantum power 2/.test(b.getAttribute('aria-label'))) b.click() });
      }
      type('pow.0', 'Flight'); dots('pow.d0', 1); ok(nova() === '3 of 30', `Flight is priced as level 2 from its name (${nova()})`);
      ok(!/Choose a level/.test(panel()) && !q('#points [aria-label^="Level of power"]'), 'a listed power is not asked about, and offers no level to change');
      type('pow.0', 'Warp'); ok(nova() === '5 of 30' && picked(1) === null, `renaming it changes the level (${nova()})`);
      adv().querySelector('summary').click(); await wait(20); ok(adv().open, 'Advanced opens');
      type('pow.0', 'Flight'); ok(nova() === '3 of 30' && adv().open, 'a different listed power has its own level, and Advanced stays open');
      type('pow.0', 'Glow Hands'); const own = q('#points [aria-label="Level of power 1"]');
      ok(/Choose a level for Glow Hands/.test(panel()) && own && !own.closest('details'), 'a made-up power still asks, outside Advanced'); own.children[2].click(); ok(nova() === '5 of 30' && picked(1) === '3', `and takes the level you choose (${nova()})`);
      type('pow.0', 'Flight'); ok(nova() === '3 of 30' && !q('#points [aria-label^="Level of power"]'), 'which is dropped once it is a listed power');
      [...document.querySelectorAll('.plus')].find(b => b.textContent === '+ Power').click(); type('pow.0', 'Flight'); dots('pow.d0', 5); type('pow.1', 'Warp'); dots('pow.d1', 3); ok(nova() === '30 of 30' && !Object.keys(V()).some(k => /^tn/.test(k) && V()[k]), 'nothing is tainted while it fits');
      dots('pow.d1', 5); ok(nova() === '30 of 30' && V()['tn.pow.d1'] === 5 && !V()['tn.pow.d0'], `the fewest dots are tainted to fit (${nova()}, ${JSON.stringify(V())})`);
      const note = q('#points .auto'); ok(note && !note.closest('details') && /5 dots/.test(note.textContent) && /Warp/.test(note.textContent), `the panel says so (${note && note.textContent})`);
      ok(![...document.querySelectorAll('#points h2')].some(h => h.textContent === 'Taint') && !/Taint is/.test(panel()), 'without a Taint section');
      dots('pow.d1', 3); ok(!V()['tn.pow.d1'] && !q('#points .auto'), 'the taint goes away when it is not needed');
      press('More Flight'); dots('pow.d1', 5); ok(V()['tn.pow.d0'] === 1 && !V()['tn.pow.d1'] && V()['pow.d1'] === 3 && !/over by/.test(panel()), 'after a change by hand, tainted dots are left alone, and dots stop at the limit');
      [...document.querySelectorAll('#points button')].find(b => b.textContent === 'Choose for me').click(); dots('pow.d1', 5); ok(nova() === '30 of 30' && V()['tn.pow.d1'] === 5, 'Choose for me goes back to automatic');
      dots('pow.d1', 3); {   // full: 30 of 30, with bonus points still free
        const red = () => [...document.querySelectorAll('#points .meter.stop')].map(m => m.querySelector('.row>span').firstChild.textContent).join(), bonus = () => [...document.querySelectorAll('#points .meter')].find(m => m.textContent.startsWith('Bonus')).querySelector('b').textContent;
        const tainted = () => Object.keys(V()).some(k => /^tn/.test(k) && V()[k]); let was = 0;
        dots('will', 10); ok(bonus() === '14 of 15' && V().will === 10 && !red(), `bonus points pay first (${bonus()}, ${V().will})`);
        ok(nova() === '30 of 30' && !tainted(), 'and nova points are full');
        dots('Strength.0.d', 5); ok(nova() === '30 of 30' && !tainted() && (V()['Strength.0.d'] || 0) === 3, `an ability stops at its free dots instead of tainting a power (${nova()}, ${V()['Strength.0.d']})`);
        ok(red() === 'Bonus points,Nova points' && /another ability dot/.test(q('#points .stop').parentNode.textContent) && q('#pts').matches('.stop'), `what stopped you turns red (${red()})`);
        press('More Extra Quantum Pool'); ok(!V()['pool.b'] && red() === 'Nova points', `Quantum Pool stops too (${red()})`);
        dots('Strength.0.d', 2); ok(!red() && !q('#pts').matches('.stop'), 'the red goes once you change something else');
        dots('pow.d1', 5); ok(V()['pow.d1'] === 5 && tainted(), 'powers can still be tainted to fit'); dots('will', 3); dots('Strength.0.d', 0);
      }
      dots('pow.d0', 0); dots('pow.d1', 0); type('pow.0', ''); type('pow.1', ''); adv().querySelector('summary').click(); await wait(20); ok(!adv().open, 'Advanced closes');
    }
    q('#pts').click(); await wait(50);

    // ---- Equip sits at the end of the item's name ----
    { const f = l => q(`#p3 [aria-label="${l}"]`), box = l => f(l).getBoundingClientRect(), put = (l, t) => { f(l).value = t; f(l).dispatchEvent(new Event('input', {bubbles: true})) };
      put('Inventory 1 item', 'Grandfather\'s Old Cavalry Sabre'); const wide = box('Inventory 1 item').width;
      ok(f('Equip Inventory 1').hidden, 'no Equip button without damage');
      put('Inventory 1 damage', '5L'); const e = box('Equip Inventory 1'), n = box('Inventory 1 item'), y = box('Inventory 1 quantity');
      ok(!f('Equip Inventory 1').hidden && e.left >= n.right - 1 && e.right <= y.left && Math.abs((e.top + e.bottom) / 2 - (n.top + n.bottom) / 2) < 4, `Equip is at the end of the name (${n.right}, ${e.left}-${e.right}, ${y.left})`); { const b = f('Equip Inventory 1'), icon = x => x.querySelector('svg path') && !x.textContent && x.getBoundingClientRect().width < 30; ok(icon(b) && getComputedStyle(b).display === 'grid' && /v/.test(b.querySelector('path').getAttribute('d')), 'as a small +'); ok(getComputedStyle(b.querySelector('path')).stroke === getComputedStyle(b).color, 'in the same color as the other small buttons'); ok([...document.querySelectorAll('.uneq')].every(x => x.querySelector('svg path') && !/v/.test(x.querySelector('path').getAttribute('d')) && !x.textContent) && /inventory/i.test(await hover('[aria-label="Equip Inventory 1"]') + q('#tip').textContent), 'Unequip is a -, and hovering still says what they do'); q('#tip').hidden = true }
      ok(f('Inventory 1 item').scrollWidth <= f('Inventory 1 item').clientWidth + 1, 'a long name shrinks to stay clear of it');
      put('Inventory 1 damage', ''); ok(Math.abs(box('Inventory 1 item').width - wide) < 1, 'the name gets its space back'); put('Inventory 1 damage', '5L'); { const i = f('Inventory 1 item'), x = box('Inventory 1 item').right; i.focus(); i.blur(); ok(Math.abs(box('Inventory 1 item').right - x) < .5, 'and stays clear of the + after you click into it'); f('Equip Inventory 1').click(); if (q('#pop')) q('#pop button:not(.x)').click(); const u = q('.uneq:not([hidden])'); ok(u, 'equipping shows a -'); if (u) { const b = u.getBoundingClientRect(), a = q(`.page [data-k="at.${/\d+/.exec(u.getAttribute('aria-label'))[0] - 1}"]`).getBoundingClientRect(); ok(b.left >= a.right - 1 && Math.abs((b.top + b.bottom) / 2 - (a.top + a.bottom) / 2) < 5, `at the end of the weapon (${[a.right, b.left].map(Math.round)})`); u.click() } } put('Inventory 1 damage', '');
      put('Inventory 1 item', '') }

    // ---- a finalized character ----
    const named = (key, text) => { const f = q(`[data-k=${key}]`); f.value = text; f.dispatchEvent(new Event('input', {bubbles: true})); f.dispatchEvent(new Event('change', {bubbles: true})) };
    const button = (where, text) => [...document.querySelectorAll(where + ' button')].find(b => b.textContent === text), title = () => [...q('#points .done').querySelectorAll('h2,small')].map(e => e.textContent).join('|');
    q('#pts').click(); button('#points', 'Finalize character').click(); button('#pop', 'Finalize').click();
    ok(title() === 'Unnamed character', `no names yet (${title()})`);
    named('birth', 'Mara Quill'); ok(title() === 'Mara Quill', 'one name is the title on its own');
    named('nova', 'Vega'); ok(title() === 'Vega|Mara Quill', 'Nova name is the title and Birth name the subtitle');
    { const go = async () => { q('#gear').click(); q('#fold').getAnimations({subtree: true}).forEach(a => a.finish()); await wait(20) }, on = s => shown(s) && getComputedStyle(q(s)).visibility === 'visible' && q(s).getBoundingClientRect().right <= q('#extra').getBoundingClientRect().right + 1; await go(); ok(!on('#new') && on('#redit') && q('#redit').getBoundingClientRect().width >= 34, 'a finalized character gets the Edit symbol as well'); await go() }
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
      const meter = n => [...document.querySelectorAll('#points .meter')].find(m => m.textContent.startsWith(n)), hit = (k, n) => q(`[data-k="${k}"]`).querySelectorAll('.hit')[+q(`[data-k="${k}"]`).getAttribute('aria-valuenow') > n ? n : n - 1].dispatchEvent(new MouseEvent('click', {bubbles: true}));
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
    q('#gear').click(); ok(moves('#fold'), 'the folder slides');
    { q('#pts').click(); [...document.querySelectorAll('#points [aria-label="Mode"] button')][1].click(); await wait(300); if (!q('#points .storehead')) [...document.querySelectorAll('#pop button')].filter(b => b.textContent === 'Finalize').forEach(b => b.click()); await wait(300);
      const b = q('#points .storehead'); ok(b, 'the shop can open'); if (b) { b.click(); ok(moves('#points .shelves') && moves('#points .awning') && moves('#points .shoprow'), 'the awning unrolls and the items drop in'); document.getAnimations().forEach(a => a.finish()); q('#points .storehead').click(); ok(moves('#points .shelves'), 'and it folds away'); await wait(700) } [...document.querySelectorAll('#points [aria-label="Mode"] button')][0].click(); q('#pts').click(); await wait(300) }
    { const flip = () => [...document.querySelectorAll('#pop .chip')].find(b => b.textContent === 'Coin').click(), said = () => (q('#pop .rolled').textContent.match(/Heads|Tails/g) || []).join(), real = Math.random; q('#d20').click(); Math.random = () => .8;
      flip(); ok(moves('#pop .coin') && !said(), 'the coin spins before it says'); flip(); await wait(1500); ok(said() === 'Tails' && document.querySelectorAll('#pop .coin').length === 1, `then lands once, even when clicked twice (${said()})`);
      flip(); [...document.querySelectorAll('#pop .chip')].find(b => b.textContent === 'D20').click(); await wait(1500); ok(!said() && !q('#pop .coin'), 'a die replaces a coin in the air'); Math.random = real; q('#pop .x').click(); await wait(300) }
    { // dice land one at a time: quickly for a few, over a few seconds for a handful, with the last one held back
      const real = Math.random, press = s => [...document.querySelectorAll('#pop .chip')].find(b => b.textContent === s).click(), own = v => { const e = q('#pop [aria-label="Custom dice"]'); e.value = v; e.closest('form').requestSubmit() }, rolling = () => !!q('#pop .rolling'), down = () => document.querySelectorAll('#pop .tray .down').length;
      const time = async go => { const t = performance.now(), seen = new Set(); go(); while (rolling() && performance.now() - t < 9000) { seen.add(down()); await wait(20) } return [performance.now() - t, seen] };
      if (q('#pop')) q('#pop .x').click(); q('#d20').click(); Math.random = () => .75;
      { const [ms] = await time(() => press('D20')); ok(ms >= 550 && ms < 1050 && q('#pop .rolled b').textContent === '16', `one die takes under a second or so (${Math.round(ms)} ms, ${q('#pop .rolled').textContent})`) }
      { const [ms, seen] = await time(() => own('5d10')); ok(ms > 1250 && ms < 2000 && seen.size >= 5 && /5 successes/.test(q('#pop .rolled').textContent), `five land one by one (${Math.round(ms)} ms, ${[...seen]}, ${q('#pop .rolled').textContent})`) }
      { const [ms] = await time(() => own('40d10')); ok(ms > 3500 && ms < 4500, `a big handful takes under four seconds or so (${Math.round(ms)} ms)`) }
      own('8d10'); await wait(500); ok(rolling() && down() < 8 && down() > 0, 'part way some have landed'); q('#pop .rolled').click(); ok(!rolling() && /8 successes/.test(q('#pop .rolled').textContent), 'a click lands them all');
      { const at = [], t = performance.now(); let was = 0, big = 0; own('6d10'); while (rolling() && performance.now() - t < 5000) { const d = down(); if (d !== was) { at.push(performance.now() - t); was = d } const l = q('#pop .tray .last'); if (l) big = Math.max(big, +l.style.scale || 0); await wait(10) } const gaps = at.slice(1).map((x, i) => x - at[i]); ok(at.length === 6 && gaps[4] > 1.5 * Math.max(...gaps.slice(0, 4)) && big > 1.1, `the last die is held back and swells (${gaps.map(Math.round)}, ${big})`) }
      own('8d10'); await wait(150); q('#pop .head h3').click(); ok(!rolling() && /8 successes/.test(q('#pop .rolled').textContent), 'a click anywhere in the window does too'); own('8d10'); await wait(150); q('#pop [aria-label="Custom dice"]').click(); ok(rolling(), 'but not one on the box you type in');
      own('8d10'); await wait(200); press('D6'); await wait(1600); ok(!rolling() && q('#pop .rolled b').textContent === '5' && q('#pop .rolled').children.length === 2, `rolling again starts over (${q('#pop .rolled').textContent})`);
      own('20d10'); await wait(200); q('#pop .x').click(); await wait(400); ok(!q('#pop'), 'closing mid-roll is fine'); Math.random = real }
    q('#vboard').click(); await wait(50); ok(moves('#board'), 'boards fade in');
    for (const row of ['#btabs', '#ktabs']) {
      if (row === '#ktabs') { q('#vbook').click(); await wait(200) }
      for (let i = 0; i < 2; i++) { q(row + ' .add').click(); document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true})) } await wait(400);
      const tabs = () => [...document.querySelectorAll(row + ' button:not(.add)')], names = () => tabs().map(b => b.textContent.slice(-1)).join('');
      const mid = e => { const r = e.getBoundingClientRect(); return {clientX: r.left + r.width / 2, clientY: r.top + r.height / 2} }, send = (e, type, at) => e.dispatchEvent(new PointerEvent(type, {bubbles: true, cancelable: true, button: 0, buttons: type === 'pointerup' ? 0 : 1, pointerId: 1, isPrimary: true, ...at}));
      ok(names() === '123', `three tabs in ${row} (${names()})`);
      const a = tabs()[0], from = mid(a), to = mid(tabs()[2]); to.clientX += 12;
      send(a, 'pointerdown', from); send(a, 'pointermove', {...from, clientX: from.clientX + 3}); ok(!a.matches('.drag'), 'a shaky click is not a drag');
      send(a, 'pointermove', to); ok(a.matches('.drag') && Math.abs(mid(a).clientX - to.clientX) < 2, `the tab follows the pointer in ${row} (${mid(a).clientX} for ${to.clientX}, ${a.className})`); ok(names() === '231' && tabs().some(t => t !== a && t.getAnimations().length), `the others glide out of the way in ${row} (${names()})`);
      send(a, 'pointerup', to); ok(a.getAnimations().length > 0, `the dropped tab glides into place in ${row}`); a.click(); ok(!q('#pop') && tabs()[2].textContent === a.textContent, 'letting go does not click it');
      await wait(400); tabs()[0].click(); await wait(100); ok(names() === '231', `the new order stays in ${row} (${names()})`);
      const f = tabs()[0]; f.focus(); f.dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowRight', shiftKey: true, bubbles: true, cancelable: true})); ok(names() === '321' && document.activeElement === tabs()[1], `Shift and an arrow key move a tab in ${row} (${names()})`);
      { const b = tabs()[0], s = mid(b), e = mid(tabs()[2]); send(b, 'pointerdown', s); send(b, 'pointermove', e); document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true})); ok(names() === '321', `Escape puts it back in ${row} (${names()})`); send(b, 'pointerup', e); await wait(300) }
    }
    q('#vboard').click(); await wait(50); q('#vsheet').click(); ok(moves('main'), 'and so does the sheet');
  } catch (e) { fails.push('error: ' + e.message) }
  const out = document.createElement('pre'); out.id = 'result'; out.textContent = fails.length ? 'FAIL\n' + fails.join('\n') : 'PASS'; document.body.append(out);
});
</script>
"""


# A third page load: every line that takes a name offers the names you would expect.
NAMES = r"""
<script>
addEventListener('load', async () => {
  const fails = [], q = s => document.querySelector(s), ok = (pass, what) => { if (!pass) fails.push(what) }, wait = ms => new Promise(r => setTimeout(r, ms));
  addEventListener('error', e => fails.push('page error: ' + e.message));
  const F = k => q(`.page input[data-k="${k}"]`), V = k => JSON.parse(localStorage.getItem('aberrant-sheet:last')).v[k];
  const list = () => [...document.querySelectorAll('#sug .it span')].map(x => x.textContent), on = () => { const x = q('#sug .it.on span'); return x && x.textContent };
  const type = (k, t) => { const f = F(k); if (document.activeElement !== f) f.focus(); f.value = t; f.dispatchEvent(new Event('input', {bubbles: true})) };
  const key = k => { const e = new KeyboardEvent('keydown', {key: k, bubbles: true, cancelable: true}); document.activeElement.dispatchEvent(e); return e.defaultPrevented };
  const add = t => { [...document.querySelectorAll('.sm.plus')].find(b => b.textContent === t).click() };
  const pick = n => { const x = [...document.querySelectorAll('#sug .it')].find(x => x.querySelector('span').textContent === n); if (!x) return ok(false, `${n} is offered (${list()})`); x.click() };
  try {
    ok(!q('datalist'), 'one kind of list everywhere, not the browser\'s own');
    q('[data-k="a.Wits"]').querySelectorAll('.hit')[3].dispatchEvent(new MouseEvent('click', {bubbles: true}));
    F('mega.0').focus(); ok(list().length === 9 && list()[0] === 'Mega-Wits', `an empty Mega-Attribute line lists all nine, best attribute first (${list()})`);
    type('mega.0', 'int'); ok(on() === 'Mega-Intelligence', `typing int finds Mega-Intelligence (${list()})`); ok(key('Enter') && V('mega.0') === 'Mega-Intelligence' && !q('#sug'), 'Enter takes it');
    add('+ Mega-Attribute'); ok(document.activeElement === F('mega.1') && list().length === 8 && !list().includes('Mega-Intelligence'), 'a new line opens the list, without what you have');
    type('mega.1', 'Mega-'); key('ArrowDown'); ok(list().length === 8, 'Mega- keeps the whole list'); key('Escape'); ok(!q('#sug') && F('mega.1').value === 'Mega-', 'Escape closes it and leaves the text');
    type('mega.1', ''); F('mega.1').blur(); ok(!q('#sug'), 'leaving closes it');
    const en = () => q('[aria-label="Mega-attribute 1 enhancement 1"]'); en().focus(); ok(list().includes('Eidetic Memory') && list().includes('Mental Prodigy (Engineering)') && !list().includes('Crush'), `enhancements fit the Mega-Attribute (${list()})`);
    pick('Mental Prodigy (Engineering)'); ok(V('mega.0.b') === 'Mental Prodigy (Engineering)', 'and clicking one fills it in');
    F('pow.0').focus(); { const w = [...document.querySelectorAll('#sug .it')], at = n => w.findIndex(x => x.textContent.startsWith(n)); ok(w.length > 50 && at('Flight') < at('Warp') && /Quantum/.test(w[at('Warp')].textContent) && !/Quantum/.test(w[at('Flight')].textContent), 'powers you can have come first, others say what Quantum they need') }
    type('pow.0', 'Glow Hands'); ok(!q('#sug') && !key('ArrowLeft') && V('pow.0') === 'Glow Hands', 'your own names are left alone');
    F('bg.0').focus(); ok(list().includes('Resources') && list().length === 12, 'backgrounds'); type('bg.0', 'res'); key('Enter');
    F('nature').focus(); ok(list().includes('Visionary'), 'natures'); F('allegiance').focus(); ok(list().includes('Project Utopia'), 'allegiances'); F('ab.0').focus(); ok(list().length > 9, 'aberrations');
    [...document.querySelectorAll('.sm.plus')].find(b => b.getAttribute('aria-label') === 'Add a specialty under Strength').click(); [...document.querySelectorAll('#pop button')].find(b => b.textContent === 'Brawl').click(); ok(list().includes('Grappling'), `specialties fit their ability (${list()})`); pick('Grappling');
    F('at.0').focus(); type('at.0', 'kni'); ok(on() === 'Knife', `weapons on the attack lines (${list()})`); key('Enter'); ok(/Strength/.test(V('at.dmg0')) && /Melee/.test(V('at.acc0')), 'and picking one fills in its dice');
    F('ar.0').focus(); type('ar.0', 'kev'); key('Enter'); ok(V('ar.0') === 'Kevlar vest' && V('ar.b0') === '2' && V('ar.l0') === '3', 'armor brings its ratings');
    F('inv.0.n').focus(); type('inv.0.n', 'shot'); key('Enter'); ok(V('inv.0.n') === 'Shotgun' && V('inv.0.dmg') === '6d10 L' && V('inv.0.cost') === 2, 'shop items bring their details');
    [...document.querySelectorAll('#p3 .plus')].find(b => b.textContent === '+ Item').click(); { const last = [...document.querySelectorAll('#p3 input')].filter(e => /^inv\.\d+\.n$/.test(e.dataset.k)).pop().dataset.k; F(last).focus(); type(last, 'x'); type(last, ''); const gone = q('#sug'), f = document.activeElement; ok(!gone || f.names, 'a list never outlives its line') }
    add('+ Attack'); ok(list()[0] === 'Shotgun', `what you own comes first (${list().slice(0, 3)})`); pick('Shotgun'); ok(V('at.1') === 'Shotgun' && /Firearms/.test(V('at.acc1')) && !V('inv.0.n') && V('eq.at1'), 'and picking it equips it');
    type('at.dmg0', 'mine'); type('at.0', 'swo'); key('Enter'); ok(V('at.0') === 'Sword' && V('at.dmg0') === 'mine', 'numbers you typed are never replaced');
    { // rules details: the line under a power, attacks from powers, and the hover guides
      const dots = (k, n) => q(`[data-k="${k}"]`).querySelectorAll('.hit')[+q(`[data-k="${k}"]`).getAttribute('aria-valuenow') > n ? n : n - 1].dispatchEvent(new MouseEvent('click', {bubbles: true}));
      const guide = async sel => { document.activeElement.blur(); await wait(400); let t = ''; for (let n = 0; n < 4 && !t; n++) { const e = typeof sel === 'string' ? q(sel) : sel; document.body.dispatchEvent(new PointerEvent('pointerover', {bubbles: true, pointerType: 'mouse'})); e.dispatchEvent(new PointerEvent('pointerover', {bubbles: true, pointerType: 'mouse', buttons: 0})); await wait(600); t = q('#tip').hidden ? '' : q('#tip').textContent } document.body.dispatchEvent(new PointerEvent('pointerover', {bubbles: true, pointerType: 'mouse'})); return t };
      const under = i => q(`[data-k="pow.${i}.b"]`).value;
      dots('a.Dexterity', 3); dots('quantum', 3); type('pow.0', 'Quantum Bolt'); key('Escape'); document.activeElement.blur(); ok(under(0) === '', 'nothing is worked out before the first dot'); dots('pow.d0', 2);
      ok(/^4 dice/.test(under(0)) && under(0).includes('75 m') && under(0).includes('[9] + 8d10 B') && under(0).includes('[6] + 8d10 L'), `Quantum Bolt works out its own line (${under(0)})`);
      ok(V('pow.0.b') === undefined, 'and nothing is stored, so it follows the dots'); dots('quantum', 4); ok(under(0).includes('[12]'), 'it follows Quantum');
      type('pow.0.b', 'my own note'); document.activeElement.blur(); ok(under(0) === 'my own note', 'your own note stays'); type('pow.0.b', ''); document.activeElement.blur(); ok(under(0).includes('[12]'), 'clearing it brings the numbers back');
      { const g = await guide('[data-k="pow.0"]'); ok(/2 quantum points/.test(g) && /Dexterity 3 \+ Quantum Bolt 2/.test(g) && /90 m/.test(g) && /page 216/.test(g), `the guide explains the power (${g})`) }
      { const f = F('pow.0'); f.focus(); type('pow.0', 'Elemental Mastery'); key('Escape'); f.blur(); ok(V('pow.0') === 'Quantum Bolt', `a power you lack the Quantum for is put back (${V('pow.0')})`) }
      { const open = document.body.classList.contains('pts'); if (!open) q('#pts').click(); q('#points [aria-label="Mega-Attributes and powers need high enough scores"]').children[0].click(); if (!open) q('#pts').click() }
      type('pow.0', 'Elemental Mastery'); key('Escape'); document.activeElement.blur(); F('pow.0.b').focus(); ok(list().includes('Lethal Blast') && list().includes('Storm'), `powers with techniques offer them (${list()})`); pick('Storm'); type('pow.0.b', 'Storm, let'); key('Enter'); ok(V('pow.0.b') === 'Storm, Lethal Blast', `several fit on the line (${V('pow.0.b')})`);
      { const g = await guide('[data-k="pow.0.b"]'); ok(/Lethal Blast/.test(g) && /Storm/.test(g) && !/Imprison/.test(g), `and the guide covers the ones you chose (${g})`) }
      type('pow.0', 'Quantum Bolt'); key('Escape'); add('+ Attack'); const n = document.activeElement.dataset.k.slice(3); ok(list().includes('Punch') && list().includes('Quantum Bolt (lethal)'), `attacks include moves and your powers (${list().slice(0, 9)})`); pick('Quantum Bolt (lethal)'); document.activeElement.blur();
      const cell = c => q(`[data-k="at.${c}${n}"]`).value; ok(cell('acc') === '4' && cell('dmg') === '8d10 L [8]' && cell('rng') === '90 m', `a power fills in its attack line (${cell('acc')}, ${cell('dmg')}, ${cell('rng')})`);
      { // the dice roller
        const kept = localStorage.getItem('aberrant-sheet:last'), chips = () => [...document.querySelectorAll('#pop .chip')], d = t => chips().find(b => b.textContent === t), out = () => q('#pop .rolled').textContent, big = () => +q('#pop .rolled b').textContent, real = Math.random;
        const say = v => { const e = q('#pop [aria-label="Custom dice"]'); e.value = v; e.dispatchEvent(new Event('input', {bubbles: true})); e.closest('form').requestSubmit() };
        q('#d20').click(); ok(chips().map(b => b.textContent).join() === 'Coin,D6,D10,D20' && document.querySelectorAll('#pop input').length === 1, `it offers a coin, D6, D10 and D20, and one box (${chips().map(b => b.textContent)})`);
        if (d('Coin')) {
          const land = async () => { q('#pop .rolled').getAnimations({subtree: true}).forEach(a => a.finish()); await wait(30) };
          Math.random = () => .2; d('Coin').click(); ok(/Heads/.test(out()), `heads (${out()})`);
          Math.random = () => .8; d('Coin').click(); d('Coin').click(); await land(); ok(/Tails/.test(out()) && document.querySelectorAll('#pop .coin').length === 1, `tails, even when clicked twice (${out()})`);
          d('Coin').click(); Math.random = () => .999999; d('D20').click(); await land(); ok(big() === 20 && !/Heads|Tails/.test(out()), 'rolling a die replaces a coin in the air'); Math.random = real;
          const seen = new Set(); for (let i = 0; i < 300; i++) { d('D6').click(); seen.add(big()) } ok([...seen].sort().join() === '1,2,3,4,5,6', `a D6 gives 1 to 6 (${[...seen].sort()})`);
          Math.random = () => .999999; say('3d5'); ok(big() === 15 && /3d5/.test(out()) && [...document.querySelectorAll('#pop .tray i')].map(e => e.textContent).join() === '5,5,5' && /Rolled 5, 5, 5/.test(q('#pop .tray').getAttribute('aria-label')) && !/5, 5/.test(out()), `3d5 rolls three (${out()})`); say(' 2 D 8 + 3 '); ok(big() === 19 && /2d8/.test(out()), `spaces, capitals and a bonus work (${out()})`); say('d37'); ok(big() === 37, 'so does one die'); say('6d10'); ok(/6 successes/.test(out()), `D10s count successes (${out()})`);
          for (const bad of ['', 'abc', '3d1', '0d6', '3d', '5']) { say(bad); ok(/like 3d5/.test(out()) && !/NaN|undefined/.test(out()), `${bad || 'nothing'} is explained (${out()})`) } say('500d6'); ok(/100/.test(out()) && !/500d6:/.test(out()), 'and too many dice');
          Math.random = real; q('#pop .x').click(); ok(localStorage.getItem('aberrant-sheet:last') === kept, 'and rolling changes nothing on the sheet') } else q('#pop .x').click();
      }
      { // everything has its own description
        const bare = [], put = (k, v) => { type(k, v); key('Escape'); document.activeElement.blur() }, own = async (sel, re, what) => { const g = await guide(sel); ok(re.test(g), `${what} (${g})`) };
        const every = (k, floor) => { const f = q(`.page [data-k="${k}"]`), was = f.value; f.focus(); type(k, ''); if (!q('#sug')) key('ArrowDown'); const n = document.querySelectorAll('#sug .it').length; if (n < floor) bare.push(`${k} offers ${n}`);
          for (let i = 0; i < n; i++) { key('ArrowDown'); const s = q('#sug .it.on span'); if (!q('#sug > p')) bare.push(`${k}: ${s && s.textContent}`) } key('Escape'); type(k, was); key('Escape'); f.blur() };
        for (const [k, n] of [['ab.0', 20], ['nature', 21], ['allegiance', 12], ['bg.0', 12], ['mega.0', 8], ['pow.0', 60], ['mv4.l', 6], ['at.0', 20], ['ar.0', 7], ['inv.0.n', 50]]) every(k, n);
        ok(!bare.length, `every suggestion says what it is (${bare.length}: ${bare.slice(0, 12)})`);
        put('ab.0', 'Scales'); await own('[data-k="ab.0"]', /Scales.*hardened/, 'aberrations are described'); put('ab.0', 'Scales, Fur'); await own('[data-k="ab.0"]', /hardened.*coat of hair/, 'two on a line too'); put('ab.0', 'Third eye'); await own('[data-k="ab.0"]', /Third eye.*Taint/, 'and your own keeps the general one');
        put('nature', 'Rebel'); await own('[data-k="nature"]', /Rebel.*authority/, 'natures'); put('allegiance', 'Teragen'); await own('[data-k="allegiance"]', /Teragen.*beyond humanity/, 'allegiances');
        { const s = [...document.querySelectorAll('#p1 input')].find(e => e.value === 'Grappling').dataset.k; await own(`[data-k="${s}"]`, /Brawl rolls.*grappling/, 'specialties') }
        const at = q('[data-k="at.0"]').value; put('at.0', 'Kick'); await own('[data-k="at.0"]', /harder than a punch/, 'moves'); put('at.0', at);
        await own('[data-k="hp.0"]', /Bruised.*Hardly/, 'health levels'); await own('[data-k="ar.0"]', /bullet-resistant/, 'armor');
        await own([...document.querySelectorAll('.sm.plus')].find(b => /^Add an ability under Wits/.test(b.getAttribute('aria-label'))), /ability of your own/, 'buttons on the sheet'); await own('[data-t="ADVANTAGES"]', /powers/, 'every heading');
        const open = document.body.classList.contains('pts'); if (!open) q('#pts').click(); q('#points details').open = true; await wait(300);
        await own([...document.querySelectorAll('#points .step>span')].find(e => e.textContent.startsWith('Free ability dots')), /23/, 'house rules'); await own('#points .meter li', /./, 'receipts'); await own('#points .fin button', /experience/, 'and the panel buttons'); if (!open) q('#pts').click();
        await own('#dock [aria-label="Erase"]', /drawing/i, 'drawing tools'); put('ab.0', ''); ok(!q('.sm[title]'), 'and no button shows a second, plain tip');
      }
      { // Extras and defenses change the numbers
        const ex = (off, on) => { q('#p1 .sm.ext').click(); for (const t of [off && off + ' ×', on && '+ ' + on]) if (t) [...document.querySelectorAll('#pop .chip')].find(b => b.textContent === t).click(); q('#pop .x').click() };
        const row = () => `${cell('acc')}, ${cell('dmg')}, ${cell('rng')}`, soak = k => +q(`[data-k="${k}"]`).value, pow = (nm, i) => { type('pow.0', nm); key('Escape'); document.activeElement.blur() };
        type('pow.0.b', ''); document.activeElement.blur(); ex('', 'Increased Range'); ok(cell('rng') === '180 m' && under(0).includes('180 m'), `Increased Range doubles the range everywhere (${row()} / ${under(0)})`);
        { const g = await guide('[data-k="pow.0"]'); ok(/180 m, or as far as you can see/.test(g), `and the guide says how far it can stretch (${g})`) }
        ex('Increased Range', 'Area'); ok(cell('rng') === '90 m' && cell('acc') === '6' && under(0).includes('30 m radius') && /^6 dice/.test(under(0)), `Area gives a radius and 2 dice to hit (${row()} / ${under(0)})`);
        ex('Area', 'Aggravated'); ok(/^4 \+ successes, aggravated/.test(cell('dmg')) && cell('acc') === '4' && /\[4\] \+ successes, aggravated/.test(under(0)), `Aggravated changes the damage (${row()} / ${under(0)})`);
        ex('Aggravated'); ok(cell('dmg') === '8d10 L [8]' && cell('rng') === '90 m', `taking it off puts the line back (${row()})`);
        type('at.rng' + n, '5 m'); document.activeElement.blur(); ex('', 'Increased Range'); ok(cell('rng') === '5 m', 'a number you typed is left alone'); ex('Increased Range');
        pow('Boost'); ex('', 'Range'); ok(under(0).includes('20 m'), `Range turns touch into meters (${under(0)})`); ex('Range');
        const b = soak('soakb'), l = soak('soakl'); pow('Armor'); ok(soak('soakb') === b + 6 && soak('soakl') === l + 6, `the Armor power adds to Soak (${b} to ${soak('soakb')}, ${l} to ${soak('soakl')})`);
        { const g = await guide('[data-k="soakb"]'); ok(/Armor power 6/.test(g), `and Soak shows it (${g})`) } ok(q('.sm.ff').hidden, 'there is no Force Field button without the power');
        pow('Force Field'); ok(soak('soakb') === b && !q('.sm.ff').hidden, 'a Force Field adds nothing until it is up'); q('.sm.ff').click(); [...document.querySelectorAll('#pop .chip')].find(x => x.textContent === '3').click();
        ok(soak('soakb') === b + 10 && soak('soakl') === l + 10 && /\+10/.test(q('.sm.ff').textContent), `up, it adds Quantum and 2 a success (${soak('soakb')}, ${q('.sm.ff').textContent})`);
        [...document.querySelectorAll('#pop button')].find(x => x.textContent === 'Take it down').click(); ok(soak('soakb') === b, 'and comes down again'); if (q('#pop')) q('#pop .x').click(); pow('Quantum Bolt'); type('at.rng' + n, ''); document.activeElement.blur();
        type('at.rng' + n, '90 m'); document.activeElement.blur();
        { // what goes on paper
          const css = [...document.styleSheets].flatMap(s => [...s.cssRules]).filter(r => r.media && r.media.mediaText === 'print').flatMap(r => [...r.cssRules]).filter(r => /visibility: ?hidden/.test(r.cssText) && r.selectorText).map(r => r.selectorText).join() || 'nothing';
          const blank = k => q(`.page [data-k="${k}"]`).matches(css), lines = re => [...document.querySelectorAll('.page input')].filter(e => re.test(e.dataset.k)).length, saved = () => JSON.stringify(Object.fromEntries(Object.entries(localStorage))), gear = () => [...document.querySelectorAll('#p3 input[data-k$=".n"]')].map(e => e.value).filter(Boolean);
          const was = saved(), had = [lines(/^at\.\d/), lines(/^pow\.\d+$/), lines(/^Strength\.\d+$/)], kit = gear(), names = ['at', 'ar'].flatMap(t => [...document.querySelectorAll('.page input')].filter(e => new RegExp(`^${t}\\.\\d+$`).test(e.dataset.k) && e.value).map(e => e.value));
          dispatchEvent(new Event('beforeprint'));
          const n = [/^at\.\d+$/, /^ar\.\d+$/, /^bg\.\d+$/, /^mega\.\d+$/, /^pow\.\d+$/, /^ab\.\d+$/].map(lines); ok(n.every((x, i) => x >= [5, 5, 5, 10, 10, 4][i]), `paper has spare lines to write on (${n})`);
          ok(lines(/^Strength\.\d+$/) >= 1 && lines(/^Dexterity\.\d+$/) >= 2, 'and spare ability lines');
          const open = ['init', 'walk', 'run', 'sprint', 'mv4', 'soakb', 'soakl', 'xp', 'at.0', 'at.acc0', 'at.dmg0', 'ar.0', 'ar.b0'].filter(k => !blank(k)); ok(!open.length, `numbers that change stay off paper (${open})`);
          ok([...document.querySelectorAll('#p1 [data-k$=".n"]')].every(e => e.matches(css)) && [...document.querySelectorAll('.page text')].filter(e => / left$| mass /.test(e.textContent)).every(e => e.matches(css)), 'dice pools and totals too'); ok(!blank('hp.0.p') && !blank('pow.0') && !blank('nova'), 'the rest prints');
          const g = gear(), lost = names.filter(x => !g.includes(x)); ok(names.length > 1 && !lost.length, `attacks and armor are listed in the inventory (${names} / ${g})`);
          { const i = [...document.querySelectorAll('#p3 input[data-k$=".n"]')].find(e => /^Quantum Bolt/.test(e.value)); ok(i && /d10/.test(q(`[data-k="${i.dataset.k.replace(/n$/, 'dmg')}"]`).value) && /90 m/.test(q(`[data-k="${i.dataset.k.replace(/n$/, 'det')}"]`).value), `with their damage and range (${i && q(`[data-k="${i.dataset.k.replace(/n$/, 'dmg')}"]`).value} / ${i && q(`[data-k="${i.dataset.k.replace(/n$/, 'det')}"]`).value})`) }
          ok(saved() === was, 'and nothing is saved while printing');
          dispatchEvent(new Event('afterprint')); ok(saved() === was && String([lines(/^at\.\d/), lines(/^pow\.\d+$/), lines(/^Strength\.\d+$/)]) === String(had) && String(gear()) === String(kit), 'afterwards the sheet is as it was'); }
        type('at.rng' + n, ''); document.activeElement.blur();
      }
      { const g = await guide(`[data-k="at.dmg${n}"]`); ok(/8 levels/.test(g) && /up to 5/.test(g) && /soak/i.test(g) && /7 or/.test(g), `the damage guide shows the working (${g})`) }
      { const g = await guide('[data-k="ar.0"]'); ok(/Kevlar/.test(g) && /torso/i.test(g) && /10/.test(g), `armor shows its attributes (${g})`) }
      type('inv.0.n', 'Rifle'); key('Escape'); { const g = await guide('[data-k="inv.0.n"]'); ok(/200 m/.test(g) && /5\+1/.test(g) && /2 extra dice/.test(g), `items show their attributes (${g})`) }
      { // what each dot means
        const scale = async sel => { await guide(sel); return [...document.querySelectorAll('#tip .dot')].map(r => (r.matches('.at') ? '*' : '') + r.textContent) };
        const has = async (sel, n, at, re, what) => { const s = await scale(sel), on = s.findIndex(x => x[0] === '*') + 1; ok(s.length === n && on === at && re.test(s.join(' / ')), `${what} (${s.join(' / ')})`) };
        dots('a.Strength', 3); await has('[data-k="a.Strength"]', 5, 3, /\*●●●Strong.*100 kg/, 'attributes explain all five dots and mark yours');
        dots('Dexterity.0.d', 2); await has('[data-k="Dexterity.0.d"]', 5, 2, /\*●●Practiced/, 'so do abilities');
        await has('[data-k="Dexterity.1"]', 5, 0, /Novice/, 'an ability without dots marks none');
        { const i = [...document.querySelectorAll('[data-k^="Intelligence."]')].find(e => e.value === 'Linguistics').dataset.k; await has(`[data-k="${i}"]`, 5, 0, /5 more language families/, 'Linguistics has its own scale') }
        type('bg.0', 'Resources'); key('Escape'); dots('bg.d0', 3); await has('[data-k="bg.0"]', 5, 3, /\*●●●.*\$250,000/, 'so do backgrounds'); await has('[data-k="bg.d0"]', 5, 3, /\$2,500/, 'over the dots too');
        await has('[data-k="mega.0"]', 5, 0, /./, 'and Mega-Attributes'); await has('[data-k="quantum"]', 10, 4, /\*4.*28/, 'Quantum goes to ten'); await has('[data-k="will"]', 10, 3, /Unbreakable/, 'and Willpower');
        await has('[data-t="TAINT"]', 8, 0, /1–3.*4.*1 aberration/, 'Taint groups the ratings that mean the same');
        await has('[data-k="pow.0"]', 5, 2, /\*●●4 dice, 90 m, \[12\] \+ 8d10 B/, 'powers work out every dot');
      }
      add('+ Attack'); { const n = document.activeElement.dataset.k.slice(3); pick('Punch'); document.activeElement.blur(); ok(/^\d+d10 B$/.test(q(`[data-k="at.dmg${n}"]`).value), 'a punch works out from Strength') }
    }
    document.activeElement.blur(); q('#vbook').click(); for (let i = 0; i < 50 && !q('#ktabs .add'); i++) await wait(50); q('#ktabs .add').click(); { const c = [...document.querySelectorAll('#pop .chip')].find(b => b.textContent === 'Session notes'); ok(c, 'new books suggest names'); c.click() } ok(q('#pop') && q('#ktabs .on').textContent === 'Session notes', 'without closing the window');
  } catch (e) { fails.push('error: ' + e.message) }
  const out = document.createElement('pre'); out.id = 'result'; out.textContent = fails.length ? 'FAIL\n' + fails.join('\n') : 'PASS'; document.body.append(out);
});
</script>
"""

# what V1.2 added: the kept file and older copies, the wiki, +Title links, creation costs and spelling
V12 = r"""
<script>
addEventListener('load', async () => {
  const fails = [], q = s => document.querySelector(s), all = s => [...document.querySelectorAll(s)], wait = ms => new Promise(r => setTimeout(r, ms));
  const ok = (pass, what) => { if (!pass) fails.push(what) };
  addEventListener('error', e => fails.push('page error: ' + e.message)); addEventListener('unhandledrejection', e => fails.push('unhandled: ' + e.reason));
  const S = () => JSON.parse(localStorage.getItem('aberrant-sheet:last')), V = k => S().v[k], F = k => q(`.page [data-k="${k}"]`);
  const type = (k, v) => { const f = F(k); f.focus(); f.value = v; f.dispatchEvent(new Event('input', {bubbles: true})); f.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true})); f.blur() };
  const dots = (k, n) => { const h = all(`.page [data-k="${k}"] .hit`); h[+F(k).getAttribute('aria-valuenow') > n ? n : n - 1].dispatchEvent(new MouseEvent('click', {bubbles: true})) };   // sets it to n: a filled dot that is clicked goes too
  const marks = () => [...(CSS.highlights.get('misspelt') || [])].map(r => r.toString()), marked = async () => { for (let i = 0; i < 300 && !marks().length; i++) await wait(10); await wait(120) }, btnOf = w => all('#spell button').find(b => b.textContent === w) || {click() { fails.push('no suggestion ' + w) }};
  const btn = (box, t) => all(box + ' button').find(b => b.textContent === t || b.getAttribute('aria-label') === t), page = () => (q('#wbody h2') || {}).textContent;
  const find = t => { const i = q('#wiki input'); i.value = t; i.dispatchEvent(new Event('input', {bubbles: true})) }, enter = () => q('#wiki form').requestSubmit();
  setInterval(() => {}, 2);   // the clock here skips ahead when nothing is ticking, and would run out while the disk is busy
  try {
    await wait(300);
    { // the kept file
      const disk = {text: '', mod: 1}, handle = {name: 'mara.html', state: 'granted', async getFile() { return {size: disk.text.length, lastModified: disk.mod, text: async () => disk.text} },
        async queryPermission() { return this.state }, async requestPermission() { return this.state = 'granted' }, async createWritable() { let s = ''; return {async write(x) { s = x }, async close() { disk.text = s; disk.mod++ }} }};
      const inFile = () => { const m = /<script type="application\/json" id="data">([^<]*)/.exec(disk.text); return m && JSON.parse(m[1]) }, state = () => q('#keep').dataset.s;
      window.showSaveFilePicker = async () => handle; type('birth', 'Mara'); await wait(2500); ok(!disk.text && state() === 'none', 'no file is written until one is chosen');
      q('#save').click(); await wait(300); ok(inFile() && inFile().v.birth === 'Mara' && state() === 'ok', `Save writes the file (${state()})`);
      type('birth', 'Mara Voss'); await wait(2500); ok(inFile().v.birth === 'Mara Voss' && q('#status').textContent === 'Saved to file', `later changes follow by themselves (${inFile().v.birth}, ${q('#status').textContent})`);
      q('#vboard').click(); await wait(100); q('#vsheet').click();
      const mine = disk.text, other = JSON.parse(JSON.stringify(inFile())); other.v.birth = 'Edited elsewhere'; other.t = Date.now() + 1e6; disk.text = mine.replace(/(id="data">)[^<]*/, (_, a) => a + JSON.stringify(other)); disk.mod += 5; const kept = disk.text;
      type('birth', 'Mara V.'); await wait(2500); ok(disk.text === kept && state() === 'other', `a file changed in another window is left alone (${state()})`);
      const real = window.confirm; let asked = 0; window.confirm = () => (asked++, false); q('#save').click(); await wait(300); ok(asked === 1 && disk.text === kept, 'Save asks before writing over it');
      window.confirm = () => true; q('#save').click(); await wait(300); ok(inFile().v.birth === 'Mara V.' && state() === 'ok', 'and saves over it when told to');
      const s = {...other, id: 'someone-else', t: 5}; disk.text = mine.replace(/(id="data">)[^<]*/, (_, a) => a + JSON.stringify(s)); disk.mod += 5; type('birth', 'Mara W.'); await wait(2500); ok(inFile().id === 'someone-else' && state() === 'other', 'another character’s file is never written over');
      window.confirm = () => true; q('#save').click(); await wait(300);
      handle.state = 'prompt'; type('birth', 'Mara X.'); await wait(2500); ok(state() === 'ask' && inFile().v.birth === 'Mara W.', `without permission it asks (${state()})`); q('#keep').click(); btn('#pop', 'Reconnect').click(); await wait(500); ok(inFile().v.birth === 'Mara X.' && state() === 'ok', 'Reconnect carries on');
      const createWritable = handle.createWritable; handle.createWritable = async () => { throw new Error('gone') }; type('birth', 'Mara Y.'); await wait(2500); ok(state() === 'fail', 'a file that is gone is reported'); handle.createWritable = createWritable;
      // older copies
      const stored = () => new Promise(ok => { const r = indexedDB.open('aberrant-backup', 1); r.onsuccess = () => { const g = r.result.transaction('c').objectStore('c').getAllKeys(); g.onsuccess = () => { r.result.close(); ok(g.result.join()) } } }), kept2 = async re => { for (let i = 0; i < 60 && !re.test(await stored()); i++); }, listed = async () => { q('#keep').click(); for (let i = 0; i < 60 && /Looking/.test(q('#pop').textContent); i++) await stored() };   // the disk is slower than the clock here
      const id = S().id; q('#new').click(); await kept2(/Mara Y/); ok(state() === 'none' && !F('birth').value, 'a new character lets go of the file'); const file = disk.text; type('birth', 'Second'); await wait(2500); ok(disk.text === file, 'and never writes to it');
      await listed(); const r = all('#pop .jot').find(e => /Mara Y/.test(e.textContent)); ok(r, `the old character has a copy (${all('#pop .jot').map(e => e.textContent)})`); if (r) { r.querySelector('button').click(); await kept2(/Second/); for (let i = 0; i < 60 && S().id !== id; i++) await stored(); ok(S().id === id && F('birth').value === 'Mara Y.', 'Restore brings it back') }
      await listed(); ok(all('#pop .jot').some(e => /Second/.test(e.textContent)), 'and keeps what it replaced'); q('#pop .x').click();
      window.confirm = () => true; q('#new').click(); window.confirm = real; await wait(200);
    }
    { // creation
      if (!q('body').matches('.pts')) q('#pts').click();
      const left = () => Object.fromEntries(all('#points [data-pay]').filter(e => e.closest('.pays')).map(e => [e.dataset.pay, e.querySelector('b').textContent])), lit = () => all('#points .pays .on').map(e => e.dataset.pay).join(), flash = () => all('#points .pays i').map(e => e.parentNode.dataset.pay + e.textContent).join();
      ok(JSON.stringify(left()) === '{"free":"45","bonus":"15","nova":"30","taint":"0"}', `it shows what is left (${JSON.stringify(left())})`); ok(lit() === 'free' && /15 free attribute dots/.test(q('.pay p').textContent), `free dots come first (${q('.pay p').textContent})`);
      dots('a.Strength', 3); ok(left().free === '43' && flash() === 'free−2' && lit() === 'free', `spending shows for a moment (${left().free}, ${flash()})`);
      const was = JSON.stringify(S().v); for (const k of ['a.Strength', 'will', 'quantum', 'pow.d0']) for (const n of [1, 5]) { all(`.page [data-k="${k}"] .hit`)[n - 1].dispatchEvent(new PointerEvent('pointerover', {bubbles: true, pointerType: 'mouse'})); ok(!/point|free dot/.test([...document.body.children].filter(e => getComputedStyle(e).position === 'fixed' && e.offsetWidth && !e.matches('#points,#wiki,header,#bar')).map(e => e.textContent).join()) && !q('#price'), 'no price floats over a dot') } document.body.dispatchEvent(new PointerEvent('pointerover', {bubbles: true, pointerType: 'mouse'})); ok(JSON.stringify(S().v) === was, 'and looking changes nothing');
      dots('will', 5); ok(/bonus−/.test(flash()) && lit() === 'bonus', `bonus points light up when they pay (${flash()})`); dots('quantum', 3); ok(/bonus|nova/.test(flash()), `Quantum shows what paid (${flash()})`);
      btn('#points', 'No limits') && btn('#points', 'No limits').click(); await wait(50); ok(!/NaN|Infinity|undefined/.test(q('.pay').textContent), `no limits still reads well (${q('.pay').textContent})`); btn('#points', 'By the book').click();
    }
    { const k = q('#keep'), g = q('#gear'), was = k.dataset.s, dot = e => { const c = getComputedStyle(e, '::after'); return c.content === 'none' ? '' : c.backgroundColor }, got = {}; if (q('#fold.open')) g.click(); for (const s of ['none', 'ok', 'busy', 'fail']) { k.dataset.s = s; got[s] = dot(k); ok(dot(g) === dot(k), `the gear shows the same dot (${s}: ${dot(g)}, ${dot(k)})`) } ok(got.none === 'rgb(154, 157, 171)' && new Set(Object.values(got)).size === 4, `gray when no file is connected, and a color for each state (${Object.values(got)})`); k.dataset.s = was; g.click(); ok(!dot(g) && dot(k), 'once open, only the backup symbol has it'); g.click() }
    { const s = q('#sides'), css = getComputedStyle(s); ok(css.backgroundColor === 'rgba(0, 0, 0, 0)' && css.pointerEvents === 'none', 'the second row is see-through, and clicks between its buttons reach the sheet'); scrollTo(0, 500); await wait(50); const r = s.getBoundingClientRect(), b = q('#pts').getBoundingClientRect(), v = q('#views').getBoundingClientRect(), hit = document.elementFromPoint((v.right + b.left) / 2, r.top + r.height / 2); ok(hit && !hit.closest('#sides') && q('#views').contains(document.elementFromPoint(v.left + 30, v.top + v.height / 2)), 'also when scrolled'); scrollTo(0, 0) }
    { const x = q('#home').closest('.extra'), was = q('#home').getAttribute('aria-pressed'); if (!x.matches('.open')) q('#gear').click(); if (was === 'false') q('#home').click(); await wait(400); const c = getComputedStyle(x), room = c.clipPath === 'none' ? 99 : -parseFloat(c.clipPath.replace('inset(', '')); ok(getComputedStyle(q('#home')).boxShadow !== 'none' && c.overflow === 'visible' && room >= 20, `the glow of a lit button is not cut off (${c.overflow}, ${c.clipPath})`); if (was === 'false') q('#home').click(); q('#gear').click(); await wait(400); ok(getComputedStyle(x).visibility === 'hidden' && getComputedStyle(x).overflow === 'hidden', 'and it is all put away again when closed') }
    { // the inventory grows like the other tables
      const rows = () => all('#p3 [data-k$=".n"]').length, plus = () => all('#p3 .plus').find(b => b.textContent === '+ Item'), x = n => q(`#p3 [aria-label="Remove Inventory ${n}"]`), tall = () => q('#p3').getBoundingClientRect().height, h = tall(), was = JSON.stringify(S().v), asked = window.confirm; window.confirm = () => true;
      ok(rows() === 1 && x(1).hidden, `it starts with one line (${rows()})`); plus().click(); plus().click(); ok(rows() === 3 && tall() > h && document.activeElement.getAttribute('aria-label') === 'Inventory 3 item', `+ Item adds a line and goes to it (${rows()}, ${document.activeElement.getAttribute('aria-label')})`);
      type('inv.0.n', 'Rope'); type('inv.2.n', 'Torch'); x(2).click(); ok(rows() === 2 && V('inv.1.n') === 'Torch', `x takes away an empty line and closes the gap (${rows()})`);
      { const e = F('inv.1.n'); const put = t => { const e = F('inv.1.n'); e.value = t; e.dispatchEvent(new Event('input', {bubbles: true})) }; e.focus(); put(''); ok(rows() === 2 && document.activeElement === F('inv.1.n'), 'clearing a name keeps the line you are on'); put('Torch'); F('inv.1.n').blur() }
      { q('#p3 .buy').click(); const b = all('#pop .good button').slice(0, 2); b.forEach(e => e.click()); if (q('#pop .x')) q('#pop .x').click(); await wait(20); ok(rows() === 4 && V('inv.3.n'), `buying adds lines by itself (${rows()})`);
        const e = F('inv.3.n'); e.focus(); for (const c of ['n', 'q', 'dmg', 'det', 'con', 'mass']) { const f = F('inv.3.' + c); f.value = ''; f.dispatchEvent(new Event('input', {bubbles: true})) } const cost = F('inv.3.cost'), n = +cost.getAttribute('aria-valuenow'); if (n) cost.querySelectorAll('.hit')[0].dispatchEvent(new MouseEvent('click', {bubbles: true})); ok(rows() === 4 && document.activeElement === e, `and one you empty stays while you are on it (${rows()})`); e.blur(); x(4) && x(4).click(); x(3).click(); await wait(20); ok(rows() === 2, `then goes (${rows()})`) }
      { const b = plus().getBoundingClientRect(), l = F('inv.1.n').getBoundingClientRect(), p = q('#p3').getBoundingClientRect(); ok(b.top >= l.bottom - 1 && b.bottom < p.bottom - 8, `the button sits under the last line (${l.bottom}, ${b.top}-${b.bottom}, ${p.bottom})`) }
      dispatchEvent(new Event('beforeprint')); const paper = rows(); dispatchEvent(new Event('afterprint')); ok(paper === 12 && rows() === 2, `paper still has the full table (${paper}, then ${rows()})`);
      q('#undo').click(); x(2) && x(2).click(); x(1).click(); while (rows() > 1) x(rows()).click(); if (!x(1).hidden) x(1).click(); ok(rows() === 1 && !Object.keys(S().v).some(k => /^inv\./.test(k)), 'and it goes back to one line'); window.confirm = asked
    }
    { // removing dots
      const hit = (k, n) => all(`.page [data-k="${k}"] .hit`)[n - 1], over = (k, n) => { document.body.dispatchEvent(new PointerEvent('pointerover', {bubbles: true, pointerType: 'mouse'})); hit(k, n).dispatchEvent(new PointerEvent('pointerover', {bubbles: true, pointerType: 'mouse'})); return all(`.page [data-k="${k}"] .o`).map((e, i) => e.matches('.cut') ? i + 1 : '').join('') }, has = k => +F(k).getAttribute('aria-valuenow');
      dots('a.Wits', 4); ok(over('a.Wits', 3) === '34' && all('.cutx').length === 2, `the dot you point at is marked, with those after it (${over('a.Wits', 3)})`); { const was = V('a.Wits'); hit('a.Wits', 3).dispatchEvent(new MouseEvent('click', {bubbles: true})); ok(has('a.Wits') === 2, `and a click removes just those (${has('a.Wits')})`); hit('a.Wits', 4).dispatchEvent(new MouseEvent('click', {bubbles: true})); ok(has('a.Wits') === 4 && was === 4, 'an empty one still fills up to it'); over('a.Wits', 3) } { const s = getComputedStyle(all('.page [data-k="a.Wits"] .o')[2]), x = getComputedStyle(q('.cutx')); ok(s.fill === 'rgb(211, 50, 43)' && x.stroke === 'rgb(255, 255, 255)', `red with a white X (${s.fill}, ${x.stroke})`) }
      ok(over('a.Wits', 4) === '4' && over('a.Wits', 5) === '', 'the last dot on its own, and none when adding'); ok(over('will.s', 1) === '' && over('pool.s', 1) === '', 'an empty box has no X');
      { const inks = {}; for (const k of ['will.s', 'taint.s', 'pool.s']) { dots(k, 3); ok(over(k, 2) === '23' && all('.cutx').length === 2, `${k}: boxes a click would clear are marked (${over(k, 2)})`); inks[k] = getComputedStyle(all(`.page [data-k="${k}"] .o`)[2]).fill; const b = all(`.page [data-k="${k}"] .o`)[1].getBoundingClientRect(), x = q('.cutx').getBoundingClientRect(); ok(Math.abs(b.left + b.right - x.left - x.right) < 2 && Math.abs(b.top + b.bottom - x.top - x.bottom) < 2, 'with the X in the middle'); hit(k, 2).dispatchEvent(new MouseEvent('click', {bubbles: true})); ok(has(k) === 1 && all(`.page [data-k="${k}"] .cut`).length === 2 && !q('#pop'), 'and flash as they go'); hit(k, 1).dispatchEvent(new MouseEvent('click', {bubbles: true})) }
        ok(new Set(Object.values(inks)).size === 3 && !Object.values(inks).includes('rgb(211, 50, 43)'), `each pool in its own color (${Object.values(inks)})`); for (const k of ['will', 'quantum']) { const want = Array.from({length: has(k) - 1}, (_, i) => i + 2).join(''), got = over(k, 2); ok(has(k) > 1 && got === want && getComputedStyle(all(`.page [data-k="${k}"] .o`)[1]).fill === 'rgb(211, 50, 43)', `${k} dots are red (${got})`) } ok(over('pool', 5) === '', 'the pool a character always has cannot be removed'); await wait(600) }
      over('a.Wits', 4); dots('a.Wits', 4); ok(has('a.Wits') === 3 && !q('#pop'), 'before finalizing it goes at once'); ok(all('.page [data-k="a.Wits"] .o')[3].matches('.cut'), 'and flashes as it goes'); await wait(700); ok(!q('.cutx') && !q('.o.cut'), 'then clears'); dots('a.Wits', 4); ok(!q('.cutx'), 'a dot just added is not marked');
      const s = S(); const m = all('#points [aria-label="Mode"] button'); if (!m.length) q('#pts').click(); all('#points [aria-label="Mode"] button')[1].click(); if (btn('#pop', 'Finalize')) btn('#pop', 'Finalize').click(); await wait(20);
      if (S().v.mode !== 'play') fails.push('could not finalize: ' + (q('#pop') || {}).textContent);
      else { dots('a.Wits', 2); ok(has('a.Wits') === 4 && /Wits 4 → 2/.test(q('#pop').textContent) && btn('#pop', 'Remove 2 dots'), `a finalized character asks first (${q('#pop') && q('#pop').textContent})`); ok(all('.cutx').length === 2, 'with the dots still marked'); btn('#pop', 'Cancel').click(); ok(has('a.Wits') === 4 && !q('.cutx') && !q('#pop'), 'Cancel keeps them');
        dots('a.Wits', 4); btn('#pop', 'Remove dot').click(); ok(has('a.Wits') === 3, 'Remove takes it off'); q('#undo').click(); ok(has('a.Wits') === 4, 'and Undo brings it back'); dots('will.s', 1); ok(!q('#pop') && has('will.s') === 1, 'ticking a box never asks'); dots('will.s', 1); ok(!q('#pop') && has('will.s') === 0, 'nor unticking it');
        dots('taint', 2); ok(!q('#pop'), 'adding Taint does not ask'); dots('taint', 2); ok(/Taint 2 → 1/.test((q('#pop') || {}).textContent), 'removing it does'); btn('#pop', 'Remove dot') && btn('#pop', 'Remove dot').click(); dots('taint', 1); btn('#pop', 'Remove dot') && btn('#pop', 'Remove dot').click();
        const e = btn('#points', 'Edit'); if (e) e.click(); else all('#points [aria-label="Mode"] button')[0].click() }
    }
    { // the wiki
      if (q('body').matches('.pts')) q('#pts').click(); q('#wbtn').click(); const box = q('#wiki').getBoundingClientRect(); ok(box.left === 0 && box.width > 300 && q('main').getBoundingClientRect().left >= box.right - 1, 'it opens on the left and the sheet makes room'); { const b = q('#wbtn').getBoundingClientRect(), bar = q('#bar').getBoundingClientRect(); ok(b.left >= box.right && b.left < box.right + 30 && Math.abs(box.top - bar.bottom) < 2, `its button rides on its edge and the panel has the full height (${b.left}, ${box.right}, ${box.top})`) }
      q('#pts').click(); ok(q('#points').getBoundingClientRect().left > innerWidth / 2 && getComputedStyle(q('#wiki')).display !== 'none', 'with the Points panel on the right'); { const b = q('#pts').getBoundingClientRect(), p = q('#points').getBoundingClientRect(); ok(b.right <= p.left && b.right > p.left - 30 && Math.abs(p.top - q('#bar').getBoundingClientRect().bottom) < 2, `Points does the same (${b.right}, ${p.left})`) } q('#pts').click(); ok(q('#pts').getBoundingClientRect().right > document.documentElement.clientWidth - 40, 'and goes back to the side');
      find('quantum bolt'); enter(); ok(page() === 'Quantum Bolt' && /page 216/.test(q('#wiki').textContent), `searching finds a page (${page()})`); ok(!/undefined|NaN|\bnull\b/.test(q('#wbody').textContent), 'with nothing broken in it');
      const dex = all('#wbody .wl').find(a => /Dexterity/.test(a.textContent)); ok(dex, 'pages link to what they mention'); if (dex) { dex.click(); ok(page() === 'Dexterity', `and clicking goes there (${page()})`); q('#wback').click(); ok(page() === 'Quantum Bolt', 'Back returns') }
      const ids = new Set(); q('#wiki [aria-label=Index]').click(); all('#wbody .wrow .wl').forEach(a => ids.add(a.dataset.w)); ok(ids.size > 380, `the index lists everything (${ids.size})`);
      { const l = all('#wbody .wrow .wl').map(a => a.textContent), k = s => s.replace(/^The /, '').normalize('NFD').replace(/[^\w ]/g, ''), off = l.find((s, i) => i && k(l[i - 1]).localeCompare(k(s)) > 0); ok(!off, `from A to Z (${off})`); ok(all('#wabc button').length > 20 && !q('#wbody details'), 'with letters to jump to and no categories');
        all('#wabc button').find(b => b.textContent === 'S').click(); await wait(20); const h = all('#wbody h3').find(e => e.textContent === 'S').nextSibling.getBoundingClientRect(), w = q('#wbody').getBoundingClientRect(); ok(h.top >= w.top && h.top < w.top + 90, `a letter jumps there (${h.top - w.top})`);
        const r = q('#wbody .wrow[data-id="attr:strength"]'); r.dispatchEvent(new PointerEvent('pointerover', {bubbles: true, pointerType: 'mouse'})); await wait(250); const f = q('.wtile.fly'); ok(f && /Strength/.test(f.textContent) && /Muscle/.test(f.textContent) && f.getBoundingClientRect().left >= w.right, 'pointing at a line shows a tile of its page'); q('#wbody').dispatchEvent(new PointerEvent('pointerleave')); ok(!q('.wtile'), 'which goes away again');
        r.querySelector('button').click(); ok(r.nextSibling.matches('.wtile') && r.querySelector('button').getAttribute('aria-expanded') === 'true', 'the arrow unfolds it for touch screens'); r.querySelector('button').click(); ok(!q('.wtile'), 'and folds it') } const bad = [], titles = {};
      for (const id of ids) { q('#wiki [aria-label=Index]').click(); const a = q(`#wbody .wl[data-w="${CSS.escape(id)}"]`); titles[a.textContent] = (titles[a.textContent] || 0) + 1; a.click(); const t = q('#wbody').textContent; if (!page() || /undefined|NaN|\bnull\b|\[object/.test(t) || t.length < page().length + 15) bad.push(id); if (all('#wbody .wl').some(l => l.dataset.w === id)) bad.push(id + ' links to itself') }
      ok(!bad.length, `every page opens and reads well (${bad.slice(0, 12)})`); ok(!Object.values(titles).some(n => n > 1), `every title is its own (${Object.entries(titles).filter(x => x[1] > 1)})`);
      const go = t => { find(t); enter() }, show = async () => { btn('#wbody', 'Show on character sheet').click(); await wait(60); const g = q('.glow'); return g && g.getBoundingClientRect() }, near = (r, k) => { const b = F(k).getBoundingClientRect(); return r && r.left <= b.left + 2 && r.right >= b.right - 2 && r.top <= b.top + 2 && r.bottom >= b.bottom - 2 };
      go('Strength'); ok(near(await show(), 'a.Strength'), 'Show lights up the dots'); { const at = () => q('#wbody .wdots .at i').textContent.length; document.activeElement.blur(); dots('a.Strength', 4); await wait(120); const four = at(); dots('a.Strength', 3); await wait(120); ok(four === 4 && at() === 3, `an open page follows the sheet (${four}, ${at()})`) } go('Taint'); ok(page() === 'Taint' && near(await show(), 'taint'), 'and Taint'); go('Brawl'); ok(near(await show(), 'Strength.0'), 'and an ability');
      { const has = () => !!btn('#wbody', 'Show on character sheet'), no = ['Flight', 'Mega-Strength', 'Allies', 'Dice pool', 'Extra', 'Technique', 'Laser rifle', 'Homing'].filter(n => { go(n); return has() }); ok(!no.length, `pages about things that are not on the sheet have no Show button (${no})`); go('Flight'); type('pow.0', 'Flight'); await wait(200); ok(has() && near(await show(), 'pow.0'), 'a power you have does, as soon as you have it'); type('pow.0', ''); await wait(200); ok(!has(), 'until it is gone') } q('#vbook').click(); await wait(200); go('Soak'); await show(); ok(!q('body').matches('.booking') && q('.glow'), 'it comes back to the sheet from the notebook'); await wait(4300); ok(!q('.glow'), 'and goes out by itself');
      go('N-Day'); ok(page() === 'N-Day' && !btn('#wbody', 'Show on character sheet'), 'the world has pages too, with nothing to show'); go('Project Utopia'); { const a = q('#wbody .fan'); ok(a && a.href === 'https://aberrants.fandom.com/wiki/Project_Utopia' && a.rel.includes('noopener'), 'with a link to the fan wiki') }
      find('zzzz'); ok(/Nothing by that name/.test(q('#wbody').textContent), 'no match is explained'); q('#wiki [aria-label="Close wiki"]').click(); ok(!q('body').matches('.wk'), 'and it closes');
    }
    { // +Title in the notebook
      q('#vbook').click(); for (let i = 0; i < 50 && !q('#ktabs .add'); i++) await wait(50); const doc = q('#doc'), write = t => document.execCommand('insertText', false, t), key = k => document.activeElement.dispatchEvent(new KeyboardEvent('keydown', {key: k, bubbles: true, cancelable: true})), links = () => all('#doc .wl').map(e => e.textContent).join();
      doc.focus(); { const r = document.createRange(); r.selectNodeContents(doc.querySelector('p')); r.collapse(true); getSelection().removeAllRanges(); getSelection().addRange(r) } await wait(20);
      write('Ask about +Project Ut'); await wait(20); ok(q('#sug .it') && q('#sug .it span').textContent === 'Project Utopia', `typing + offers pages (${q('#sug') && q('#sug').textContent})`); key('Enter'); await wait(20); ok(links() === 'Project Utopia' && !q('#sug'), `Enter makes the link (${links()})`);
      write(' and +Quantum Bolt was fired'); await wait(20); ok(links() === 'Project Utopia,Quantum Bolt' && /Quantum Bolt was fired$/.test(doc.textContent), `typing on links the title by itself (${doc.textContent})`);
      write(' 2 +2, a+b, +zebra'); await wait(20); ok(links() === 'Project Utopia,Quantum Bolt' && !q('#sug'), 'other plus signs are left alone'); write(' =Dexterity+Tai'); await wait(20); ok(!all('#sug.names').length && links().split(',').length === 2, 'and so is a sum'); key('Escape'); await wait(400);
      const html = () => { doc.blur(); const b = S(); return new Promise(ok => { const r = indexedDB.open('aberrant-board', 1); r.onsuccess = () => { const g = r.result.transaction('b').objectStore('b').get(b.id); g.onsuccess = () => ok((g.result.books || [])[0].html) } }) }; await wait(500); const h = await html(); await wait(500);
      ok(/<span data-w="pow:quantum bolt">Quantum Bolt<\/span>/.test(await html()), `only the page's name is saved (${h})`); q('#doc .wl').click(); ok(q('body').matches('.wk') && page() === 'Project Utopia', `clicking opens the page (${page()})`); q('#wiki [aria-label="Close wiki"]').click();
      const n = links(); q('#undo').click(); q('#redo').click(); ok(links() === n, 'links survive undo and redo'); q('#vsheet').click();
    }
    { // on boards and labels
      q('#vboard').click(); await wait(200); const fr = q('#frame'), hit = t => { const r = fr.getBoundingClientRect(); fr.dispatchEvent(new PointerEvent(t, {bubbles: true, cancelable: true, isPrimary: true, pointerId: 3, pointerType: 'mouse', button: 0, clientX: r.left + 200, clientY: r.top + 200})) };
      q('#dock [data-t=text]').click(); hit('pointerdown'); hit('pointerup'); await wait(50); document.execCommand('insertText', false, 'Fight the +Teragen now'); await wait(20); ok(!marks().length, 'nothing wrong, nothing marked'); document.execCommand('insertText', false, ' wrogn'); await wait(20); ok(!marks().length, 'nor the word being typed'); document.execCommand('insertText', false, ' '); await marked(); ok(marks().join() === 'wrogn', `board text is checked while it is edited (${marks()})`); for (let i = 0; i < 7; i++) document.execCommand('delete'); q('#dock [data-t=draw]').click(); await wait(50);
      const b = q('.btext .wl'); ok(b && b.dataset.w === 'world:teragen' && q('.btext').textContent === 'Fight the +Teragen now', `a board shows the link and keeps the words (${q('.btext') && q('.btext').innerHTML})`); ok(!marks().length, 'and is not checked after'); q('#dock [data-t=select]').click(); q('#vsheet').click(); await wait(100);
      q('#dock [data-t=text]').click(); const p = q('#p1').getBoundingClientRect(); q('#p1').dispatchEvent(new MouseEvent('click', {bubbles: true, clientX: p.left + 300, clientY: p.top + 300})); await wait(30); const tx = document.activeElement; ok(tx.matches('.tx'), 'a label is ready to type in'); document.execCommand('insertText', false, 'See +Soak'); await wait(20); if (q('#sug')) tx.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', bubbles: true, cancelable: true})); await wait(20); tx.blur();
      ok(/^See \+Soak/.test(S().notes[0].text) && tx.querySelector('.wl') && !marks().length, `a label links too (${S().notes[0] && S().notes[0].text}, ${tx.innerHTML})`); tx.querySelector('.wl').click(); ok(page() === 'Soak', 'and opens the page'); q('#wbtn').click();
    }
    { // spelling
      const at = b => { const r = [...CSS.highlights.get('misspelt')].find(r => r.toString() === b).getClientRects()[0]; return {bubbles: true, cancelable: true, clientX: r.left + r.width / 2, clientY: r.top + r.height / 2} }, sug = () => all('#spell button:not(.icon)').map(b => b.textContent);
      const say = async (k, v) => { const f = F(k); f.focus(); f.value = v; f.dispatchEvent(new Event('input', {bubbles: true})); f.setSelectionRange(0, 0); f.dispatchEvent(new KeyboardEvent('keyup', {key: 'Home', bubbles: true})); await marked(); return f };
      let f = await say('desc', 'Teh nova recieved a definately strange mesage from the Teragen, 4d10 at www.exmple.com don’t'); ok(marks().join() === 'Teh,recieved,definately,mesage', `misspellings are marked, and nothing else (${marks()})`);
      { const g = q('.spglass').getBoundingClientRect(), r = f.getBoundingClientRect(); ok(Math.abs(g.left - r.left) < 1.5 && Math.abs(g.top - r.top) < 1.5 && Math.abs(g.width - r.width) < 1.5, 'right where the words are') }
      f.dispatchEvent(new MouseEvent('click', at('recieved'))); ok(sug()[0] === 'received', `a click offers the right word (${sug()})`); btnOf('received').click(); await marked(); ok(/nova received a/.test(f.value) && document.activeElement === f && V('desc') === f.value, `and puts it in (${f.value})`);
      f.dispatchEvent(new MouseEvent('contextmenu', at('Teh'))); ok(sug()[0] === 'The', `so does a right click, keeping the capital (${sug()})`); f.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true, cancelable: true})); ok(!q('#spell'), 'Escape closes it');
      const firsts = {alot: 'a lot', wierd: 'weird', freind: 'friend', seperate: 'separate', tommorow: 'tomorrow', becuase: 'because', thier: 'their', occured: 'occurred', untill: 'until', adn: 'and', Quantm: 'Quantum'}, missed = []; for (const w in firsts) { f = await say('desc', w + ' x'); if (!marks().length) { missed.push(w + ' unmarked'); continue } f.dispatchEvent(new MouseEvent('click', at(w))); if (!sug().slice(0, 2).includes(firsts[w])) missed.push(`${w}: ${sug()}`); q('#spell') && f.dispatchEvent(new Event('input', {bubbles: true})) } ok(!missed.length, `common slips get the right answer (${missed.join(' | ')})`);
      f = await say('desc', 'Zorblax waits'); f.dispatchEvent(new MouseEvent('click', at('Zorblax'))); q('#spell .icon').click(); ok(!marks().length && JSON.parse(localStorage.getItem('aberrant-sheet:words')).includes('zorblax'), 'a word can be added to the dictionary'); f.blur(); ok(!q('.spglass') && !marks().length, 'marks go when you leave the box'); type('desc', '');
      f = await say('birth', 'Wrogn Nmae'); ok(marks().join() === 'Wrogn,Nmae', `one-line boxes too (${marks()})`); f.blur(); type('birth', 'Mara'); F('init').focus(); await wait(60); ok(!marks().length, 'numbers are not checked');
      q('#vbook').click(); await wait(200); q('#doc').focus(); { const r = document.createRange(); r.selectNodeContents(q('#doc')); r.collapse(false); getSelection().removeAllRanges(); getSelection().addRange(r) } document.execCommand('insertText', false, ' and a wierd =Brawl day '); await marked(); ok(marks().includes('wierd') && !marks().includes('Teragen'), `the notebook is checked (${marks()})`);
      if (marks().includes('wierd')) { q('#doc').lastElementChild.dispatchEvent(new MouseEvent('click', at('wierd'))); btnOf('weird').click(); await wait(200); ok(/a weird =Brawl/.test(q('#doc').textContent) && !marks().includes('wierd'), `and fixed (${q('#doc').textContent})`) } q('#doc').blur(); ok(!marks().length, 'only while it is being edited'); q('#vsheet').click();
    }
    { // from the sheet to the wiki
      if (q('body').matches('.wk')) q('#wbtn').click(); if (document.activeElement !== document.body) document.activeElement.blur(); const head = t => all('.page [data-t]').find(e => e.dataset.t === t);
      const tap = (e, end) => { const r = e.getBoundingClientRect(), o = {bubbles: true, cancelable: true, button: 0, clientX: end ? r.right - 3 : r.left + 6, clientY: r.top + r.height / 2}; e.dispatchEvent(new PointerEvent('pointermove', {...o, pointerType: 'mouse'})); const look = e.matches('.wlink') && getComputedStyle(e).cursor; const go = e.dispatchEvent(new MouseEvent('mousedown', o)); if (go) e.focus(); e.dispatchEvent(new MouseEvent('click', o)); return [look, go] };
      const goes = (e, name) => { const [look, go] = tap(e); ok(look === 'pointer' && !go && page() === name && q('body').matches('.wk') && document.activeElement !== e, `clicking ${name} opens its page (${look}, ${page()})`) };
      goes(F('Strength.0'), 'Brawl'); goes(F('Dexterity.2'), 'Firearms'); type('pow.0', 'Flight'); goes(F('pow.0'), 'Flight'); type('nature', 'Rebel'); goes(F('nature'), 'Rebel'); type('nature', '');
      { const e = F('Strength.1'), [look, go] = tap(e, true); ok(!look && go && document.activeElement === e && page() === 'Rebel', 'the line after a word still edits it'); tap(e); ok(document.activeElement === e && page() === 'Rebel', 'and a click in the box you are writing in only moves the cursor'); e.blur() }
      type('pow.0', 'My own power'); { const e = F('pow.0'); ok(tap(e)[1] && document.activeElement === e, 'a name with no page is just a box'); e.blur() } type('pow.0', ''); { const e = F('pow.0'); ok(tap(e)[1], 'so is an empty one'); e.blur() }
      head('TAINT').dispatchEvent(new MouseEvent('click', {bubbles: true})); ok(page() === 'Taint', `a heading opens its page (${page()})`); { const g = F('Strength.0.d').querySelector('.hit'), was = page(); g.dispatchEvent(new MouseEvent('click', {bubbles: true})); ok(page() === was, 'dots are still dots'); q('#undo').click() } ok(!q('#wgo'), 'with no extra button on the sheet');
    }
  } catch (e) { fails.push('error: ' + e.message + ' ' + e.stack) }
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

    def check(name, script, flags):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            page = Path(tmp, "sheet.html")
            page.write_text(head + script + "</body>" + tail, encoding="utf-8")
            run = subprocess.run(
                [chrome, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={Path(tmp, 'profile')}",
                 "--host-resolver-rules=MAP * ~NOTFOUND", "--window-size=1500,1000", "--virtual-time-budget=60000", *flags,
                 "--dump-dom", page.as_uri()],
                capture_output=True, text=True, encoding="utf-8", timeout=90)
        found = re.search(r'<pre id="result">(.*?)</pre>', run.stdout, re.S)
        result = html.unescape(found[1]) if found else "FAIL\nthe checks never finished\n" + run.stderr[-1000:]
        return f"{sheet.name}, {name}: {result}", result != "PASS"

    # most checks run with "reduce motion" on, so every change is finished as soon as it is made; the page loads run side by side
    calm = ["--force-prefers-reduced-motion"]
    with ThreadPoolExecutor() as pool:
        done = [pool.submit(check, *job) for job in (("checks", CHECKS, calm), ("names", NAMES, calm), ("motion", MOTION, []), ("v1.2", V12, [*calm, "--virtual-time-budget=400000"]))]
        results = [d.result() for d in done]
    sys.stdout.reconfigure(encoding="utf-8")
    print("\n".join(text for text, _ in results))
    failed = any(bad for _, bad in results)
    sys.exit(failed)


if __name__ == "__main__":
    main()
