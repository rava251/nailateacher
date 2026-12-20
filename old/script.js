/* =========================================================
   Класс Наили — логика сайта
   Разделы:
   1. Хранилище (localStorage) и начальные данные
   2. Полезные функции: защита текста, уведомления, конфетти
   3. Красота: шапка, меню, появление блоков, «волна» на кнопках
   4. Вход и роли (ДЕМО)
   5. Домашние задания
   6. Кабинет учителя
   7. Игра «Найди пару»
   8. Игра «Сколько яблок?»
   9. Тесты
   10. Книги
   ========================================================= */

/* ---------- 1. Хранилище ---------- */
// localStorage — маленькая «память» браузера. Данные живут только
// на этом компьютере в этом браузере. Для настоящего сайта их будет
// хранить сервер (Django + база данных).

const store = {
  get(key, fallback) {
    try {
      const value = localStorage.getItem(key);
      return value ? JSON.parse(value) : fallback;
    } catch {
      return fallback;
    }
  },
  set(key, value) {
    try {
      localStorage.setItem(key, JSON.stringify(value));
    } catch {
      /* если браузер запретил хранилище — просто работаем без сохранения */
    }
  },
};

const DEFAULT_USERS = [
  { name: 'Наиля', role: 'admin' },
  { name: 'Маша', role: 'student' },
  { name: 'Артём', role: 'student' },
];

const DEFAULT_TASKS = [
  {
    id: 1,
    subject: 'Математика',
    title: 'Сложение в пределах 20',
    text: 'Реши примеры из учебника на странице 34, номера 1–4.',
    deadline: inDays(2),
  },
  {
    id: 2,
    subject: 'Русский язык',
    title: 'Словарные слова',
    text: 'Выпиши 10 словарных слов и подчеркни безударные гласные.',
    deadline: inDays(3),
  },
  {
    id: 3,
    subject: 'Для малышей',
    title: 'Нарисуй осень',
    text: 'Нарисуй с родителями осеннее дерево и расскажи, какого цвета листья.',
    deadline: inDays(5),
  },
];

let users       = store.get('users', DEFAULT_USERS);
let tasks       = store.get('tasks', DEFAULT_TASKS);
let submissions = store.get('submissions', []);
let currentUser = store.get('currentUser', null);

function saveAll() {
  store.set('users', users);
  store.set('tasks', tasks);
  store.set('submissions', submissions);
  store.set('currentUser', currentUser);
}

function inDays(n) {
  const date = new Date();
  date.setDate(date.getDate() + n);
  return date.toISOString().slice(0, 10);   // формат 2026-12-25
}

/* ---------- 2. Полезные функции ---------- */

// Защита от «вредного» текста. Если ученик напишет в ответе
// <script>...</script>, без этой функции браузер выполнит его как код.
function escapeHtml(text) {
  return String(text)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function formatDate(isoDate) {
  return new Date(isoDate + 'T00:00:00').toLocaleDateString('ru-RU', {
    day: 'numeric',
    month: 'long',
  });
}

// Всплывающее уведомление в углу экрана
function toast(message) {
  const box = document.getElementById('toasts');
  const el = document.createElement('div');
  el.className = 'toast';
  el.textContent = message;
  box.appendChild(el);
  setTimeout(() => {
    el.classList.add('hide');
    el.addEventListener('animationend', () => el.remove());
  }, 2600);
}

const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

// Конфетти за правильные ответы и победы
function confetti(amount = 60) {
  if (reduceMotion) return;
  const colors = ['#F2A0A0', '#F6D77A', '#7CC8A8', '#B9A6E8', '#FF9F80'];
  for (let i = 0; i < amount; i++) {
    const piece = document.createElement('div');
    piece.className = 'confetti';
    piece.style.left = Math.random() * 100 + 'vw';
    piece.style.background = colors[Math.floor(Math.random() * colors.length)];
    piece.style.animationDuration = 1.8 + Math.random() * 1.6 + 's';
    piece.style.animationDelay = Math.random() * 0.4 + 's';
    piece.style.borderRadius = Math.random() > 0.5 ? '50%' : '2px';
    document.body.appendChild(piece);
    piece.addEventListener('animationend', () => piece.remove());
  }
}

// Перемешать массив (алгоритм Фишера — Йетса)
function shuffle(array) {
  const copy = [...array];
  for (let i = copy.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [copy[i], copy[j]] = [copy[j], copy[i]];
  }
  return copy;
}

/* ---------- 3. Красота и плавность ---------- */

// Шапка становится компактнее при прокрутке
const header = document.getElementById('header');
window.addEventListener('scroll', () => {
  header.classList.toggle('scrolled', window.scrollY > 20);
});

// Меню-«бургер» на телефоне
const burger = document.getElementById('burger');
const nav = document.getElementById('nav');
burger.addEventListener('click', () => {
  burger.classList.toggle('open');
  nav.classList.toggle('open');
});
nav.querySelectorAll('a').forEach((link) => {
  link.addEventListener('click', () => {
    burger.classList.remove('open');
    nav.classList.remove('open');
  });
});

// Блоки плавно появляются, когда до них доходит прокрутка
const revealObserver = new IntersectionObserver(
  (entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        entry.target.classList.add('visible');
        revealObserver.unobserve(entry.target);
      }
    });
  },
  { threshold: 0.15 }
);
document.querySelectorAll('.reveal').forEach((el) => revealObserver.observe(el));

// Подсветка пункта меню того раздела, который сейчас на экране
const sectionObserver = new IntersectionObserver(
  (entries) => {
    entries.forEach((entry) => {
      if (!entry.isIntersecting) return;
      nav.querySelectorAll('a').forEach((a) => {
        a.classList.toggle('active', a.getAttribute('href') === '#' + entry.target.id);
      });
    });
  },
  { rootMargin: '-45% 0px -50% 0px' }
);
document.querySelectorAll('main section[id]').forEach((s) => sectionObserver.observe(s));

// «Волна» от места нажатия на любой кнопке .btn
document.addEventListener('click', (event) => {
  const button = event.target.closest('.btn');
  if (!button || reduceMotion) return;
  const rect = button.getBoundingClientRect();
  const size = Math.max(rect.width, rect.height);
  const wave = document.createElement('span');
  wave.className = 'ripple';
  wave.style.width = wave.style.height = size + 'px';
  wave.style.left = event.clientX - rect.left - size / 2 + 'px';
  wave.style.top = event.clientY - rect.top - size / 2 + 'px';
  button.appendChild(wave);
  wave.addEventListener('animationend', () => wave.remove());
});

// Облачко учителя меняет фразы
const bubblePhrases = [
  'Сегодня новое задание по математике!',
  'Не забудь сдать домашку 😉',
  'Попробуй игру «Найди пару»!',
  'Какую книжку прочитаем на неделе?',
];
let bubbleIndex = 0;
const bubble = document.getElementById('bubble');
setInterval(() => {
  bubbleIndex = (bubbleIndex + 1) % bubblePhrases.length;
  bubble.style.opacity = 0;
  setTimeout(() => {
    bubble.textContent = bubblePhrases[bubbleIndex];
    bubble.style.opacity = 1;
  }, 300);
}, 5000);
bubble.style.transition = 'opacity .3s';

/* ---------- Модальные окна ---------- */
function openModal(id) {
  const modal = document.getElementById(id);
  modal.classList.add('open');
  modal.setAttribute('aria-hidden', 'false');
  const firstInput = modal.querySelector('input:not([type=hidden]), textarea');
  if (firstInput) setTimeout(() => firstInput.focus(), 150);
}
function closeModal(modal) {
  modal.classList.remove('open');
  modal.setAttribute('aria-hidden', 'true');
}
document.querySelectorAll('.modal').forEach((modal) => {
  modal.addEventListener('click', (event) => {
    // закрываем по крестику или по клику на тёмный фон
    if (event.target === modal || event.target.hasAttribute('data-close')) closeModal(modal);
  });
});
document.addEventListener('keydown', (event) => {
  if (event.key === 'Escape') document.querySelectorAll('.modal.open').forEach(closeModal);
});

/* ---------- 4. Вход и роли (ДЕМО) ---------- */
// ВАЖНО: это прототип. В браузере кто угодно может поменять localStorage
// и стать «админом». Настоящую проверку ролей будет делать сервер (Django).

const loginBtn = document.getElementById('loginBtn');
const userChip = document.getElementById('userChip');

function isAdmin() {
  return currentUser && currentUser.role === 'admin';
}

function updateAuthUI() {
  // если пользователя удалили или поменяли ему роль — обновляем данные о нём
  if (currentUser) {
    const fresh = users.find((u) => u.name === currentUser.name);
    currentUser = fresh || null;
  }
  document.body.classList.toggle('is-admin', isAdmin());
  userChip.textContent = currentUser
    ? (isAdmin() ? '👩‍🏫 ' : '🎒 ') + currentUser.name
    : '';
  loginBtn.textContent = currentUser ? 'Выйти' : 'Войти';
  renderHomework();
  if (isAdmin()) {
    renderSubmissions();
    renderUsers();
  }
  saveAll();
}

loginBtn.addEventListener('click', () => {
  if (currentUser) {
    toast('До встречи, ' + currentUser.name + '!');
    currentUser = null;
    updateAuthUI();
  } else {
    openModal('loginModal');
  }
});

document.getElementById('loginForm').addEventListener('submit', (event) => {
  event.preventDefault();
  const name = event.target.elements.name.value.trim();
  if (!name) return;

  let user = users.find((u) => u.name.toLowerCase() === name.toLowerCase());
  if (!user) {
    user = { name, role: 'student' };
    users.push(user);
  }
  currentUser = user;
  event.target.reset();
  closeModal(document.getElementById('loginModal'));
  updateAuthUI();
  toast(isAdmin() ? 'Вы вошли как учитель' : 'Привет, ' + user.name + '!');
});

/* ---------- 5. Домашние задания ---------- */
const SUBJECT_COLORS = {
  'Математика': '#2F5D50',
  'Русский язык': '#D97C7C',
  'Окружающий мир': '#3E9B6F',
  'Чтение': '#8C6BD6',
  'Для малышей': '#E8865F',
};

function renderHomework() {
  const list = document.getElementById('homeworkList');
  if (tasks.length === 0) {
    list.innerHTML = '<p class="empty">Заданий пока нет. Отдыхаем! 🎉</p>';
    return;
  }

  // сначала ближайшие по сроку
  const sorted = [...tasks].sort((a, b) => a.deadline.localeCompare(b.deadline));

  list.innerHTML = sorted
    .map((task) => {
      const done =
        currentUser &&
        submissions.some((s) => s.taskId === task.id && s.student === currentUser.name);
      const color = SUBJECT_COLORS[task.subject] || '#2F5D50';

      const action = done
        ? '<span class="task-done">✓ Сдано</span>'
        : `<button class="btn btn-small btn-green" data-submit="${task.id}">Сдать работу</button>`;
      const adminDelete = isAdmin()
        ? `<button class="btn btn-small btn-danger" data-delete="${task.id}">Удалить</button>`
        : '';

      return `
        <article class="task" style="--subject-color: ${color}">
          <div>
            <div class="task-meta">
              <span class="task-subject">${escapeHtml(task.subject)}</span>
              <span>до ${formatDate(task.deadline)}</span>
            </div>
            <h3>${escapeHtml(task.title)}</h3>
            <p>${escapeHtml(task.text)}</p>
          </div>
          <div class="task-actions">${action}${adminDelete}</div>
        </article>`;
    })
    .join('');
}

// Один обработчик на весь список (так называемое делегирование событий)
document.getElementById('homeworkList').addEventListener('click', (event) => {
  const submitBtn = event.target.closest('[data-submit]');
  const deleteBtn = event.target.closest('[data-delete]');

  if (submitBtn) {
    const task = tasks.find((t) => t.id === Number(submitBtn.dataset.submit));
    const form = document.getElementById('submitForm');
    form.taskId.value = task.id;
    form.student.value = currentUser ? currentUser.name : '';
    document.getElementById('submitTitle').textContent = 'Сдать: ' + task.title;
    openModal('submitModal');
  }

  if (deleteBtn && isAdmin()) {
    const id = Number(deleteBtn.dataset.delete);
    if (!confirm('Удалить это задание?')) return;
    tasks = tasks.filter((t) => t.id !== id);
    submissions = submissions.filter((s) => s.taskId !== id);
    saveAll();
    renderHomework();
    renderSubmissions();
    toast('Задание удалено');
  }
});

document.getElementById('submitForm').addEventListener('submit', (event) => {
  event.preventDefault();
  const form = event.target;
  const student = form.student.value.trim();
  const answer = form.answer.value.trim();
  if (!student || !answer) return;

  submissions.push({
    id: Date.now(),
    taskId: Number(form.taskId.value),
    student,
    answer,
    status: 'new',
    grade: '',
    date: new Date().toISOString(),
  });

  // если ученик сдаёт без входа — заодно «запоминаем» его
  if (!users.some((u) => u.name.toLowerCase() === student.toLowerCase())) {
    users.push({ name: student, role: 'student' });
  }

  saveAll();
  form.reset();
  closeModal(document.getElementById('submitModal'));
  renderHomework();
  if (isAdmin()) renderSubmissions();
  confetti(40);
  toast('Работа отправлена учителю!');
});

/* ---------- 6. Кабинет учителя ---------- */

// Вкладки
document.getElementById('adminTabs').addEventListener('click', (event) => {
  const tab = event.target.closest('.tab');
  if (!tab) return;
  document.querySelectorAll('#adminTabs .tab').forEach((t) => t.classList.remove('active'));
  document.querySelectorAll('#admin .tab-panel').forEach((p) => p.classList.remove('active'));
  tab.classList.add('active');
  document.getElementById(tab.dataset.tab).classList.add('active');
});

// Новое задание
const newTaskForm = document.getElementById('newTaskForm');
newTaskForm.deadline.value = inDays(7);
newTaskForm.addEventListener('submit', (event) => {
  event.preventDefault();
  if (!isAdmin()) return;
  const form = event.target;
  tasks.push({
    id: Date.now(),
    subject: form.subject.value,
    title: form.elements.title.value.trim(),
    text: form.elements.text.value.trim(),
    deadline: form.deadline.value,
  });
  saveAll();
  form.reset();
  form.deadline.value = inDays(7);
  renderHomework();
  toast('Задание опубликовано!');
});

// Сданные работы
function renderSubmissions() {
  const list = document.getElementById('subsList');
  const newCount = submissions.filter((s) => s.status === 'new').length;
  document.getElementById('subsBadge').textContent = newCount;

  if (submissions.length === 0) {
    list.innerHTML = '<p class="empty">Пока никто не сдал работу.</p>';
    return;
  }

  // новые — сверху
  const sorted = [...submissions].sort((a, b) =>
    a.status === b.status ? b.id - a.id : a.status === 'new' ? -1 : 1
  );

  list.innerHTML = sorted
    .map((sub) => {
      const task = tasks.find((t) => t.id === sub.taskId);
      const statusLabel =
        sub.status === 'new'
          ? '<span class="status status-new">Новая</span>'
          : `<span class="status status-checked">Проверено${sub.grade ? ': ' + escapeHtml(sub.grade) : ''}</span>`;
      const options = ['', '5', '4', '3', '2', '⭐ Молодец!']
        .map((g) => `<option value="${g}" ${g === sub.grade ? 'selected' : ''}>${g || 'Оценка'}</option>`)
        .join('');

      return `
        <div class="sub">
          <div class="sub-head">
            <span>🎒 ${escapeHtml(sub.student)} — ${escapeHtml(task ? task.title : 'Удалённое задание')}</span>
            ${statusLabel}
          </div>
          <div class="sub-answer">${escapeHtml(sub.answer)}</div>
          <div class="sub-controls">
            <select data-grade="${sub.id}">${options}</select>
            <button class="btn btn-small btn-green" data-check="${sub.id}">Отметить проверенной</button>
            <button class="btn btn-small btn-danger" data-remove-sub="${sub.id}">Удалить</button>
          </div>
        </div>`;
    })
    .join('');
}

document.getElementById('subsList').addEventListener('click', (event) => {
  if (!isAdmin()) return;
  const checkBtn = event.target.closest('[data-check]');
  const removeBtn = event.target.closest('[data-remove-sub]');

  if (checkBtn) {
    const id = Number(checkBtn.dataset.check);
    const sub = submissions.find((s) => s.id === id);
    const select = document.querySelector(`[data-grade="${id}"]`);
    sub.grade = select.value;
    sub.status = 'checked';
    saveAll();
    renderSubmissions();
    toast('Работа проверена');
  }

  if (removeBtn) {
    const id = Number(removeBtn.dataset.removeSub);
    submissions = submissions.filter((s) => s.id !== id);
    saveAll();
    renderSubmissions();
    renderHomework();
  }
});

// Пользователи и назначение админов
function renderUsers() {
  const list = document.getElementById('usersList');
  list.innerHTML = users
    .map((user, index) => {
      const admin = user.role === 'admin';
      const isMe = currentUser && currentUser.name === user.name;
      const roleBadge = admin
        ? '<span class="role role-admin">Админ</span>'
        : '<span class="role">Ученик</span>';
      const toggle = isMe
        ? '<span class="muted small">это вы</span>'
        : `<button class="btn btn-small ${admin ? 'btn-outline' : 'btn-green'}" data-role="${index}">
             ${admin ? 'Снять права админа' : 'Сделать админом'}
           </button>`;
      return `
        <div class="user-row">
          <span><b>${escapeHtml(user.name)}</b> ${roleBadge}</span>
          ${toggle}
        </div>`;
    })
    .join('');
}

document.getElementById('usersList').addEventListener('click', (event) => {
  const btn = event.target.closest('[data-role]');
  if (!btn || !isAdmin()) return;
  const user = users[Number(btn.dataset.role)];
  user.role = user.role === 'admin' ? 'student' : 'admin';
  saveAll();
  renderUsers();
  toast(user.role === 'admin' ? user.name + ' теперь админ' : user.name + ' больше не админ');
});

document.getElementById('addUserForm').addEventListener('submit', (event) => {
  event.preventDefault();
  if (!isAdmin()) return;
  const name = event.target.elements.name.value.trim();
  if (!name) return;
  if (users.some((u) => u.name.toLowerCase() === name.toLowerCase())) {
    toast('Такой пользователь уже есть');
    return;
  }
  users.push({ name, role: 'student' });
  saveAll();
  event.target.reset();
  renderUsers();
  toast('Пользователь добавлен');
});

/* ---------- 7. Игра «Найди пару» ---------- */
const MEMORY_EMOJI = ['🐶', '🐱', '🦊', '🐸', '🐼', '🐰'];
let memoryFirst = null;     // первая открытая карточка
let memoryLock = false;     // пока две карточки открыты — новые не открываем
let memoryMoves = 0;
let memoryMatched = 0;

function startMemory() {
  const grid = document.getElementById('memoryGrid');
  const deck = shuffle([...MEMORY_EMOJI, ...MEMORY_EMOJI]);   // каждая картинка дважды
  memoryFirst = null;
  memoryLock = false;
  memoryMoves = 0;
  memoryMatched = 0;
  document.getElementById('memoryMoves').textContent = 0;

  grid.innerHTML = deck
    .map(
      (emoji) => `
      <button class="memory-card" data-emoji="${emoji}" aria-label="Карточка">
        <span class="memory-face memory-back">?</span>
        <span class="memory-face memory-front">${emoji}</span>
      </button>`
    )
    .join('');
}

document.getElementById('memoryGrid').addEventListener('click', (event) => {
  const card = event.target.closest('.memory-card');
  if (!card || memoryLock || card === memoryFirst || card.classList.contains('matched')) return;

  card.classList.add('flipped');

  if (!memoryFirst) {
    memoryFirst = card;
    return;
  }

  memoryMoves++;
  document.getElementById('memoryMoves').textContent = memoryMoves;

  if (memoryFirst.dataset.emoji === card.dataset.emoji) {
    memoryFirst.classList.add('matched');
    card.classList.add('matched');
    memoryFirst = null;
    memoryMatched++;
    if (memoryMatched === MEMORY_EMOJI.length) {
      setTimeout(() => {
        confetti();
        toast(`Ура! Все пары найдены за ${memoryMoves} ходов`);
      }, 400);
    }
  } else {
    memoryLock = true;
    const first = memoryFirst;
    setTimeout(() => {
      first.classList.remove('flipped');
      card.classList.remove('flipped');
      memoryFirst = null;
      memoryLock = false;
    }, 800);
  }
});

document.getElementById('memoryRestart').addEventListener('click', startMemory);

/* ---------- 8. Игра «Сколько яблок?» ---------- */
const COUNT_ITEMS = ['🍎', '🍐', '🍓', '⭐', '🎈', '🐟'];
let countRight = 0;
let countScore = 0;

function newCountRound() {
  countRight = 1 + Math.floor(Math.random() * 9);   // от 1 до 9
  const item = COUNT_ITEMS[Math.floor(Math.random() * COUNT_ITEMS.length)];

  const items = document.getElementById('countItems');
  items.innerHTML = Array.from(
    { length: countRight },
    (_, i) => `<span style="animation-delay:${i * 0.06}s">${item}</span>`
  ).join('');

  // три варианта: правильный и два других
  const answers = new Set([countRight]);
  while (answers.size < 3) answers.add(1 + Math.floor(Math.random() * 9));

  document.getElementById('countAnswers').innerHTML = shuffle([...answers])
    .map((n) => `<button class="btn btn-outline" data-count="${n}">${n}</button>`)
    .join('');
}

document.getElementById('countAnswers').addEventListener('click', (event) => {
  const btn = event.target.closest('[data-count]');
  if (!btn) return;
  const hint = document.getElementById('countHint');

  if (Number(btn.dataset.count) === countRight) {
    countScore++;
    document.getElementById('countScore').textContent = countScore;
    hint.textContent = ['Молодец! 🎉', 'Правильно! 👍', 'Отлично! ⭐'][countScore % 3];
    if (countScore % 5 === 0) confetti(50);
    setTimeout(newCountRound, 700);
  } else {
    btn.classList.remove('wrong');
    void btn.offsetWidth;            // «перезапуск» анимации тряски
    btn.classList.add('wrong');
    hint.textContent = 'Попробуй ещё раз!';
  }
});

/* ---------- 9. Тесты ---------- */
const QUIZZES = {
  'Математика': [
    { q: 'Сколько будет 7 + 5?', options: ['11', '12', '13'], answer: 1 },
    { q: 'Какое число больше: 38 или 83?', options: ['38', '83', 'Они равны'], answer: 1 },
    { q: 'Сколько сантиметров в 1 метре?', options: ['10', '100', '1000'], answer: 1 },
    { q: '3 × 4 = ?', options: ['7', '12', '14'], answer: 1 },
    { q: 'Сколько углов у треугольника?', options: ['3', '4', '5'], answer: 0 },
  ],
  'Русский язык': [
    { q: 'Какое слово пишется с большой буквы?', options: ['город', 'москва', 'Москва'], answer: 2 },
    { q: 'Сколько гласных букв в русском алфавите?', options: ['6', '10', '33'], answer: 1 },
    { q: 'Выбери правильное написание:', options: ['жыраф', 'жираф', 'жераф'], answer: 1 },
    { q: 'Какое слово отвечает на вопрос «кто?»', options: ['кошка', 'стол', 'бежать'], answer: 0 },
    { q: 'Сколько слогов в слове «машина»?', options: ['2', '3', '4'], answer: 1 },
  ],
  'Окружающий мир': [
    { q: 'Какое время года наступает после зимы?', options: ['Осень', 'Весна', 'Лето'], answer: 1 },
    { q: 'Кто из этих животных — птица?', options: ['Летучая мышь', 'Пингвин', 'Дельфин'], answer: 1 },
    { q: 'Сколько дней в неделе?', options: ['5', '7', '10'], answer: 1 },
    { q: 'Какая планета — наш дом?', options: ['Марс', 'Земля', 'Венера'], answer: 1 },
    { q: 'Что нужно растениям, чтобы расти?', options: ['Только темнота', 'Свет и вода', 'Только песок'], answer: 1 },
  ],
};

let quizSubject = 'Математика';
let quizIndex = 0;
let quizCorrect = 0;

function renderQuizSubjects() {
  document.getElementById('quizSubjects').innerHTML = Object.keys(QUIZZES)
    .map(
      (name) =>
        `<button class="chip ${name === quizSubject ? 'active' : ''}" data-subject="${name}">${name}</button>`
    )
    .join('');
}

function startQuiz(subject) {
  quizSubject = subject;
  quizIndex = 0;
  quizCorrect = 0;
  renderQuizSubjects();
  document.getElementById('quizCard').classList.remove('hidden');
  document.getElementById('quizResult').classList.add('hidden');
  showQuestion();
}

function showQuestion() {
  const questions = QUIZZES[quizSubject];
  const current = questions[quizIndex];

  document.getElementById('quizProgress').style.width = (quizIndex / questions.length) * 100 + '%';
  document.getElementById('quizCounter').textContent = `Вопрос ${quizIndex + 1} из ${questions.length}`;
  document.getElementById('quizQuestion').textContent = current.q;
  document.getElementById('quizOptions').innerHTML = current.options
    .map((opt, i) => `<button class="quiz-option" data-option="${i}">${escapeHtml(opt)}</button>`)
    .join('');
}

document.getElementById('quizOptions').addEventListener('click', (event) => {
  const btn = event.target.closest('[data-option]');
  if (!btn || btn.disabled) return;

  const questions = QUIZZES[quizSubject];
  const right = questions[quizIndex].answer;
  const chosen = Number(btn.dataset.option);
  const all = document.querySelectorAll('.quiz-option');

  all.forEach((b) => (b.disabled = true));
  all[right].classList.add('correct');
  if (chosen === right) {
    quizCorrect++;
  } else {
    btn.classList.add('incorrect');
  }

  setTimeout(() => {
    quizIndex++;
    if (quizIndex < questions.length) {
      showQuestion();
    } else {
      showQuizResult();
    }
  }, 1000);
});

function showQuizResult() {
  const total = QUIZZES[quizSubject].length;
  document.getElementById('quizProgress').style.width = '100%';
  document.getElementById('quizCard').classList.add('hidden');
  document.getElementById('quizResult').classList.remove('hidden');

  let title = 'Хорошая попытка!';
  if (quizCorrect === total) title = 'Великолепно!';
  else if (quizCorrect >= total - 1) title = 'Отлично!';
  else if (quizCorrect >= total / 2) title = 'Неплохо!';

  document.getElementById('quizResultTitle').textContent = title;
  document.getElementById('quizResultText').textContent =
    `Правильных ответов: ${quizCorrect} из ${total}`;
  if (quizCorrect >= total - 1) confetti();
}

document.getElementById('quizSubjects').addEventListener('click', (event) => {
  const chip = event.target.closest('[data-subject]');
  if (chip) startQuiz(chip.dataset.subject);
});
document.getElementById('quizRestart').addEventListener('click', () => startQuiz(quizSubject));

/* ---------- 10. Книги ---------- */
const BOOKS = [
  { title: 'Муха-Цокотуха', author: 'Корней Чуковский', age: 'kids', emoji: '🪰', cover: '#FFD9C7', note: 'Весёлая сказка в стихах, которую легко запомнить.' },
  { title: 'Сказка о рыбаке и рыбке', author: 'Александр Пушкин', age: 'kids', emoji: '🐟', cover: '#D8F0E6', note: 'Классика: о жадности и о том, чего стоит просить.' },
  { title: 'Цветик-семицветик', author: 'Валентин Катаев', age: 'kids', emoji: '🌼', cover: '#FFF0B8', note: 'Добрая история про семь желаний.' },
  { title: 'Крокодил Гена и его друзья', author: 'Эдуард Успенский', age: '1-2', emoji: '🐊', cover: '#D8F0E6', note: 'Про дружбу Гены, Чебурашки и их приключения.' },
  { title: 'Денискины рассказы', author: 'Виктор Драгунский', age: '1-2', emoji: '👦', cover: '#E6DEFA', note: 'Смешные истории из жизни обычного мальчика.' },
  { title: 'Приключения Незнайки', author: 'Николай Носов', age: '1-2', emoji: '🎩', cover: '#FFD9C7', note: 'Коротышки из Цветочного города и их затеи.' },
  { title: 'Волшебник Изумрудного города', author: 'Александр Волков', age: '3-4', emoji: '🌪️', cover: '#D8F0E6', note: 'Путешествие Элли в волшебную страну.' },
  { title: 'Чук и Гек', author: 'Аркадий Гайдар', age: '3-4', emoji: '❄️', cover: '#DCE8F5', note: 'Зимнее путешествие двух братьев к папе в тайгу.' },
  { title: 'Тёплый хлеб', author: 'Константин Паустовский', age: '3-4', emoji: '🍞', cover: '#FFF0B8', note: 'Короткая и добрая сказка о совести и доброте.' },
];

const AGE_LABELS = { kids: 'Малышам', '1-2': '1–2 класс', '3-4': '3–4 класс' };

function renderBooks(filter = 'all') {
  const list = filter === 'all' ? BOOKS : BOOKS.filter((b) => b.age === filter);
  document.getElementById('booksGrid').innerHTML = list
    .map(
      (book, i) => `
      <article class="book" style="animation-delay:${i * 0.05}s">
        <div class="book-cover" style="--cover:${book.cover}">${book.emoji}</div>
        <div class="book-body">
          <h3>${book.title}</h3>
          <p class="book-author">${book.author}</p>
          <p>${book.note}</p>
          <span class="book-age">${AGE_LABELS[book.age]}</span>
        </div>
      </article>`
    )
    .join('');
}

document.getElementById('bookFilters').addEventListener('click', (event) => {
  const chip = event.target.closest('[data-age]');
  if (!chip) return;
  document.querySelectorAll('#bookFilters .chip').forEach((c) => c.classList.remove('active'));
  chip.classList.add('active');
  renderBooks(chip.dataset.age);
});

/* ---------- Запуск всего при загрузке страницы ---------- */
startMemory();
newCountRound();
startQuiz('Математика');
renderBooks();
updateAuthUI();
