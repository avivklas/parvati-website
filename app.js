// ============================================================================
// Parvati Brewing Co. — Interactive Frontend Logic
// Handles: Hebrew (RTL) / English (LTR) switch, Hero 330ml Showcase,
// Filterable 8-Beer Specimen Grid, Can Inspector Modal (3D Can <-> Full Label)
// ============================================================================

(function () {
  'use strict';

  const { beers, i18n, contact } = window.PARVATI_DATA;

  let currentLang = localStorage.getItem('parvati_lang') || 'he';
  if (currentLang !== 'he' && currentLang !== 'en') currentLang = 'he';

  let currentHeroIdx = 0;
  let currentFilter = 'all';
  let currentModalIdx = null;
  let modalViewMode = 'can'; // 'can' | 'label'
  let heroTimer = null;

  // ── DOM References ─────────────────────────────────────────────────────────
  const $ = (id) => document.getElementById(id);

  const heroCanImg = $('heroCanImg');
  const heroCounter = $('heroCounter');
  const heroBeerName = $('heroBeerName');
  const heroBeerDot = $('heroBeerDot');
  const heroBeerStyle = $('heroBeerStyle');
  const heroCanStage = $('heroCanStage');
  const specimenStripGrid = $('specimenStripGrid');
  const beersGrid = $('beersGrid');
  const filterBar = $('filterBar');

  const modalBackdrop = $('modalBackdrop');
  const modalStage = $('modalStage');
  const modalCanImg = $('modalCanImg');
  const modalLabelImg = $('modalLabelImg');
  const modalFootText = $('modalFootText');
  const modalNum = $('modalNum');
  const modalName = $('modalName');
  const modalStyle = $('modalStyle');
  const modalSpecStyleVal = $('modalSpecStyleVal');
  const modalSpecAbvVal = $('modalSpecAbvVal');
  const modalSpecVolVal = $('modalSpecVolVal');
  const modalDesc = $('modalDesc');
  const modalNotes = $('modalNotes');
  const viewCanBtn = $('viewCanBtn');
  const viewLabelBtn = $('viewLabelBtn');

  // ── Language Engine (RTL Hebrew <-> LTR English) ───────────────────────────
  function applyLanguage(lang) {
    currentLang = lang;
    localStorage.setItem('parvati_lang', lang);

    const t = i18n[lang];
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === 'he' ? 'rtl' : 'ltr';
    document.title = t.metaTitle;

    const metaDesc = document.querySelector('meta[name="description"]');
    if (metaDesc) metaDesc.setAttribute('content', t.metaDesc);

    // Toggle active buttons
    document.querySelectorAll('.lang-btn').forEach((btn) => {
      const isAct = btn.dataset.lang === lang;
      btn.classList.toggle('active', isAct);
      btn.setAttribute('aria-pressed', String(isAct));
    });

    // Simple text nodes
    document.querySelectorAll('[data-i18n]').forEach((el) => {
      const key = el.dataset.i18n;
      if (t[key] !== undefined) el.textContent = t[key];
    });

    // Rich HTML nodes (trusted static strings from data.js)
    document.querySelectorAll('[data-i18n-html]').forEach((el) => {
      const key = el.dataset.i18nHtml;
      if (t[key] !== undefined) el.innerHTML = t[key];
    });

    // Hero specs strip
    const specStrip = $('heroSpecStrip');
    if (specStrip) {
      specStrip.innerHTML = t.heroSpecs
        .map((s) => `<span>${s}</span>`)
        .join('<span class="spec-dot" aria-hidden="true">·</span>');
    }

    // Story facts
    const factsWrap = $('storyFacts');
    if (factsWrap) {
      factsWrap.innerHTML = t.facts
        .map(
          (f) => `
          <div class="fact-row">
            <div class="fact-num">${f.num}</div>
            <p class="fact-label">${f.label}</p>
          </div>`
        )
        .join('');
    }

    // Filter button labels
    filterBar.querySelectorAll('.filter-btn').forEach((btn) => {
      const fKey = btn.dataset.filter;
      if (t.filters[fKey]) btn.textContent = t.filters[fKey];
    });

    // Re-render dynamic beer views
    renderBeersGrid();
    updateHeroDisplay(currentHeroIdx, false);
    if (currentModalIdx !== null) {
      renderModalContent(currentModalIdx);
    }
  }

  // ── Hero 330ml Can Showcase ────────────────────────────────────────────────
  function renderSpecimenStrip() {
    specimenStripGrid.innerHTML = beers
      .map(
        (b, idx) => `
        <button class="strip-item${idx === currentHeroIdx ? ' active' : ''}" data-idx="${idx}" type="button">
          <span class="strip-item-name">${b.name}</span>
          <span class="strip-item-sub" dir="ltr">${b.abv} · ${b.style.split(' ')[0]}</span>
        </button>`
      )
      .join('');

    specimenStripGrid.querySelectorAll('.strip-item').forEach((btn) => {
      btn.addEventListener('click', () => {
        const idx = Number(btn.dataset.idx);
        updateHeroDisplay(idx, true);
        resetHeroAutoCycle();
      });
    });
  }

  function updateHeroDisplay(idx, animate = true) {
    currentHeroIdx = (idx + beers.length) % beers.length;
    const b = beers[currentHeroIdx];

    specimenStripGrid.querySelectorAll('.strip-item').forEach((el, i) => {
      el.classList.toggle('active', i === currentHeroIdx);
    });

    heroCounter.textContent = `${b.num} / 0${beers.length}`;
    heroBeerName.textContent = b.name;
    heroBeerDot.style.backgroundColor = b.accent;
    heroBeerStyle.textContent = `${b.style} · ${b.abv} · ${b.volume}`;

    if (animate && heroCanImg.getAttribute('src') !== b.canImage) {
      heroCanImg.classList.add('is-swapping');
      window.setTimeout(() => {
        heroCanImg.src = b.canImage;
        heroCanImg.alt = `${b.name} — ${b.style} ${b.abv} 330ml can`;
        heroCanImg.classList.remove('is-swapping');
      }, 170);
    } else {
      heroCanImg.src = b.canImage;
      heroCanImg.alt = `${b.name} — ${b.style} ${b.abv} 330ml can`;
    }
  }

  function resetHeroAutoCycle() {
    if (heroTimer) clearInterval(heroTimer);
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    heroTimer = setInterval(() => {
      if (currentModalIdx === null) {
        updateHeroDisplay(currentHeroIdx + 1, true);
      }
    }, 6500);
  }

  // Subtle tactile mouse tilt on hero 330ml can
  function setupHeroTilt() {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    heroCanStage.addEventListener('mousemove', (e) => {
      const rect = heroCanStage.getBoundingClientRect();
      const nx = (e.clientX - rect.left) / rect.width - 0.5;
      const ny = (e.clientY - rect.top) / rect.height - 0.5;
      heroCanImg.style.transform = `translateY(-6px) rotate(${nx * 4.5}deg) translate(${nx * 6}px, ${ny * 4}px)`;
    });
    heroCanStage.addEventListener('mouseleave', () => {
      heroCanImg.style.transform = '';
    });
  }

  // ── 8-Beer Specimen Grid ───────────────────────────────────────────────────
  function renderBeersGrid() {
    const t = i18n[currentLang];
    const arrowChar = currentLang === 'he' ? '←' : '→';
    const visible =
      currentFilter === 'all'
        ? beers
        : beers.filter((b) => b.category === currentFilter);

    beersGrid.innerHTML = visible
      .map((b) => {
        const fullIndex = beers.findIndex((x) => x.id === b.id);
        return `
        <article class="beer-card" data-beer-idx="${fullIndex}" tabindex="0" role="button" aria-label="${b.name} — ${b.style} ${b.abv}">
          <div class="beer-card-top" dir="ltr">
            <span>NO. ${b.num}</span>
            <span class="beer-abv-tag">${b.abv} · ${b.volume}</span>
          </div>
          <div class="beer-can-box">
            <div class="beer-can-shadow" aria-hidden="true"></div>
            <img class="beer-can-img" src="${b.canImage}" alt="${b.name} ${b.style} 330ml can" loading="lazy" width="840" height="1160">
          </div>
          <div class="beer-card-body">
            <div class="beer-card-title-row">
              <span class="beer-dot" style="background:${b.accent};border-color:rgba(0,0,0,0.12)" aria-hidden="true"></span>
              <h3 class="beer-card-name">${b.name}</h3>
            </div>
            <div class="beer-card-style" dir="ltr">${b.style}</div>
            <p class="beer-card-desc">${b.desc[currentLang]}</p>
            <div class="beer-card-footer">
              <span class="beer-card-cta">
                <span>${t.cardInspect}</span>
                <span aria-hidden="true">${arrowChar}</span>
              </span>
            </div>
          </div>
        </article>`;
      })
      .join('');

    beersGrid.querySelectorAll('.beer-card').forEach((card) => {
      const open = () => openModal(Number(card.dataset.beerIdx));
      card.addEventListener('click', open);
      card.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          open();
        }
      });
    });
  }

  // ── Can Inspector Modal ────────────────────────────────────────────────────
  function setModalView(mode) {
    modalViewMode = mode;
    const t = i18n[currentLang];
    modalStage.classList.toggle('show-label', mode === 'label');
    viewCanBtn.classList.toggle('active', mode === 'can');
    viewLabelBtn.classList.toggle('active', mode === 'label');
    modalFootText.textContent = mode === 'can' ? t.modalFootCan : t.modalFootLabel;
  }

  function renderModalContent(idx) {
    const b = beers[idx];
    const t = i18n[currentLang];

    modalNum.textContent = `PARVATI · NO. ${b.num} / 0${beers.length}`;
    modalName.textContent = b.name;
    modalStyle.textContent = b.style;
    modalSpecStyleVal.textContent = b.style;
    modalSpecAbvVal.textContent = b.abv;
    modalSpecVolVal.textContent = b.volume;
    modalDesc.textContent = b.desc[currentLang];
    modalNotes.innerHTML = b.notes[currentLang]
      .map((note) => `<span class="note-tag">${note}</span>`)
      .join('');

    modalCanImg.src = b.canImage;
    modalCanImg.alt = `${b.name} 330ml can`;
    modalLabelImg.src = b.labelImage;
    modalLabelImg.alt = `${b.name} full wrap label illustration`;

    setModalView(modalViewMode);

    // Update WhatsApp link with beer name
    const waText =
      currentLang === 'he'
        ? encodeURIComponent(`היי פרוואטי! יש לכם במקרה פחיות של ${b.name} קרות במקרר?`)
        : encodeURIComponent(`Hey Parvati! Do you happen to have ${b.name} cans cold in the fridge?`);
    const modalWa = $('modalWaBtn');
    if (modalWa) modalWa.href = `${contact.whatsappHref}?text=${waText}`;
  }

  function openModal(idx) {
    currentModalIdx = (idx + beers.length) % beers.length;
    modalViewMode = 'can';
    renderModalContent(currentModalIdx);
    modalBackdrop.classList.add('open');
    modalBackdrop.setAttribute('aria-hidden', 'false');
    document.body.style.overflow = 'hidden';
    $('modalCloseBtn').focus();
  }

  function closeModal() {
    currentModalIdx = null;
    modalBackdrop.classList.remove('open');
    modalBackdrop.setAttribute('aria-hidden', 'true');
    document.body.style.overflow = '';
  }

  // ── Scroll Reveal Observer ─────────────────────────────────────────────────
  function setupScrollReveal() {
    const els = document.querySelectorAll('.reveal');
    if (!('IntersectionObserver' in window)) {
      els.forEach((el) => el.classList.add('is-visible'));
      return;
    }
    const io = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add('is-visible');
            io.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.1 }
    );
    els.forEach((el) => io.observe(el));
  }

  // ── Event Wiring ───────────────────────────────────────────────────────────
  function init() {
    // Language switcher
    document.querySelectorAll('.lang-btn').forEach((btn) => {
      btn.addEventListener('click', () => applyLanguage(btn.dataset.lang));
    });

    // Hero arrows & inspect
    $('heroPrevBtn').addEventListener('click', () => {
      updateHeroDisplay(currentHeroIdx - 1, true);
      resetHeroAutoCycle();
    });
    $('heroNextBtn').addEventListener('click', () => {
      updateHeroDisplay(currentHeroIdx + 1, true);
      resetHeroAutoCycle();
    });
    $('heroInspectBtn').addEventListener('click', () => openModal(currentHeroIdx));
    heroCanStage.addEventListener('click', () => openModal(currentHeroIdx));

    // Filter tabs
    filterBar.querySelectorAll('.filter-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        currentFilter = btn.dataset.filter;
        filterBar.querySelectorAll('.filter-btn').forEach((b) => {
          b.classList.toggle('active', b === btn);
        });
        renderBeersGrid();
      });
    });

    // Modal controls
    $('modalCloseBtn').addEventListener('click', closeModal);
    modalBackdrop.addEventListener('click', (e) => {
      if (e.target === modalBackdrop) closeModal();
    });
    viewCanBtn.addEventListener('click', () => setModalView('can'));
    viewLabelBtn.addEventListener('click', () => setModalView('label'));
    $('modalPrevBtn').addEventListener('click', () => {
      if (currentModalIdx !== null) {
        currentModalIdx = (currentModalIdx - 1 + beers.length) % beers.length;
        renderModalContent(currentModalIdx);
      }
    });
    $('modalNextBtn').addEventListener('click', () => {
      if (currentModalIdx !== null) {
        currentModalIdx = (currentModalIdx + 1) % beers.length;
        renderModalContent(currentModalIdx);
      }
    });

    // Keyboard navigation
    document.addEventListener('keydown', (e) => {
      if (currentModalIdx === null) return;
      if (e.key === 'Escape') closeModal();
      if (e.key === 'ArrowRight') {
        const delta = currentLang === 'he' ? -1 : 1;
        currentModalIdx = (currentModalIdx + delta + beers.length) % beers.length;
        renderModalContent(currentModalIdx);
      }
      if (e.key === 'ArrowLeft') {
        const delta = currentLang === 'he' ? 1 : -1;
        currentModalIdx = (currentModalIdx + delta + beers.length) % beers.length;
        renderModalContent(currentModalIdx);
      }
    });

    // Mobile drawer
    const menuBtn = $('menuToggleBtn');
    const mobileNav = $('mobileNav');
    menuBtn.addEventListener('click', () => {
      const open = mobileNav.classList.toggle('open');
      menuBtn.setAttribute('aria-expanded', String(open));
    });
    mobileNav.querySelectorAll('a').forEach((a) => {
      a.addEventListener('click', () => {
        mobileNav.classList.remove('open');
        menuBtn.setAttribute('aria-expanded', 'false');
      });
    });

    renderSpecimenStrip();
    applyLanguage(currentLang);
    setupHeroTilt();
    setupScrollReveal();
    resetHeroAutoCycle();
  }

  document.addEventListener('DOMContentLoaded', init);
})();
