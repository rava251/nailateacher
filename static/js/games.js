/* Мини-игры: «Найди пару» и «Сколько яблок?» */
(() => {
  const shuffle = (array) => {
    const a = [...array];
    for (let i = a.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [a[i], a[j]] = [a[j], a[i]];
    }
    return a;
  };
  const celebrate = (n) => window.confetti && window.confetti(n);

  /* ---------- Найди пару ---------- */
  const EMOJI = ['🐶', '🐱', '🦊', '🐸', '🐼', '🐰'];
  const grid = document.getElementById('memoryGrid');
  const movesEl = document.getElementById('memoryMoves');
  let first = null, lock = false, moves = 0, matched = 0;

  function startMemory() {
    first = null; lock = false; moves = 0; matched = 0;
    movesEl.textContent = 0;
    grid.innerHTML = shuffle([...EMOJI, ...EMOJI]).map((e) => `
      <button class="memory-card" data-emoji="${e}" aria-label="Карточка">
        <span class="memory-face memory-back">?</span>
        <span class="memory-face memory-front">${e}</span>
      </button>`).join('');
  }

  grid.addEventListener('click', (event) => {
    const card = event.target.closest('.memory-card');
    if (!card || lock || card === first || card.classList.contains('matched')) return;
    card.classList.add('flipped');
    if (!first) { first = card; return; }

    movesEl.textContent = ++moves;
    if (first.dataset.emoji === card.dataset.emoji) {
      first.classList.add('matched');
      card.classList.add('matched');
      first = null;
      if (++matched === EMOJI.length) setTimeout(() => celebrate(90), 400);
    } else {
      lock = true;
      const prev = first;
      setTimeout(() => {
        prev.classList.remove('flipped');
        card.classList.remove('flipped');
        first = null;
        lock = false;
      }, 850);
    }
  });
  document.getElementById('memoryRestart').addEventListener('click', startMemory);

  /* ---------- Сколько яблок? ---------- */
  const ITEMS = ['🍎', '🍐', '🍓', '⭐', '🎈', '🐟'];
  const itemsEl = document.getElementById('countItems');
  const answersEl = document.getElementById('countAnswers');
  const hint = document.getElementById('countHint');
  let right = 0, score = 0;

  function newRound() {
    right = 1 + Math.floor(Math.random() * 9);
    const item = ITEMS[Math.floor(Math.random() * ITEMS.length)];
    itemsEl.innerHTML = Array.from({ length: right },
      (_, i) => `<span style="animation-delay:${i * 0.06}s">${item}</span>`).join('');
    const options = new Set([right]);
    while (options.size < 3) options.add(1 + Math.floor(Math.random() * 9));
    answersEl.innerHTML = shuffle([...options])
      .map((n) => `<button class="btn btn-ghost" data-count-answer="${n}">${n}</button>`).join('');
  }

  answersEl.addEventListener('click', (event) => {
    const btn = event.target.closest('[data-count-answer]');
    if (!btn) return;
    if (Number(btn.dataset.countAnswer) === right) {
      document.getElementById('countScore').textContent = ++score;
      hint.textContent = ['Молодец! 🎉', 'Правильно! 👍', 'Отлично! ⭐'][score % 3];
      if (score % 5 === 0) celebrate(60);
      setTimeout(newRound, 700);
    } else {
      btn.classList.remove('wrong');
      void btn.offsetWidth;   // перезапуск анимации
      btn.classList.add('wrong');
      hint.textContent = 'Попробуй ещё раз!';
    }
  });

  startMemory();
  newRound();
})();
