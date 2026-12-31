// Patois landing: the playable lesson, the voice, the drifting rows and fade-up on scroll.
(function () {
  document.documentElement.classList.add('js');
  var still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var $ = function (id) { return document.getElementById(id); };
  var pat = $('pat'), say = $('say'), quiet;

  // Pat's bill moves while a voice is talking.
  function speak(text, lang) {
    function stop() { clearTimeout(quiet); pat.classList.remove('talk'); }
    pat.classList.add('talk');
    clearTimeout(quiet); quiet = setTimeout(stop, 1400);
    if (!window.speechSynthesis) return;
    var u = new SpeechSynthesisUtterance(text); u.lang = lang; u.rate = .85; u.onend = stop;
    speechSynthesis.cancel(); speechSynthesis.speak(u);
  }
  document.querySelectorAll('.bubbles button').forEach(function (b) {
    b.addEventListener('click', function () { speak(b.textContent, b.lang); });
  });

  // Five real questions per course, from content/courses. [prompt, answer, choices, native spelling, note]
  var COURSES = [
    { name: 'Spanish', lang: 'es-ES', q: [
      ['Thank you', 'Gracias', ['Por favor', 'Gracias', 'De nada', 'Perdón']],
      ['Hello', 'Hola', ['Por favor', 'Hola', 'Gracias', 'Adiós']],
      ['Good morning', 'Buenos días', ['Buenos días', 'Buenas noches', 'Hasta luego', 'De nada']],
      ['Please', 'Por favor', ['Hola', 'Sí', 'Gracias', 'Por favor']],
      ['Goodbye', 'Adiós', ['No', 'Hola', 'Adiós', 'Sí']]] },
    { name: 'French', lang: 'fr-FR', q: [
      ['Hello', 'Bonjour', ['Au revoir', 'Bonsoir', 'Merci', 'Bonjour'], '', 'It means good day. After dark, say Bonsoir.'],
      ['Thank you', 'Merci', ['Bonne nuit', 'Merci', 'Bonjour', 'De rien'], '', 'To say what for, add pour: merci pour tout.'],
      ['Goodbye', 'Au revoir', ['Bonjour', 'Salut', 'Bonsoir', 'Au revoir'], '', 'Until we see each other again.'],
      ['Water', 'Eau', ['Terre', 'Air', 'Feu', 'Eau'], '', 'Eau is feminine: une eau.'],
      ['Cat', 'Chat', ['Chat', 'Cheval', 'Cochon', 'Chien'], '', 'Chat is masculine: le chat.']] },
    { name: 'Japanese', lang: 'ja-JP', q: [
      ['Hello', 'Konnichiwa', ['Sayounara', 'Sumimasen', 'Konnichiwa', 'Arigatou'], 'こんにちは'],
      ['Thank you', 'Arigatou', ['Hai', 'Arigatou', 'Konnichiwa', 'Gomen'], 'ありがとう'],
      ['Goodbye', 'Sayounara', ['Arigatou', 'Ohayou', 'Sayounara', 'Konnichiwa'], 'さようなら'],
      ['Water', 'Mizu', ['Kaze', 'Mizu', 'Hi', 'Tsuchi'], 'みず'],
      ['Cat', 'Neko', ['Sakana', 'Inu', 'Tori', 'Neko'], 'ねこ']] },
    { name: 'Korean', lang: 'ko-KR', q: [
      ['Hello', 'Annyeonghaseyo', ['Annyeonghaseyo', 'Kamsahamnida', 'Annyeong', 'Mianhamnida'], '안녕하세요'],
      ['Thank you', 'Kamsahamnida', ['Ne', 'Kamsahamnida', 'Mianhamnida', 'Annyeonghaseyo'], '감사합니다'],
      ['Water', 'Mul', ['Heuk', 'Baram', 'Bul', 'Mul'], '물'],
      ['Yes', 'Ne', ['Aniyo', 'Molla', 'Ne', 'Keurae'], '네'],
      ['Cat', 'Goyangi', ['Gae', 'Goyangi', 'Sae', 'Mulgogi'], '고양이']] },
    { name: 'German', lang: 'de-DE', q: [
      ['Hello', 'Hallo', ['Danke', 'Bitte', 'Hallo', 'Nein']],
      ['Thank you', 'Danke', ['Hallo', 'Bitte', 'Ja', 'Danke']],
      ['Water', 'Wasser', ['Erde', 'Luft', 'Wasser', 'Feuer']],
      ['Dog', 'Hund', ['Katze', 'Hund', 'Fisch', 'Vogel']],
      ['House', 'Haus', ['Buch', 'Baum', 'Haus', 'Auto']]] },
    { name: 'Math', q: [
      ['15% of 200', '30', ['20', '25', '30', '35']],
      ['3/4 as a decimal', '0.75', ['0.25', '0.50', '0.75', '0.34']],
      ['Greatest common factor of 12 and 18', '6', ['3', '6', '9', '12']],
      ['Least common multiple of 4 and 6', '12', ['12', '18', '24', '36']],
      ['29 ÷ 4 leaves a remainder of', '1', ['3', '1', '2', '0'], '', '4 x 7 = 28, and 29 - 28 leaves 1.']] }
  ];

  var board = $('board'), blank = board.innerHTML, HEART = '<svg viewBox="0 0 24 24"><path d="M12 21C5 16 2 12.5 2 8.500A5.500 5.500 0 0 1 12 5.300 5.500 5.500 0 0 1 22 8.500c0 4-3 7.500-10 12.500Z"/></svg>';
  var course, queue, at, picked, answered, hearts, right, missed;

  function drawHearts() {
    var h = $('hearts'), out = '';
    for (var i = 0; i < 5; i++) out += i < hearts ? HEART : HEART.replace('<svg', '<svg class="gone"');
    h.innerHTML = out; h.setAttribute('aria-label', hearts + ' hearts left');
  }

  function start(c) {
    course = c; queue = c.q.map(function (q) { return { q: q, again: false }; });
    at = 0; hearts = 5; right = 0; missed = 0;
    drawHearts(); show();
    document.querySelectorAll('#chips button').forEach(function (b) { b.setAttribute('aria-pressed', b.textContent === c.name); });
  }

  function show() {
    if (board.classList.contains('done') || !$('check')) { board.innerHTML = blank; board.className = ''; wire(); }
    var item = queue[at], q = item.q; picked = null; answered = false;
    $('bar').style.width = (right / course.q.length * 100) + '%';
    $('ask').textContent = item.again ? 'One more try' : course.lang ? 'Say it in ' + course.name : 'Work it out';
    $('word').textContent = q[0];
    var box = $('choices'); box.innerHTML = '';
    q[2].forEach(function (c) {
      var b = document.createElement('button'); b.type = 'button'; b.textContent = c;
      if (course.lang) b.lang = course.lang.slice(0, 2);
      b.setAttribute('aria-pressed', 'false');
      b.addEventListener('click', function () {
        if (answered) return;
        picked = b;
        box.querySelectorAll('button').forEach(function (o) { o.setAttribute('aria-pressed', o === b); });
        $('check').disabled = false;
      });
      box.appendChild(b);
    });
    $('verdict').hidden = true;
    $('check').disabled = true; $('check').textContent = 'Check';
  }

  function grade() {
    var item = queue[at], q = item.q, ok = picked.textContent === q[1];
    answered = true;
    $('choices').querySelectorAll('button').forEach(function (b) {
      b.disabled = true; b.removeAttribute('aria-pressed');
      if (b.textContent === q[1]) b.className = 'ok';
    });
    if (ok) { right++; say.textContent = ['Yes!', 'You got it.', 'Nice one.', 'Just like that.'][at % 4]; }
    else {
      picked.className = 'no'; missed++; hearts = Math.max(0, hearts - 1); drawHearts();
      if (!item.again) queue.push({ q: q, again: true }); else right++;
      say.textContent = item.again ? 'You will get it.' : 'It comes back later.';
    }
    var spoken = q[3] || q[1], v = $('verdict');
    v.hidden = false; v.className = ok ? 'verdict' : 'verdict bad';
    $('vhead').textContent = ok ? 'Correct' : 'Answer: ' + q[1];
    $('vtext').textContent = [q[3], q[4]].filter(Boolean).join(' · ') || (ok ? q[1] : 'Listen to it once.');
    $('hear').hidden = !course.lang;
    $('hear').onclick = function () { speak(spoken, course.lang); };
    $('bar').style.width = (right / course.q.length * 100) + '%';
    $('check').textContent = 'Continue';
  }

  function finish() {
    var next = COURSES[(COURSES.indexOf(course) + 1) % COURSES.length];
    board.className = 'done';
    board.innerHTML = '<p class="word">Lesson done</p><p></p><a class="check" href="/app/">Keep going, free</a><button type="button" class="check" id="next"></button>';
    board.children[1].textContent = missed ? missed + (missed === 1 ? ' miss, fixed.' : ' misses, fixed.') : 'Not one miss.';
    $('next').textContent = 'Try ' + next.name;
    $('next').disabled = false;
    $('next').onclick = function () { say.textContent = 'Here we go.'; start(next); };
    say.textContent = 'Five minutes well spent.';
  }

  function wire() {
    $('check').addEventListener('click', function () {
      if (!answered) return grade();
      if (++at < queue.length) show(); else finish();
    });
  }

  COURSES.forEach(function (c) {
    var b = document.createElement('button'); b.type = 'button'; b.textContent = c.name;
    b.addEventListener('click', function () { say.textContent = 'Tap an answer.'; start(c); });
    $('chips').appendChild(b);
  });
  wire(); start(COURSES[0]);

  // Rows that drift: double the content so the loop has no seam.
  if (!still) document.querySelectorAll('[data-loop]').forEach(function (track) {
    Array.prototype.slice.call(track.children).forEach(function (el) {
      var copy = el.cloneNode(true); copy.setAttribute('aria-hidden', 'true');
      copy.querySelectorAll('img').forEach(function (i) { i.alt = ''; });
      track.appendChild(copy);
    });
  });

  var items = Array.prototype.slice.call(document.querySelectorAll('.reveal'));
  if (still || !('IntersectionObserver' in window)) items.forEach(function (e) { e.classList.add('in'); });
  else {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } });
    }, { rootMargin: '0px 0px -8% 0px' });
    items.forEach(function (e) { io.observe(e); });
  }
})();
