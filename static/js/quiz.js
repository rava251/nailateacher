/* Прохождение теста. Вопросы приходят из Django через json_script. */
(() => {
  const root = document.getElementById('quiz');
  const questions = JSON.parse(document.getElementById('quiz-data').textContent);
  const stage = document.getElementById('quizStage');
  const resultBox = document.getElementById('quizResult');
  const progress = document.getElementById('quizProgress');
  const letters = ['А', 'Б', 'В', 'Г', 'Д', 'Е'];

  let index = 0, correct = 0, answers = {};

  function show() {
    const q = questions[index];
    progress.style.width = (index / questions.length) * 100 + '%';
    document.getElementById('quizCounter').textContent = `Вопрос ${index + 1} из ${questions.length}`;
    document.getElementById('quizQuestion').textContent = q.text;

    const options = document.getElementById('quizOptions');
    options.innerHTML = '';
    q.choices.forEach((choice, i) => {
      const btn = document.createElement('button');
      btn.className = 'quiz-option';
      btn.dataset.id = choice.id;
      btn.innerHTML = `<span class="letter">${letters[i] || i + 1}</span><span></span>`;
      btn.lastChild.textContent = choice.text;   // текст вставляем безопасно
      options.appendChild(btn);
    });
    stage.classList.remove('enter');
    void stage.offsetWidth;
    stage.classList.add('enter');
  }

  document.getElementById('quizOptions').addEventListener('click', (event) => {
    const btn = event.target.closest('.quiz-option');
    if (!btn || btn.disabled) return;
    const q = questions[index];
    const chosen = q.choices.find((c) => String(c.id) === btn.dataset.id);
    answers[q.id] = chosen.id;

    document.querySelectorAll('.quiz-option').forEach((b) => {
      b.disabled = true;
      const c = q.choices.find((x) => String(x.id) === b.dataset.id);
      if (c.correct) b.classList.add('correct');
    });
    if (chosen.correct) correct++;
    else btn.classList.add('incorrect');

    setTimeout(() => {
      index++;
      if (index < questions.length) show();
      else finish();
    }, 1100);
  });

  async function finish() {
    progress.style.width = '100%';
    stage.classList.add('hidden');
    resultBox.classList.remove('hidden');

    const total = questions.length;
    let title = 'Хорошая попытка!';
    if (correct === total) title = 'Великолепно!';
    else if (correct >= total - 1) title = 'Отлично!';
    else if (correct >= total / 2) title = 'Неплохо!';
    document.getElementById('quizResultTitle').textContent = title;
    document.getElementById('quizResultScore').textContent = `${correct} из ${total}`;
    if (correct >= total - 1 && window.confetti) window.confetti(90);

    const note = document.getElementById('quizResultNote');
    if (root.dataset.loggedIn !== '1') {
      note.textContent = 'Войди в аккаунт, чтобы результаты сохранялись в дневнике.';
      return;
    }
    try {
      const csrf = document.querySelector('[name=csrfmiddlewaretoken]').value;
      const response = await fetch(root.dataset.submitUrl, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrf },
        body: JSON.stringify({ answers }),
      });
      const data = await response.json();
      note.textContent = data.saved ? 'Результат сохранён в твоём дневнике ✓' : '';
    } catch {
      note.textContent = 'Не получилось сохранить результат — проверь интернет.';
    }
  }

  document.getElementById('quizRestart').addEventListener('click', () => {
    index = 0; correct = 0; answers = {};
    resultBox.classList.add('hidden');
    stage.classList.remove('hidden');
    show();
  });

  if (questions.length) show();
  else stage.innerHTML = '<p class="muted">В этом тесте пока нет вопросов.</p>';
})();
