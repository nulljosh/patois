// Footer band, built like the other Jaybulb pages: a row of glyphs cut like a line engraving, all in motion.
// The glyphs are Patois's own: a letter or sign from the things it teaches. Runs only while on screen,
// about 30 frames a second, and holds still under reduced motion.
(function () {
  var band = document.querySelector('.word-band'), canvas = band && band.querySelector('canvas'), ctx = canvas && canvas.getContext('2d');
  if (!ctx) return;
  var GLYPHS = ['ñ', 'あ', 'π', '한', 'Я', '{ }', 'ß', '中', '\u265E\uFE0E', 'अ', 'é', 'Ω'];
  function layer() { var c = document.createElement('canvas'); return { c: c, x: c.getContext('2d') }; }
  var glyphs = layer(), shade = layer(), rules = [layer(), layer(), layer()], work = layer(), W = 0, H = 0, dpr = 1, g;

  function setup() {
    if (getComputedStyle(canvas).display !== 'block') return false;  // no stylesheet yet
    dpr = Math.min(window.devicePixelRatio || 1, 2); W = Math.round(canvas.clientWidth * dpr); H = Math.round(canvas.clientHeight * dpr);
    if (!W || !H) return false;
    canvas.width = W; canvas.height = H; [glyphs, shade, work].concat(rules).forEach(function (l) { l.c.width = W; l.c.height = H; });
    var n = GLYPHS.length, rows = W < H * 4 ? 2 : 1, per = n / rows;
    g = { per: per, rowH: H / rows, cell: Math.min(H / rows * .78, W / per * .78) };
    var pitch = Math.max(3 * dpr, Math.min(5 * dpr, g.cell / 24)), ink = getComputedStyle(band).color;
    [dpr * .75, pitch * .36, pitch * .72].forEach(function (t, i) { var x = rules[i].x; x.fillStyle = ink; for (var y = 0; y < H; y += pitch) x.fillRect(0, y + (pitch - t) / 2, W, t); });
    return true;
  }
  function cut(rule, mask) {  // the rules, kept only where the mask is drawn
    var x = work.x; x.globalCompositeOperation = 'copy'; x.drawImage(mask.c, 0, 0); x.globalCompositeOperation = 'source-in'; x.drawImage(rule.c, 0, 0); ctx.drawImage(work.c, 0, 0);
  }
  function draw(t) {
    var c = glyphs.x, gap = W / g.per, s = Math.max(1.5 * dpr, g.cell * .025);
    c.clearRect(0, 0, W, H); c.fillStyle = '#fff'; c.textAlign = 'center'; c.textBaseline = 'middle';
    c.font = '800 ' + Math.round(g.cell * .82) + 'px -apple-system, BlinkMacSystemFont, "Helvetica Neue", sans-serif';
    GLYPHS.forEach(function (ch, i) {
      var p = t * 1.4 + i * 1.7;
      c.save(); c.translate((i % g.per + .5) * gap, Math.floor(i / g.per) * g.rowH + g.rowH / 2 + Math.sin(p) * g.cell * .07);
      c.rotate(Math.sin(p * .6) * .12); c.fillText(ch, 0, 0, g.cell); c.restore();
    });
    // the shadow side: pixels whose neighbour up and left is inside the glyph fall away, the far edge stays
    var x = shade.x; x.globalCompositeOperation = 'copy'; x.drawImage(glyphs.c, 0, 0); x.globalCompositeOperation = 'destination-out'; x.drawImage(glyphs.c, -s, -s);
    ctx.clearRect(0, 0, W, H); ctx.globalAlpha = .2; ctx.drawImage(rules[0].c, 0, 0); ctx.globalAlpha = 1;
    cut(rules[1], glyphs); cut(rules[2], shade);
  }
  var still = matchMedia('(prefers-reduced-motion: reduce)').matches, on = false, raf = 0, last = 0;
  function loop(now) { raf = 0; if (!on) return; if (now - last > 30) { last = now; draw(now / 1000); } if (!still) raf = requestAnimationFrame(loop); }
  function wake() { if (on && !raf) raf = requestAnimationFrame(loop); }
  function reset() { if (setup()) { draw(still ? 1 : performance.now() / 1000); wake(); } }
  reset();
  new IntersectionObserver(function (e) { on = e[0].isIntersecting; wake(); }).observe(canvas);
  if (window.ResizeObserver) new ResizeObserver(function () { if (Math.round(canvas.clientWidth * dpr) !== W || Math.round(canvas.clientHeight * dpr) !== H) reset(); }).observe(canvas);
  addEventListener('load', reset);
  matchMedia('(prefers-color-scheme: dark)').addEventListener('change', reset);
})();
