/* =========================================================
   Класс Наили — общие анимации и интерактив для всех страниц
   ========================================================= */
(() => {
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const canHover = window.matchMedia('(hover: hover)').matches;

  /* ---------- Шапка: прячется при прокрутке вниз, появляется при прокрутке вверх ---------- */
  const header = document.getElementById('header');
  let lastY = window.scrollY;
  window.addEventListener('scroll', () => {
    const y = window.scrollY;
    const menuOpen = document.getElementById('nav')?.classList.contains('open');
    header.classList.toggle('hide', y > lastY && y > 200 && !menuOpen);
    lastY = y;
  }, { passive: true });

  /* ---------- Мобильное меню ---------- */
  const burger = document.getElementById('burger');
  const nav = document.getElementById('nav');
  burger?.addEventListener('click', () => {
    burger.classList.toggle('open');
    nav.classList.toggle('open');
  });
  document.addEventListener('click', (e) => {
    if (nav?.classList.contains('open') && !e.target.closest('#nav, #burger')) {
      burger.classList.remove('open');
      nav.classList.remove('open');
    }
  });

  /* ---------- Заголовок «собирается» по словам ---------- */
  document.querySelectorAll('.split').forEach((el) => {
    let index = 0;
    const wrap = (node) => {
      if (node.nodeType === Node.TEXT_NODE) {
        const frag = document.createDocumentFragment();
        // делим только по обычным пробелам: неразрывный пробел (&nbsp;) склеивает слова
        node.textContent.split(/([ \t\n\r]+)/).forEach((part) => {
          if (!part) return;
          if (/^[ \t\n\r]+$/.test(part)) {
            frag.appendChild(document.createTextNode(' '));
            return;
          }
          const word = document.createElement('span');
          word.className = 'word';
          const inner = document.createElement('span');
          inner.textContent = part;
          inner.style.animationDelay = (0.1 + index++ * 0.08) + 's';
          word.appendChild(inner);
          frag.appendChild(word);
        });
        node.replaceWith(frag);
      } else {
        [...node.childNodes].forEach(wrap);
      }
    };
    [...el.childNodes].forEach(wrap);
  });

  /* ---------- Плавное появление блоков при прокрутке ---------- */
  const revealEls = document.querySelectorAll('.reveal');
  const observer = new IntersectionObserver((entries) => {
    // соседние блоки появляются «лесенкой», с небольшой задержкой
    let i = 0;
    entries.forEach((entry) => {
      if (!entry.isIntersecting) return;
      const el = entry.target;
      el.style.setProperty('--delay', (i++ * 0.08) + 's');
      el.classList.add('visible');
      observer.unobserve(el);
      // когда анимация закончилась — убираем класс, чтобы вернуть элементу его «родные» переходы
      setTimeout(() => {
        el.classList.remove('reveal', 'visible');
        el.style.removeProperty('--delay');
      }, 1200 + i * 80);
    });
  }, { threshold: 0.12, rootMargin: '0px 0px -40px 0px' });
  revealEls.forEach((el) => observer.observe(el));

  /* ---------- Счётчики: числа «набегают» от 0 ---------- */
  const counters = document.querySelectorAll('[data-count]');
  const countObserver = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (!entry.isIntersecting) return;
      const el = entry.target;
      const target = Number(el.dataset.count) || 0;
      countObserver.unobserve(el);
      if (reduceMotion || target === 0) { el.textContent = target; return; }
      const start = performance.now();
      const duration = 1200;
      const tick = (now) => {
        const p = Math.min((now - start) / duration, 1);
        const eased = 1 - Math.pow(1 - p, 3);
        el.textContent = Math.round(target * eased);
        if (p < 1) requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
    });
  }, { threshold: 0.5 });
  counters.forEach((el) => countObserver.observe(el));

  /* ---------- «Магнитные» кнопки: слегка тянутся за курсором ---------- */
  if (canHover && !reduceMotion) {
    document.querySelectorAll('.magnetic').forEach((btn) => {
      btn.addEventListener('mousemove', (e) => {
        const r = btn.getBoundingClientRect();
        const x = (e.clientX - r.left - r.width / 2) * 0.25;
        const y = (e.clientY - r.top - r.height / 2) * 0.35;
        btn.style.transform = `translate(${x}px, ${y}px)`;
      });
      btn.addEventListener('mouseleave', () => { btn.style.transform = ''; });
    });

    /* ---------- Наклон карточек в 3D за курсором ---------- */
    document.querySelectorAll('.tilt').forEach((card) => {
      card.addEventListener('mousemove', (e) => {
        if (card.classList.contains('reveal')) return;
        const r = card.getBoundingClientRect();
        const px = (e.clientX - r.left) / r.width - 0.5;
        const py = (e.clientY - r.top) / r.height - 0.5;
        card.style.transition = 'transform .15s ease-out, box-shadow .4s';
        card.style.transform = `perspective(900px) rotateX(${-py * 7}deg) rotateY(${px * 9}deg) translateY(-4px)`;
      });
      card.addEventListener('mouseleave', () => {
        card.style.transition = 'transform .6s cubic-bezier(.22,1,.36,1), box-shadow .4s';
        card.style.transform = '';
      });
    });

    /* ---------- Мягкая подсветка за курсором ---------- */
    const glow = document.querySelector('.cursor-glow');
    let gx = -500, gy = -500, tx = -500, ty = -500;
    window.addEventListener('mousemove', (e) => { tx = e.clientX; ty = e.clientY; }, { passive: true });
    const follow = () => {
      gx += (tx - gx) * 0.12;
      gy += (ty - gy) * 0.12;
      glow?.style.setProperty('--x', gx + 'px');
      glow?.style.setProperty('--y', gy + 'px');
      requestAnimationFrame(follow);
    };
    follow();

    /* ---------- Параллакс пятен на первом экране ---------- */
    const parallax = document.querySelectorAll('[data-parallax]');
    if (parallax.length) {
      window.addEventListener('scroll', () => {
        const y = window.scrollY;
        parallax.forEach((el) => {
          el.style.transform = `translate3d(0, ${y * Number(el.dataset.parallax)}px, 0)`;
        });
      }, { passive: true });
    }
  }

  /* ---------- «Волна» от нажатия на кнопку ---------- */
  document.addEventListener('pointerdown', (e) => {
    const btn = e.target.closest('.btn');
    if (!btn || reduceMotion) return;
    const r = btn.getBoundingClientRect();
    const size = Math.max(r.width, r.height);
    const wave = document.createElement('span');
    wave.className = 'ripple';
    wave.style.cssText = `width:${size}px;height:${size}px;left:${e.clientX - r.left - size / 2}px;top:${e.clientY - r.top - size / 2}px`;
    btn.appendChild(wave);
    wave.addEventListener('animationend', () => wave.remove());
  });

  /* ---------- Уведомления исчезают сами ---------- */
  document.querySelectorAll('.toast').forEach((toast, i) => {
    setTimeout(() => {
      toast.classList.add('hide');
      toast.addEventListener('animationend', () => toast.remove());
    }, 3500 + i * 400);
  });

  /* ---------- Подтверждение перед удалением ---------- */
  document.querySelectorAll('form[data-confirm]').forEach((form) => {
    form.addEventListener('submit', (e) => {
      if (!confirm(form.dataset.confirm)) e.preventDefault();
    });
  });

  /* ---------- Фильтр без перезагрузки (книжная полка) ---------- */
  document.querySelectorAll('[data-filter-group]').forEach((group) => {
    const target = document.querySelector(`[data-filter-target="${group.dataset.filterGroup}"]`);
    group.addEventListener('click', (e) => {
      const chip = e.target.closest('[data-filter]');
      if (!chip || !target) return;
      group.querySelectorAll('.chip').forEach((c) => c.classList.toggle('active', c === chip));
      const value = chip.dataset.filter;
      const update = () => target.querySelectorAll('[data-filter-item]').forEach((item) => {
        item.classList.toggle('filtered-out', value !== 'all' && item.dataset.filterItem !== value);
      });
      // плавная перестановка карточек, если браузер умеет View Transitions
      if (document.startViewTransition && !reduceMotion) document.startViewTransition(update);
      else update();
    });
  });

  /* ---------- Облачко учителя меняет фразы ---------- */
  const speech = document.getElementById('speech');
  if (speech) {
    const phrases = ['Сегодня новое задание!', 'Не забудь сдать домашку 😉', 'Попробуй игру «Найди пару»', 'Какую книжку прочитаем?', 'Ты молодец! ⭐'];
    let i = 0;
    setInterval(() => {
      i = (i + 1) % phrases.length;
      speech.classList.add('swap');
      setTimeout(() => { speech.textContent = phrases[i]; speech.classList.remove('swap'); }, 300);
    }, 4500);
  }

  /* ---------- Конфетти (используют игры и тесты) ---------- */
  window.confetti = (amount = 70) => {
    if (reduceMotion) return;
    const colors = ['#F2A0A0', '#F6D77A', '#7CC8A8', '#B9A6E8', '#FF9F80', '#2F5D50'];
    for (let i = 0; i < amount; i++) {
      const piece = document.createElement('div');
      piece.className = 'confetti';
      piece.style.left = Math.random() * 100 + 'vw';
      piece.style.background = colors[i % colors.length];
      piece.style.setProperty('--drift', (Math.random() * 200 - 100) + 'px');
      piece.style.animationDuration = 2 + Math.random() * 1.5 + 's';
      piece.style.animationDelay = Math.random() * 0.4 + 's';
      piece.style.borderRadius = Math.random() > 0.5 ? '50%' : '3px';
      document.body.appendChild(piece);
      piece.addEventListener('animationend', () => piece.remove());
    }
  };
})();
