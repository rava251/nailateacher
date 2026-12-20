/* Мини-игры: «Найди пару», «Сосчитай!», «Больше или меньше»,
   «Собери слово», «Математический спринт», «Найди лишнее» */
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

  /* ---------- Сосчитай! ---------- */
  // картинка и слово для вопроса «Сколько здесь …?»
  const ITEMS = [
    ['🍎', 'яблок'], ['🍐', 'груш'], ['🍓', 'клубничек'],
    ['⭐', 'звёздочек'], ['🎈', 'шариков'], ['🐟', 'рыбок'],
  ];
  const itemsEl = document.getElementById('countItems');
  const answersEl = document.getElementById('countAnswers');
  const hint = document.getElementById('countHint');
  let right = 0, score = 0, countLock = false;

  function newRound() {
    countLock = false;
    right = 1 + Math.floor(Math.random() * 9);
    const [item, name] = ITEMS[Math.floor(Math.random() * ITEMS.length)];
    document.getElementById('countQuestion').textContent = `Сколько здесь ${name}?`;
    itemsEl.innerHTML = Array.from({ length: right },
      (_, i) => `<span style="animation-delay:${i * 0.06}s">${item}</span>`).join('');
    const options = new Set([right]);
    while (options.size < 3) options.add(1 + Math.floor(Math.random() * 9));
    answersEl.innerHTML = shuffle([...options])
      .map((n) => `<button class="btn btn-ghost" data-count-answer="${n}">${n}</button>`).join('');
  }

  answersEl.addEventListener('click', (event) => {
    const btn = event.target.closest('[data-count-answer]');
    if (!btn || countLock) return;
    if (Number(btn.dataset.countAnswer) === right) {
      countLock = true;   // защита от лишних очков при быстрых повторных нажатиях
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

  /* ---------- Помощники для новых игр ---------- */
  const $ = (id) => document.getElementById(id);
  const randInt = (min, max) => min + Math.floor(Math.random() * (max - min + 1));
  const pick = (array) => array[randInt(0, array.length - 1)];
  const praise = () => pick(['Молодец! 🎉', 'Правильно! 👍', 'Отлично! ⭐', 'Так держать! 🚀']);

  // Создаёт кнопку. Текст вставляем через textContent — это безопасно.
  function makeButton(text, className) {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = className;
    btn.textContent = text;
    return btn;
  }

  // Перезапускает анимацию «тряски» у кнопки
  function shake(btn) {
    btn.classList.remove('wrong');
    void btn.offsetWidth;
    btn.classList.add('wrong');
  }

  /* ---------- Больше или меньше ---------- */
  const compare = { left: 0, right: 0, score: 0, lock: false };

  function newCompare() {
    const max = compare.score < 10 ? 20 : 100;      // после 10 очков числа становятся больше
    compare.left = randInt(0, max);
    compare.right = Math.random() < 0.2 ? compare.left : randInt(0, max);   // иногда числа равны
    compare.lock = false;
    $('compareLeft').textContent = compare.left;
    $('compareRight').textContent = compare.right;
    $('compareSign').textContent = '?';
    $('compareAnswers').querySelectorAll('.wrong').forEach((b) => b.classList.remove('wrong'));
  }

  $('compareAnswers').addEventListener('click', (event) => {
    const btn = event.target.closest('[data-sign]');
    if (!btn || compare.lock) return;
    const { left, right } = compare;
    const sign = left < right ? '<' : left > right ? '>' : '=';
    if (btn.dataset.sign !== sign) {
      shake(btn);
      $('compareHint').textContent = 'Подумай ещё: острый уголок смотрит на меньшее число';
      return;
    }
    compare.lock = true;                            // защита от двойного нажатия
    $('compareSign').textContent = sign;
    $('compareScore').textContent = ++compare.score;
    $('compareHint').textContent = praise();
    if (compare.score % 5 === 0) celebrate(60);
    setTimeout(newCompare, 900);
  });

  /* ---------- Собери слово ---------- */
  const WORDS = [
    ['КОТ', '🐱'], ['ДОМ', '🏠'], ['МЯЧ', '⚽'], ['СЛОН', '🐘'], ['РЫБА', '🐟'], ['ЛИСА', '🦊'],
    ['АРБУЗ', '🍉'], ['ЛИМОН', '🍋'], ['ЗОНТ', '☂️'], ['КЛЮЧ', '🔑'], ['СОЛНЦЕ', '☀️'],
    ['РАКЕТА', '🚀'], ['МАШИНА', '🚗'], ['ПЧЕЛА', '🐝'], ['БАНАН', '🍌'], ['КНИГА', '📖'],
  ];
  // placed — кнопки-буквы, которые ребёнок уже поставил, по порядку
  const word = { text: '', placed: [], queue: [], score: 0, lock: false, timer: null };

  function drawSlots() {
    const slots = $('wordSlots');
    slots.className = 'word-row';
    slots.replaceChildren(...[...word.text].map((_, i) => {
      const source = word.placed[i];
      const cell = makeButton(source ? source.textContent : '', 'word-cell');
      cell.disabled = !source;
      cell.setAttribute('aria-label', source ? `Убрать букву ${source.textContent}` : 'Пустая клетка');
      cell.addEventListener('click', () => {        // нажатие на поставленную букву возвращает её
        if (word.lock) return;
        source.disabled = false;
        word.placed.splice(i, 1);
        drawSlots();
      });
      return cell;
    }));
  }

  function newWord() {
    clearTimeout(word.timer);                       // отменяем отложенную смену слова, если она была
    if (!word.queue.length) {                       // слова не повторяются, пока не пройдём все
      word.queue = shuffle(WORDS).filter(([text]) => text !== word.text);
    }
    const [text, picture] = word.queue.pop();
    word.text = text;
    word.placed = [];
    word.lock = false;
    $('wordPicture').textContent = picture;
    let letters = shuffle([...text]);
    while (letters.join('') === text) letters = shuffle([...text]);   // буквы точно перемешаны
    $('wordLetters').replaceChildren(...letters.map((l) => makeButton(l, 'word-cell letter')));
    drawSlots();
  }

  // Неверное слово: возвращаем все буквы на место
  function resetWord() {
    word.placed.forEach((b) => { b.disabled = false; });
    word.placed = [];
    word.lock = false;
    drawSlots();
  }

  $('wordLetters').addEventListener('click', (event) => {
    const btn = event.target.closest('.letter');
    if (!btn || btn.disabled || word.lock) return;
    btn.disabled = true;
    word.placed.push(btn);
    drawSlots();
    if (word.placed.length < word.text.length) return;

    word.lock = true;
    const good = word.placed.map((b) => b.textContent).join('') === word.text;
    $('wordSlots').classList.add(good ? 'good' : 'bad');
    if (good) {
      $('wordScore').textContent = ++word.score;
      $('wordHint').textContent = praise();
      celebrate(word.score % 5 === 0 ? 90 : 30);
      word.timer = setTimeout(newWord, 1300);
    } else {
      $('wordHint').textContent = 'Почти! Попробуй ещё раз';
      word.timer = setTimeout(resetWord, 800);
    }
  });

  $('wordNext').addEventListener('click', () => {
    $('wordHint').textContent = 'Нажимай на буквы по порядку';
    newWord();
  });

  /* ---------- Математический спринт ---------- */
  const SPRINT_MS = 60000;
  const sprint = { answer: 0, score: 0, endsAt: 0, timer: null };

  // Рекорд хранится в браузере; в приватном режиме localStorage может быть недоступен
  function readBest() {
    try { return Number(localStorage.getItem('sprintBest')) || 0; } catch { return 0; }
  }
  function saveBest(value) {
    try { localStorage.setItem('sprintBest', value); } catch { /* не страшно: просто не запомним */ }
  }

  function newExample() {
    // умножение появляется после 10 очков
    const op = pick(sprint.score < 10 ? ['+', '−'] : ['+', '−', '×']);
    let a, b;
    if (op === '+') { a = randInt(1, 15); b = randInt(1, 15); sprint.answer = a + b; }
    else if (op === '−') { a = randInt(5, 20); b = randInt(1, a); sprint.answer = a - b; }
    else { a = randInt(2, 9); b = randInt(2, 9); sprint.answer = a * b; }
    $('sprintTask').textContent = `${a} ${op} ${b}`;

    const options = new Set([sprint.answer]);
    while (options.size < 3) options.add(Math.max(0, sprint.answer + randInt(-5, 5)));
    $('sprintAnswers').replaceChildren(
      ...shuffle([...options]).map((n) => makeButton(n, 'btn btn-ghost')));
  }

  function tickSprint() {
    const left = Math.max(0, sprint.endsAt - Date.now());
    $('sprintBar').style.width = (left / SPRINT_MS) * 100 + '%';
    if (left === 0) finishSprint();
  }

  function finishSprint() {
    clearInterval(sprint.timer);
    sprint.timer = null;
    const best = readBest();
    const record = sprint.score > best;
    if (record) saveBest(sprint.score);
    $('sprintAnswers').replaceChildren();
    $('sprintTask').textContent = `Очки: ${sprint.score}`;
    $('sprintHint').textContent = record ? 'Новый рекорд! 🏆' : `Время вышло! Твой рекорд: ${best}`;
    $('sprintStart').textContent = 'Ещё раз';
    $('sprintStart').classList.remove('hidden');
    if (record || sprint.score >= 10) celebrate(90);
  }

  $('sprintStart').addEventListener('click', () => {
    if (sprint.timer) return;
    sprint.score = 0;
    sprint.endsAt = Date.now() + SPRINT_MS;
    sprint.timer = setInterval(tickSprint, 200);
    $('sprintScore').textContent = 0;
    $('sprintHint').textContent = 'Время пошло!';
    $('sprintStart').classList.add('hidden');
    newExample();
  });

  $('sprintAnswers').addEventListener('click', (event) => {
    const btn = event.target.closest('.btn');
    if (!btn || !sprint.timer) return;
    if (Number(btn.textContent) === sprint.answer) {
      $('sprintScore').textContent = ++sprint.score;
      $('sprintHint').textContent = 'Верно! ✓';
    } else {
      $('sprintHint').textContent = `${$('sprintTask').textContent} = ${sprint.answer}`;   // показываем верный ответ
    }
    newExample();
  });

  /* ---------- Найди лишнее ---------- */
  const GROUPS = [
    ['фрукты', ['🍎', '🍐', '🍌', '🍊']],
    ['животные', ['🐶', '🐱', '🐮', '🐷']],
    ['транспорт', ['🚗', '🚌', '🚲', '🚂']],
    ['одежда', ['👕', '👖', '🧦', '🧥']],
    ['мячи', ['⚽', '🏀', '🏐', '🏈']],
    ['цветы', ['🌹', '🌻', '🌷', '🌼']],
  ];
  const odd = { extra: '', group: '', score: 0, lock: false };

  function newOdd() {
    const [main, other] = shuffle(GROUPS);          // две разные группы
    odd.group = main[0];
    odd.extra = pick(other[1]);
    odd.lock = false;
    $('oddGrid').replaceChildren(
      ...shuffle([...shuffle(main[1]).slice(0, 3), odd.extra]).map((e) => makeButton(e, 'odd-item')));
  }

  $('oddGrid').addEventListener('click', (event) => {
    const btn = event.target.closest('.odd-item');
    if (!btn || odd.lock) return;
    if (btn.textContent !== odd.extra) {
      shake(btn);
      $('oddHint').textContent = 'Посмотри внимательнее: что общего у трёх картинок?';
      return;
    }
    odd.lock = true;
    btn.classList.add('good');
    $('oddScore').textContent = ++odd.score;
    $('oddHint').textContent = `Верно! Остальные — ${odd.group}`;
    if (odd.score % 5 === 0) celebrate(60);
    setTimeout(newOdd, 1200);
  });

  startMemory();
  newRound();
  newCompare();
  newWord();
  newOdd();
})();
