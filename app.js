/* 전두 유니버스 윈도우 달력 — 웹앱 (외부 라이브러리 없음) */
(() => {
  'use strict';

  const D = window.JEONDU_DATA;
  if (!D) { console.error('calendar-data.js 를 먼저 불러 주세요.'); return; }

  const STORE_KEY = 'jeondu-window-calendar-v1';
  const DOW = ['일', '월', '화', '수', '목', '금', '토'];
  const LUNAR = D.lunarMonths; // [yyyymmdd, lunarMonth, isLeap]
  const HOLIDAYS = D.holidays;
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
  const byId = id => document.getElementById(id);
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  /* ── 날짜 도우미 ───────────────────────────── */
  const pad2 = n => String(n).padStart(2, '0');
  const ymd = (y, m, d) => `${y}-${pad2(m)}-${pad2(d)}`;
  const dateFromYmd = s => { const [y, m, d] = s.split('-').map(Number); return new Date(y, m - 1, d); };
  const toYmd = dt => ymd(dt.getFullYear(), dt.getMonth() + 1, dt.getDate());
  const todayStr = () => toYmd(new Date());
  const ymdInt = s => Number(s.replace(/-/g, ''));
  const diffDays = (aStr, bStr) => {
    const [ay, am, ad] = aStr.split('-').map(Number);
    const [by, bm, bd] = bStr.split('-').map(Number);
    return Math.round((Date.UTC(ay, am - 1, ad) - Date.UTC(by, bm - 1, bd)) / 86400000);
  };
  const addDaysStr = (s, n) => { const d = dateFromYmd(s); d.setDate(d.getDate() + n); return toYmd(d); };
  const fmtDateKo = s => { const d = dateFromYmd(s); return `${d.getFullYear()}년 ${d.getMonth() + 1}월 ${d.getDate()}일 (${DOW[d.getDay()]})`; };
  const uid = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 7);

  const MIN_MONTH = D.range.min[0] * 12 + (D.range.min[1] - 1);
  const MAX_MONTH = D.range.max[0] * 12 + (D.range.max[1] - 1);
  const monthIdx = (y, m) => y * 12 + (m - 1);

  /* ── 음력 ──────────────────────────────────── */
  function lunarFor(dateStr) {
    if (!dateStr) return null;
    const key = ymdInt(dateStr);
    if (key < LUNAR[0][0]) return null;
    let cur = null;
    for (let i = 0; i < LUNAR.length; i++) {
      if (LUNAR[i][0] <= key) cur = LUNAR[i]; else break;
    }
    if (!cur) return null;
    const sy = Math.floor(cur[0] / 10000), sm = Math.floor(cur[0] / 100) % 100, sd = cur[0] % 100;
    const day = diffDays(dateStr, ymd(sy, sm, sd)) + 1;
    if (day < 1 || day > 30) return null;
    return { month: cur[1], day, leap: !!cur[2] };
  }
  const lunarShort = info => !info ? '' : (info.day === 1 ? `${info.leap ? '윤' : ''}${info.month}월` : String(info.day));
  const lunarFull = info => !info ? '' : `음력 ${info.leap ? '윤' : ''}${info.month}월 ${info.day}일`;
  const lunarMonthName = info => !info ? '' : `음력 ${info.leap ? '윤' : ''}${info.month}월`;

  function nowAmPm(date) {
    let h = date.getHours();
    const ampm = h < 12 ? '오전' : '오후';
    h = h % 12; if (h === 0) h = 12;
    return { ampm, h, m: pad2(date.getMinutes()) };
  }

  /* ── 상태 ──────────────────────────────────── */
  function defaultDdays() {
    const t = todayStr();
    const ty = dateFromYmd(t).getFullYear();
    let xmas = `${ty}-12-25`;
    if (xmas < t) xmas = `${ty + 1}-12-25`;
    const list = [{ id: uid(), title: '크리스마스', date: xmas }];
    const ny = `${ty + 1}-01-01`;
    if (ny >= '2026-01-01' && ny <= '2028-12-31') list.push({ id: uid(), title: `${ty + 1}년 새해`, date: ny });
    return list;
  }
  function defaultTodos() {
    return [
      { id: uid(), text: '캐릭터 스킨 구경하기', done: false },
      { id: uid(), text: 'D-day 하나 추가해 보기', done: false },
      { id: uid(), text: '집중 타이머 25분 시작해 보기', done: false },
    ];
  }

  function loadState() {
    let saved = null;
    try { saved = JSON.parse(localStorage.getItem(STORE_KEY) || 'null'); } catch (e) { saved = null; }
    const firstRun = !saved;
    saved = saved && typeof saved === 'object' ? saved : {};
    const state = {
      skin: typeof saved.skin === 'string' ? saved.skin : 'jeondu',
      dark: !!saved.dark,
      custom: Object.assign({ bg: '#FFF1C9', accent: '#F5B841', image: null }, saved.custom || {}),
      collapsed: Object.assign({ dday: false, todo: false, timer: true, alarm: true, skin: true }, saved.collapsed || {}),
      ddays: Array.isArray(saved.ddays) ? saved.ddays : defaultDdays(),
      todos: saved.todos && typeof saved.todos === 'object' ? saved.todos : {},
      reminders: Array.isArray(saved.reminders) ? saved.reminders : [],
      timerPrefs: Object.assign({ mode: 25, customMin: 15 }, saved.timerPrefs || {}),
    };
    if (!Array.isArray(state.todos[todayStr()])) state.todos[todayStr()] = firstRun ? defaultTodos() : [];
    if (!D.characters.some(c => c.id === state.skin) && state.skin !== 'custom') state.skin = 'jeondu';
    return state;
  }

  const state = loadState();
  const timer = { mode: state.timerPrefs.mode, customMin: state.timerPrefs.customMin, total: 0, remaining: 0, running: false, endAt: null };
  const appEl = byId('app');
  const htmlEl = document.documentElement;

  let view = (() => {
    const t = dateFromYmd(todayStr());
    let idx = monthIdx(t.getFullYear(), t.getMonth() + 1);
    if (idx < MIN_MONTH) idx = MIN_MONTH;
    if (idx > MAX_MONTH) idx = MAX_MONTH;
    return { y: Math.floor(idx / 12), m: (idx % 12) + 1 };
  })();
  let selected = todayStr();
  if (selected < '2026-01-01' || selected > '2028-12-31') selected = view.y ? ymd(view.y, view.m, 15) : todayStr();
  let editingDday = null;
  let lastToday = todayStr();
  let speechFlash = null;

  function saveState() {
    try {
      localStorage.setItem(STORE_KEY, JSON.stringify({
        skin: state.skin, dark: state.dark, custom: state.custom, collapsed: state.collapsed,
        ddays: state.ddays, todos: state.todos, reminders: state.reminders, timerPrefs: state.timerPrefs,
      }));
    } catch (e) {
      showToast({ title: '저장 공간이 부족해요', text: '내 스킨 이미지를 조금 작게 올려 주세요.' });
    }
  }

  /* ── 색 계산 / 테마 ─────────────────────────── */
  function hexToRgb(hex) {
    let h = String(hex || '').replace('#', '');
    if (h.length === 3) h = h.split('').map(c => c + c).join('');
    const n = parseInt(h, 16);
    if (isNaN(n)) return [245, 184, 65];
    return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
  }
  const rgbToHex = (r, g, b) => '#' + [r, g, b].map(v => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, '0')).join('');
  function mix(a, b, t) {
    const A = hexToRgb(a), B = hexToRgb(b);
    return rgbToHex(A[0] + (B[0] - A[0]) * t, A[1] + (B[1] - A[1]) * t, A[2] + (B[2] - A[2]) * t);
  }
  function isLightColor(hex) {
    const [r, g, b] = hexToRgb(hex);
    return (0.299 * r + 0.587 * g + 0.114 * b) > 158;
  }
  function currentPalette() {
    if (state.skin === 'custom') {
      const acc = state.custom.accent || '#F5B841';
      const bg = state.custom.bg || '#FFF1C9';
      return {
        id: 'custom', name: '내 스킨', color: acc, deep: mix(acc, '#000000', 0.56),
        soft: mix(acc, '#ffffff', 0.86), soft2: mix(acc, '#ffffff', 0.70),
        grad1: mix(bg, '#ffffff', 0.12), grad2: mix(bg, acc, 0.38), greeting: '오늘도 나답게, 화이팅!',
      };
    }
    return D.characters.find(c => c.id === state.skin) || D.characters[0];
  }
  function applyTheme() {
    const pal = currentPalette();
    const dark = state.dark;
    const s = htmlEl.style;
    s.setProperty('--accent', pal.color);
    s.setProperty('--accent-strong', dark ? mix(pal.color, '#ffffff', 0.12) : mix(pal.color, '#000000', 0.20));
    s.setProperty('--accent-deep', dark ? mix(pal.color, '#ffffff', 0.58) : pal.deep);
    s.setProperty('--tint', dark ? mix(pal.color, '#1c1c28', 0.80) : pal.soft);
    s.setProperty('--tint-2', dark ? mix(pal.color, '#1c1c28', 0.66) : pal.soft2);
    s.setProperty('--grad1', dark ? mix(pal.color, '#12121a', 0.82) : pal.grad1);
    s.setProperty('--grad2', dark ? mix(pal.color, '#0e0e15', 0.60) : pal.grad2);
    s.setProperty('--desk-text', dark ? '#e9e5f2' : '#3a2f22');
    s.setProperty('--desk-title', dark ? '#ffffff' : '#2c2318');
    const light = isLightColor(pal.color);
    s.setProperty('--on-accent', light ? (dark ? '#1d1502' : pal.deep) : '#ffffff');
    htmlEl.dataset.theme = dark ? 'dark' : 'light';
    htmlEl.dataset.skin = state.skin;
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute('content', dark ? '#14141c' : pal.grad1);

    if (state.skin === 'custom' && state.custom.image) {
      appEl.style.setProperty('--custom-wall', `url("${state.custom.image}")`);
      appEl.classList.add('has-custom-wall');
    } else {
      appEl.classList.remove('has-custom-wall');
      appEl.style.removeProperty('--custom-wall');
    }

    const darkCheck = byId('darkModeCheck');
    if (darkCheck) darkCheck.checked = dark;
    const badge = byId('skinBadge');
    if (badge) badge.textContent = pal.name;
    const heroName = byId('heroCharName');
    if (heroName) heroName.textContent = state.skin === 'custom' ? '내 캐릭터' : pal.name;
    const bgInput = byId('customBg'), accInput = byId('customAccent');
    if (bgInput && document.activeElement !== bgInput) bgInput.value = state.custom.bg;
    if (accInput && document.activeElement !== accInput) accInput.value = state.custom.accent;
    const clearBtn = byId('customImageClear');
    if (clearBtn) clearBtn.hidden = !state.custom.image;
    updateAvatars();
  }

  function avatarInfo() {
    if (state.skin === 'custom' && state.custom.image) return { img: state.custom.image, emoji: null };
    if (state.skin === 'custom') return { img: null, emoji: '🎨' };
    const c = D.characters.find(x => x.id === state.skin) || D.characters[0];
    return { img: `assets/characters/${c.id}.png`, emoji: null };
  }
  function updateAvatars() {
    const av = avatarInfo();
    const heroImg = byId('heroAvatar'), heroEmoji = byId('heroAvatarEmoji');
    const trayImg = byId('trayAvatar'), trayEmoji = byId('trayAvatarEmoji');
    const heroImgVisible = !!av.img;
    [[heroImg, heroEmoji], [trayImg, trayEmoji]].forEach(([img, emo]) => {
      if (av.img) { img.src = av.img; img.hidden = false; emo.hidden = true; }
      else { img.hidden = true; emo.hidden = false; }
    });
    if (heroImgVisible) byId('heroAvatar').alt = state.skin === 'custom' ? '내 스킨 이미지' : `${currentPalette().name} 캐릭터`;
  }

  /* ── 달력 렌더 ─────────────────────────────── */
  const calTitle = byId('calTitle'), calSub = byId('calSub'), calGrid = byId('calGrid'),
    prevBtn = byId('prevBtn'), nextBtn = byId('nextBtn'), dayDetail = byId('dayDetail');

  function renderCalendar() {
    const { y, m } = view;
    const idx = monthIdx(y, m);
    prevBtn.disabled = idx <= MIN_MONTH;
    nextBtn.disabled = idx >= MAX_MONTH;
    calTitle.textContent = `${y}년 ${m}월`;
    const midLunar = lunarFor(ymd(y, m, 15));
    calSub.textContent = midLunar ? lunarMonthName(midLunar) : '음력 정보 없음';

    const firstDow = new Date(y, m - 1, 1).getDay();
    const start = new Date(y, m - 1, 1 - firstDow);
    const today = todayStr();
    const ddayDates = new Set(state.ddays.map(d => d.date));
    let cells = '';
    for (let i = 0; i < 42; i++) {
      const cur = new Date(start.getFullYear(), start.getMonth(), start.getDate() + i);
      const ds = toYmd(cur);
      const cy = cur.getFullYear(), cm = cur.getMonth() + 1, cd = cur.getDate();
      const other = (cy !== y || cm !== m);
      const dow = cur.getDay();
      const lhs = lunarFor(ds);
      const hol = HOLIDAYS[ds];
      const isToday = ds === today;
      const isSel = ds === selected;
      const inRange = ds >= '2026-01-01' && ds <= '2028-12-31';
      const cls = ['day'];
      if (other) cls.push('other');
      if (dow === 0) cls.push('sun');
      if (dow === 6) cls.push('sat');
      if (hol) cls.push('holiday', hol.kind || 'holiday');
      if (isToday) cls.push('today');
      if (isSel) cls.push('selected');
      const aria = `${cm}월 ${cd}일 ${DOW[dow]}요일` + (lhs ? `, ${lunarFull(lhs)}` : '') + (hol ? `, ${hol.note}` : '') + (isToday ? ', 오늘' : '') + (ddayDates.has(ds) ? ', D-day' : '');
      const parts = [`<span class="d-num">${cd}</span>`];
      if (lhs) parts.push(`<span class="d-lunar">${lunarShort(lhs)}</span>`);
      if (hol && !other) parts.push(`<span class="d-hol">${esc(hol.short)}</span>`);
      else parts.push('<span class="d-hol" aria-hidden="true">&nbsp;</span>');
      if (!other && ddayDates.has(ds)) parts.push('<span class="d-mark" title="D-day"></span>');
      cells += `<button type="button" class="${cls.join(' ')}" data-date="${ds}" role="gridcell" aria-label="${esc(aria)}" ${inRange ? '' : 'data-outrange="1"'}>${parts.join('')}</button>`;
    }
    calGrid.innerHTML = cells;
    renderDayDetail();
  }

  function renderDayDetail() {
    const ds = selected;
    const d = dateFromYmd(ds);
    const lhs = lunarFor(ds);
    const hol = HOLIDAYS[ds];
    const bits = [`<strong class="dd-date">${d.getFullYear()}년 ${d.getMonth() + 1}월 ${d.getDate()}일 (${DOW[d.getDay()]})</strong>`];
    if (lhs) bits.push(`<span class="dd-meta">${lunarFull(lhs)}</span>`);
    if (hol) bits.push(`<span class="dd-hol">${esc(hol.note)}</span>`);
    state.ddays.filter(x => x.date === ds).forEach(x => {
      bits.push(`<span class="dd-dday">⏳ ${esc(x.title)} ${ddayLabel(x.date)}</span>`);
    });
    dayDetail.innerHTML = bits.join('');
  }

  function shiftMonth(delta) {
    let idx = monthIdx(view.y, view.m) + delta;
    if (idx < MIN_MONTH || idx > MAX_MONTH) return;
    view = { y: Math.floor(idx / 12), m: (idx % 12) + 1 };
    renderCalendar();
    byId('calScroll').scrollTop = 0;
  }
  function goToday() {
    const t = dateFromYmd(todayStr());
    let idx = monthIdx(t.getFullYear(), t.getMonth() + 1);
    idx = Math.max(MIN_MONTH, Math.min(MAX_MONTH, idx));
    view = { y: Math.floor(idx / 12), m: (idx % 12) + 1 };
    selected = todayStr();
    if (selected < '2026-01-01' || selected > '2028-12-31') selected = ymd(view.y, view.m, 15);
    renderCalendar();
    renderSpeech();
    byId('calScroll').scrollTop = 0;
  }

  /* ── D-day ─────────────────────────────────── */
  function ddayLabel(dateStr, base) {
    const diff = diffDays(dateStr, base || todayStr());
    if (diff > 0) return `D-${diff}`;
    if (diff === 0) return 'D-DAY';
    return `D+${-diff}`;
  }
  function computeDdays() {
    const t = todayStr();
    return state.ddays.map(d => Object.assign({}, d, { diff: diffDays(d.date, t), label: ddayLabel(d.date, t) }))
      .sort((a, b) => {
        const ap = a.diff < 0 ? 1 : 0, bp = b.diff < 0 ? 1 : 0;
        if (ap !== bp) return ap - bp;
        return Math.abs(a.diff) - Math.abs(b.diff);
      });
  }
  function upcomingDdays() { return computeDdays().filter(d => d.diff >= 0); }

  const ddayList = byId('ddayList'), ddayCount = byId('ddayCount');

  function renderDdays() {
    const list = computeDdays();
    ddayCount.textContent = String(list.length);
    const nearId = (list.find(d => d.diff >= 0) || {}).id;
    if (!list.length) {
      ddayList.innerHTML = '<li class="empty">아직 D-day가 없어요. 아래에 첫 D-day를 추가해 보세요!</li>';
      return;
    }
    ddayList.innerHTML = list.map(d => {
      if (editingDday === d.id) {
        return `<li class="item dday-item editing" data-id="${d.id}">
          <input class="txt edit-title" type="text" maxlength="30" value="${esc(d.title)}" aria-label="D-day 이름 수정">
          <input class="txt edit-date" type="date" min="2026-01-01" max="2028-12-31" value="${d.date}" aria-label="D-day 날짜 수정">
          <span class="edit-btns">
            <button class="btn-small primary" type="button" data-act="save-dday">저장</button>
            <button class="btn-small" type="button" data-act="cancel-dday">취소</button>
          </span>
        </li>`;
      }
      return `<li class="item dday-item" data-id="${d.id}">
        <span class="dd-badge ${d.diff === 0 ? 'today' : ''} ${d.diff < 0 ? 'past' : ''}">${d.label}</span>
        <div class="item-main">
          <span class="item-title">${esc(d.title)}</span>
          <span class="item-sub">${fmtDateKo(d.date)}</span>
        </div>
        ${d.id === nearId && d.diff > 0 ? '<span class="nearest-tag">가장 가까운</span>' : ''}
        <button class="icon-btn sm" type="button" data-act="edit-dday" aria-label="D-day 수정" title="수정">✎</button>
        <button class="icon-btn sm danger" type="button" data-act="del-dday" aria-label="D-day 삭제" title="삭제">✕</button>
      </li>`;
    }).join('');
  }

  byId('ddayForm').addEventListener('submit', e => {
    e.preventDefault();
    const titleEl = byId('ddayTitle'), dateEl = byId('ddayDate');
    const title = titleEl.value.trim();
    const date = dateEl.value;
    if (!title) { titleEl.focus(); return; }
    if (!date || date < '2026-01-01' || date > '2028-12-31') { showToast({ title: '⏳ D-day', text: '날짜는 2026년 1월 1일 ~ 2028년 12월 31일 안에서 골라 주세요.' }); dateEl.focus(); return; }
    state.ddays.push({ id: uid(), title: title.slice(0, 30), date });
    titleEl.value = ''; dateEl.value = '';
    saveState(); refreshAll();
  });

  ddayList.addEventListener('click', e => {
    const btn = e.target.closest('[data-act]');
    if (!btn) return;
    const li = btn.closest('[data-id]');
    if (!li) return;
    const id = li.dataset.id;
    const act = btn.dataset.act;
    if (act === 'edit-dday') { editingDday = id; renderDdays(); const inp = ddayList.querySelector('.edit-title'); if (inp) { inp.focus(); inp.select(); } }
    else if (act === 'cancel-dday') { editingDday = null; renderDdays(); }
    else if (act === 'save-dday') {
      const t = ddayList.querySelector('.edit-title').value.trim();
      const d = ddayList.querySelector('.edit-date').value;
      if (!t) { ddayList.querySelector('.edit-title').focus(); return; }
      if (!d || d < '2026-01-01' || d > '2028-12-31') { showToast({ title: '⏳ D-day', text: '날짜는 2026~2028년 안에서 골라 주세요.' }); return; }
      const item = state.ddays.find(x => x.id === id);
      if (item) { item.title = t.slice(0, 30); item.date = d; }
      editingDday = null; saveState(); refreshAll();
    }
    else if (act === 'del-dday') {
      state.ddays = state.ddays.filter(x => x.id !== id);
      if (editingDday === id) editingDday = null;
      saveState(); refreshAll();
    }
  });
  ddayList.addEventListener('keydown', e => {
    if (e.key === 'Enter' && e.target.classList.contains('edit-title')) { e.preventDefault(); const b = ddayList.querySelector('[data-act="save-dday"]'); if (b) b.click(); }
    if (e.key === 'Escape' && editingDday) { editingDday = null; renderDdays(); }
  });

  /* ── 오늘 할 일 ─────────────────────────────── */
  const todoList = byId('todoList'), todoCount = byId('todoCount'), todoBar = byId('todoBar'), todoInput = byId('todoInput');
  function todayTodos() {
    const k = todayStr();
    if (!Array.isArray(state.todos[k])) state.todos[k] = [];
    return state.todos[k];
  }
  function renderTodos() {
    const list = todayTodos();
    const done = list.filter(t => t.done).length;
    todoCount.textContent = `${done}/${list.length}`;
    todoBar.style.width = list.length ? `${Math.round(done / list.length * 100)}%` : '0%';
    if (!list.length) {
      todoList.innerHTML = '<li class="empty">오늘 할 일이 없어요. 할 일을 적고 Enter!</li>';
      return;
    }
    todoList.innerHTML = list.map(t => `
      <li class="item todo-item ${t.done ? 'done' : ''}" data-id="${t.id}">
        <button type="button" class="check" data-act="toggle-todo" role="checkbox" aria-checked="${t.done}" aria-label="${esc(t.text)} 완료 표시">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>
        </button>
        <span class="todo-text">${esc(t.text)}</span>
        <button class="icon-btn sm danger" type="button" data-act="del-todo" aria-label="할 일 삭제" title="삭제">✕</button>
      </li>`).join('');
  }
  byId('todoForm').addEventListener('submit', e => {
    e.preventDefault();
    const text = todoInput.value.trim();
    if (!text) { todoInput.focus(); return; }
    todayTodos().push({ id: uid(), text: text.slice(0, 60), done: false });
    todoInput.value = '';
    saveState(); renderTodos(); renderSpeech();
  });
  todoList.addEventListener('click', e => {
    const btn = e.target.closest('[data-act]');
    if (!btn) return;
    const li = btn.closest('[data-id]');
    if (!li) return;
    const id = li.dataset.id;
    const list = todayTodos();
    if (btn.dataset.act === 'toggle-todo') {
      const t = list.find(x => x.id === id);
      if (t) t.done = !t.done;
    } else if (btn.dataset.act === 'del-todo') {
      state.todos[todayStr()] = list.filter(x => x.id !== id);
    }
    saveState(); renderTodos();
  });

  /* ── 집중 타이머 ────────────────────────────── */
  const ringFill = byId('ringFill'), timerDisplay = byId('timerDisplay'), timerCaption = byId('timerCaption'),
    timerToggle = byId('timerToggle'), timerReset = byId('timerReset'), timerBadge = byId('timerBadge'),
    customMinWrap = byId('customMinWrap'), customMin = byId('customMin');
  const RING_C = 2 * Math.PI * 52;

  function timerMinutes() { return timer.mode === 'custom' ? timer.customMin : Number(timer.mode); }
  function timerTotalSeconds() { return timerMinutes() * 60; }
  function initTimer() {
    timer.total = timerTotalSeconds();
    timer.remaining = timer.total;
    timer.running = false;
    timer.endAt = null;
  }
  function renderTimer() {
    const total = Math.max(1, timer.total);
    const mm = Math.floor(timer.remaining / 60), ss = timer.remaining % 60;
    timerDisplay.textContent = `${pad2(mm)}:${pad2(ss)}`;
    timerCaption.textContent = timer.mode === 'custom' ? '직접 설정' : (Number(timer.mode) === 5 ? '휴식 시간' : '집중 시간');
    ringFill.style.strokeDasharray = String(RING_C);
    ringFill.style.strokeDashoffset = String(RING_C * (1 - timer.remaining / total));
    timerToggle.textContent = timer.running ? '일시정지' : (timer.remaining < timer.total ? '계속' : '시작');
    timerToggle.classList.toggle('primary', !timer.running);
    timerToggle.classList.toggle('pause', timer.running);
    timerBadge.textContent = timer.running ? `⏳ ${timerMinutes()}분` : `${timerMinutes()}분`;
    $$('.mode-chips [data-timer-mode]').forEach(ch => ch.classList.toggle('active', String(ch.dataset.timerMode) === String(timer.mode)));
    customMinWrap.hidden = timer.mode !== 'custom';
    if (document.activeElement !== customMin) customMin.value = String(timer.customMin);
  }
  function toggleTimer() {
    if (timer.running) {
      timer.remaining = Math.max(0, Math.ceil((timer.endAt - Date.now()) / 1000));
      timer.running = false; timer.endAt = null;
    } else {
      if (timer.remaining <= 0) timer.remaining = timer.total;
      timer.running = true;
      timer.endAt = Date.now() + timer.remaining * 1000;
    }
    renderTimer();
  }
  function resetTimer() { timer.running = false; timer.endAt = null; timer.total = timerTotalSeconds(); timer.remaining = timer.total; renderTimer(); }
  function finishTimer() {
    const wasMode = timer.mode; const mins = timerMinutes();
    timer.running = false; timer.endAt = null;
    timer.total = timerTotalSeconds(); timer.remaining = timer.total;
    renderTimer();
    const msg = (wasMode === 5 || Number(wasMode) === 5) ? '휴식 끝! 다시 집중해 볼까요?' : `${mins}분 집중 완료! 잠깐 쉬어 가요 🌿`;
    showToast({ title: '⏱ 집중 타이머 완료', text: msg });
    flashSpeech(`우와, ${mins}분 집중 완료! 정말 잘했어요 ✨`, 7000);
  }
  function tickTimer() {
    if (!timer.running) return;
    const rem = Math.max(0, Math.ceil((timer.endAt - Date.now()) / 1000));
    if (rem !== timer.remaining) {
      timer.remaining = rem;
      if (rem <= 0) { finishTimer(); return; }
      renderTimer();
    }
  }
  timerToggle.addEventListener('click', toggleTimer);
  timerReset.addEventListener('click', resetTimer);
  $$('.mode-chips [data-timer-mode]').forEach(ch => ch.addEventListener('click', () => {
    const v = ch.dataset.timerMode;
    timer.mode = v === 'custom' ? 'custom' : Number(v);
    state.timerPrefs.mode = timer.mode;
    saveState();
    resetTimer();
  }));
  customMin.addEventListener('input', () => {
    let v = parseInt(customMin.value, 10);
    if (isNaN(v)) return;
    v = Math.max(1, Math.min(180, v));
    timer.customMin = v; state.timerPrefs.customMin = v;
    if (timer.mode === 'custom' && !timer.running) { timer.total = timerTotalSeconds(); timer.remaining = timer.total; }
    saveState(); renderTimer();
  });

  /* ── 알림 말풍선 ────────────────────────────── */
  const alarmList = byId('alarmList'), alarmCount = byId('alarmCount'), alarmText = byId('alarmText'), alarmAt = byId('alarmAt');

  function fmtWhen(ts) {
    const d = new Date(ts);
    const t = todayStr(); const ds = toYmd(d);
    let day;
    if (ds === t) day = '오늘';
    else if (ds === addDaysStr(t, 1)) day = '내일';
    else day = `${d.getMonth() + 1}월 ${d.getDate()}일`;
    const ap = nowAmPm(d);
    return `${day} ${ap.ampm} ${ap.h}:${ap.m}`;
  }
  function renderAlarms() {
    const list = state.reminders.slice().sort((a, b) => a.at - b.at);
    const pending = list.filter(r => !r.fired).length;
    alarmCount.textContent = String(pending);
    if (!list.length) {
      alarmList.innerHTML = '<li class="empty">예약된 알림이 없어요. +5분을 눌러 말풍선을 받아 보세요!</li>';
      return;
    }
    alarmList.innerHTML = list.map(r => `
      <li class="item alarm-item ${r.fired ? 'fired' : ''}" data-id="${r.id}">
        <span class="alarm-state">${r.fired ? '울림' : '대기'}</span>
        <div class="item-main">
          <span class="item-title">${esc(r.text)}</span>
          <span class="item-sub">${fmtWhen(r.at)}</span>
        </div>
        <button class="icon-btn sm danger" type="button" data-act="del-alarm" aria-label="알림 삭제" title="삭제">✕</button>
      </li>`).join('');
  }
  function addReminder(text, at) {
    state.reminders.push({ id: uid(), text: text.slice(0, 60), at, fired: false });
    saveState(); renderAlarms();
  }
  byId('alarmForm').addEventListener('submit', e => {
    e.preventDefault();
    const text = alarmText.value.trim();
    if (!text) { alarmText.focus(); return; }
    const ts = alarmAt.value ? new Date(alarmAt.value).getTime() : NaN;
    if (isNaN(ts)) { alarmAt.focus(); return; }
    if (ts <= Date.now() + 500) { showToast({ title: '🔔 알림 말풍선', text: '지금보다 조금 뒤 시각을 골라 주세요.' }); alarmAt.focus(); return; }
    addReminder(text, ts);
    alarmText.value = '';
    showToast({ title: '🔔 알림 예약 완료', text: `${fmtWhen(ts)}에 말풍선으로 알려드릴게요!` });
  });
  $$('[data-quick-min]').forEach(btn => btn.addEventListener('click', () => {
    const mins = Number(btn.dataset.quickMin);
    const text = alarmText.value.trim() || (mins >= 25 ? '잠깐 쉬어 가는 시간이에요' : '알림 말풍선이 도착했어요!');
    const ts = Date.now() + mins * 60000;
    addReminder(text, ts);
    alarmText.value = '';
    showToast({ title: '🔔 알림 예약 완료', text: `${mins}분 뒤(${fmtWhen(ts)}) 알려드릴게요!` });
  }));
  byId('previewToastBtn').addEventListener('click', () => {
    const t = alarmText.value.trim() || (currentPalette().greeting || '이렇게 말풍선이 떠요!');
    showToast({ title: '🔔 알림 말풍선', text: t });
  });
  alarmList.addEventListener('click', e => {
    const btn = e.target.closest('[data-act="del-alarm"]');
    if (!btn) return;
    const li = btn.closest('[data-id]');
    if (!li) return;
    state.reminders = state.reminders.filter(r => r.id !== li.dataset.id);
    saveState(); renderAlarms();
  });
  let alarmBusy = false;
  function checkAlarms() {
    if (alarmBusy) return;
    const now = Date.now();
    const due = state.reminders.filter(r => !r.fired && r.at <= now);
    if (!due.length) return;
    alarmBusy = true;
    due.forEach(r => { r.fired = true; });
    saveState(); renderAlarms();
    due.slice(0, 3).forEach((r, i) => setTimeout(() => showToast({ title: '🔔 알림 말풍선', text: r.text }), i * 350));
    flashSpeech(`알림이 도착했어요: ${due[0].text}`, 6000);
    alarmBusy = false;
  }

  /* ── 토스트(알림 말풍선) ────────────────────── */
  const toastStack = byId('toastStack');
  function dismissToast(el) {
    if (!el || !el.isConnected || el.classList.contains('out')) return;
    clearTimeout(el._t);
    el.classList.add('out');
    setTimeout(() => el.remove(), 280);
  }
  function showToast({ title, text }) {
    while (toastStack.children.length >= 3) toastStack.lastElementChild.remove();
    const el = document.createElement('div');
    el.className = 'toast';
    el.setAttribute('role', 'status');
    const av = document.createElement('div'); av.className = 'toast-avatar';
    const info = avatarInfo();
    if (info.img) { const img = document.createElement('img'); img.src = info.img; img.alt = ''; av.appendChild(img); }
    else av.textContent = '🎨';
    const body = document.createElement('div'); body.className = 'toast-body';
    const tt = document.createElement('span'); tt.className = 'toast-title'; tt.textContent = title || '알림 말풍선';
    const tx = document.createElement('span'); tx.className = 'toast-text'; tx.textContent = text || '';
    body.append(tt, tx);
    const close = document.createElement('button'); close.type = 'button'; close.className = 'toast-close'; close.setAttribute('aria-label', '알림 닫기'); close.textContent = '✕';
    close.addEventListener('click', () => dismissToast(el));
    el.append(av, body, close);
    toastStack.prepend(el);
    el._t = setTimeout(() => dismissToast(el), 7000);
  }

  /* ── 말풍선 문구 ────────────────────────────── */
  const speechText = byId('speechText'), speechMeta = byId('speechMeta');
  function nextHolidayInfo(fromStr, withinDays) {
    const keys = Object.keys(HOLIDAYS).filter(k => k > fromStr).sort();
    for (const k of keys) {
      const diff = diffDays(k, fromStr);
      if (diff > withinDays) break;
      if (HOLIDAYS[k].kind === 'substitute' || HOLIDAYS[k].kind === 'election') continue;
      return { date: k, diff, name: HOLIDAYS[k].name };
    }
    return null;
  }
  function renderSpeech() {
    const pal = currentPalette();
    const t = todayStr();
    const dt = dateFromYmd(t);
    const lhs = lunarFor(t);
    const hol = HOLIDAYS[t];
    let line;
    if (speechFlash && Date.now() < speechFlash.until) {
      line = speechFlash.text;
    } else {
      const up = upcomingDdays();
      const near = up[0];
      if (near && near.diff === 0) line = `오늘은 ${near.title} D-DAY! 🎉`;
      else if (near && near.diff <= 30) line = `${near.label} · ${near.title}! 잊지 않았지?`;
      else if (hol) line = `오늘은 ${hol.name}! ${pal.greeting}`;
      else {
        const nh = nextHolidayInfo(t, 10);
        if (nh) line = `${nh.diff === 1 ? '내일' : `${nh.diff}일 뒤`}는 ${nh.name}이에요! ${pal.greeting}`;
        else line = pal.greeting;
      }
    }
    speechText.textContent = line;
    const bits = [`${dt.getMonth() + 1}월 ${dt.getDate()}일 ${DOW[dt.getDay()]}요일`];
    if (lhs) bits.push(lunarFull(lhs));
    speechMeta.textContent = bits.join(' · ');
  }
  function flashSpeech(text, ms) {
    speechFlash = { text, until: Date.now() + ms };
    renderSpeech();
    setTimeout(() => { speechFlash = null; renderSpeech(); }, ms + 50);
  }

  /* ── 스킨(꾸미기) ───────────────────────────── */
  const skinGrid = byId('skinGrid'), customBg = byId('customBg'), customAccent = byId('customAccent'),
    customImageInput = byId('customImageInput'), customImageClear = byId('customImageClear'), customHint = byId('customHint');

  function renderSkins() {
    const cards = D.characters.map(c => `
      <button type="button" class="skin-card ${state.skin === c.id ? 'active' : ''}" data-skin-id="${c.id}" title="${esc(c.name)} · ${esc(c.brain)} · ${esc(c.slogan)} (${c.mbti})" aria-pressed="${state.skin === c.id}">
        <img src="assets/characters/${c.id}.png" alt="">
        <span class="skin-name">${c.name}</span>
        <span class="skin-brain">${c.brain}</span>
      </button>`).join('');
    const customActive = state.skin === 'custom';
    const customCard = `
      <button type="button" class="skin-card ${customActive ? 'active' : ''}" data-skin-id="custom" title="내 스킨 · 배경색·포인트색·사진으로 직접 꾸미기" aria-pressed="${customActive}">
        <span class="skin-emoji" aria-hidden="true">🎨</span>
        <span class="skin-name">내 스킨</span>
        <span class="skin-brain">직접 꾸미기</span>
      </button>`;
    skinGrid.innerHTML = cards + customCard;
    const lineup = byId('lineupRow');
    if (lineup) {
      lineup.innerHTML = D.characters.map(c => `
        <button type="button" class="lineup-char ${state.skin === c.id ? 'active' : ''}" data-skin-id="${c.id}" title="${esc(c.name)} · ${esc(c.brain)} · ${esc(c.slogan)}" aria-label="${esc(c.name)} 스킨으로 바꾸기">
          <img src="assets/characters/${c.id}.png" alt=""><span>${c.name}</span>
        </button>`).join('');
    }
    byId('skinCustom').style.opacity = customActive ? '1' : '0.82';
    customHint.textContent = customActive
      ? '지금 내 스킨이에요! 배경색·포인트색을 바꾸거나 사진을 올리면 바로 적용돼요. (내 브라우저에만 저장)'
      : '배경색과 포인트색을 고르거나 좋아하는 사진을 올려 나만의 스킨을 만들어 보세요.';
  }

  skinGrid.addEventListener('click', e => {
    const card = e.target.closest('[data-skin-id]');
    if (!card) return;
    state.skin = card.dataset.skinId;
    saveState(); renderSkins(); applyTheme(); renderSpeech();
  });
  byId('lineupRow').addEventListener('click', e => {
    const card = e.target.closest('[data-skin-id]');
    if (!card) return;
    state.skin = card.dataset.skinId;
    saveState(); renderSkins(); applyTheme(); renderSpeech();
  });
  customBg.addEventListener('input', () => {
    state.custom.bg = customBg.value;
    if (state.skin !== 'custom') state.skin = 'custom';
    saveState(); renderSkins(); applyTheme(); renderSpeech();
  });
  customAccent.addEventListener('input', () => {
    state.custom.accent = customAccent.value;
    if (state.skin !== 'custom') state.skin = 'custom';
    saveState(); renderSkins(); applyTheme(); renderSpeech();
  });
  customImageInput.addEventListener('change', () => {
    const file = customImageInput.files && customImageInput.files[0];
    if (!file) return;
    if (!file.type.startsWith('image/')) { showToast({ title: '🎨 내 스킨', text: '이미지 파일만 올릴 수 있어요.' }); return; }
    const reader = new FileReader();
    reader.onload = () => {
      const img = new Image();
      img.onload = () => {
        try {
          const MAX = 720;
          const scale = Math.min(1, MAX / Math.max(img.width, img.height));
          const w = Math.max(1, Math.round(img.width * scale)), h = Math.max(1, Math.round(img.height * scale));
          const cv = document.createElement('canvas'); cv.width = w; cv.height = h;
          const ctx = cv.getContext('2d');
          ctx.drawImage(img, 0, 0, w, h);
          state.custom.image = cv.toDataURL('image/jpeg', 0.84);
          state.skin = 'custom';
          saveState(); renderSkins(); applyTheme(); renderSpeech();
          showToast({ title: '🎨 내 스킨 적용 완료', text: '올린 사진이 캐릭터 자리와 배경에 적용됐어요!' });
        } catch (err) {
          showToast({ title: '🎨 내 스킨', text: '이미지를 읽지 못했어요. 다른 파일로 시도해 주세요.' });
        }
        customImageInput.value = '';
      };
      img.onerror = () => { showToast({ title: '🎨 내 스킨', text: '이미지를 열지 못했어요.' }); customImageInput.value = ''; };
      img.src = reader.result;
    };
    reader.readAsDataURL(file);
  });
  customImageClear.addEventListener('click', () => {
    state.custom.image = null;
    saveState(); applyTheme(); renderSpeech();
    showToast({ title: '🎨 내 스킨', text: '올린 이미지를 뺐어요.' });
  });

  /* ── 다크 모드 ──────────────────────────────── */
  function setDark(v) {
    state.dark = !!v;
    saveState(); applyTheme(); renderSpeech();
  }
  byId('darkToggle').addEventListener('click', () => setDark(!state.dark));
  byId('darkModeCheck').addEventListener('change', e => setDark(e.target.checked));

  /* ── 아코디언 ───────────────────────────────── */
  function applySections() {
    $$('.acc').forEach(sec => {
      const key = sec.dataset.sec;
      const open = !state.collapsed[key];
      sec.classList.toggle('open', open);
      const head = sec.querySelector('.acc-head');
      if (head) head.setAttribute('aria-expanded', String(open));
    });
  }
  $$('.acc-head').forEach(head => head.addEventListener('click', () => {
    const key = head.closest('.acc').dataset.sec;
    state.collapsed[key] = !state.collapsed[key];
    saveState(); applySections();
  }));

  /* ── 패널 열기/닫기 ─────────────────────────── */
  const trayClock = byId('trayClock'), closeBtn = byId('closeBtn'), taskbarCalendarIcon = byId('taskbarCalendarIcon'),
    desktopCalendarIcon = byId('desktopCalendarIcon');
  function setPanelOpen(open) {
    appEl.classList.toggle('panel-open', open);
    appEl.dataset.panel = open ? 'open' : 'closed';
    trayClock.setAttribute('aria-expanded', String(open));
    taskbarCalendarIcon.classList.toggle('active', open);
  }
  function togglePanel() { setPanelOpen(!appEl.classList.contains('panel-open')); }
  trayClock.addEventListener('click', togglePanel);
  taskbarCalendarIcon.addEventListener('click', togglePanel);
  desktopCalendarIcon.addEventListener('click', () => { setPanelOpen(true); });
  closeBtn.addEventListener('click', () => setPanelOpen(false));
  document.addEventListener('click', e => {
    if (!appEl.classList.contains('panel-open')) return;
    if (!e.target || !e.target.isConnected) return; // 클릭 처리 중 다시 그려져 DOM에서 떨어진 요소
    if (e.target.closest('#calendarPanel') || e.target.closest('#trayClock') || e.target.closest('#taskbarCalendarIcon') || e.target.closest('#desktopCalendarIcon') || e.target.closest('#toastStack')) return;
    setPanelOpen(false);
  });
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && appEl.classList.contains('panel-open')) { setPanelOpen(false); }
  });

  /* ── 달력 이벤트 ────────────────────────────── */
  prevBtn.addEventListener('click', () => shiftMonth(-1));
  nextBtn.addEventListener('click', () => shiftMonth(1));
  byId('todayBtn').addEventListener('click', goToday);
  calGrid.addEventListener('click', e => {
    const cell = e.target.closest('.day');
    if (!cell) return;
    const ds = cell.dataset.date;
    if (!ds) return;
    if (cell.dataset.outrange === '1') return;
    selected = ds;
    const d = dateFromYmd(ds);
    if (d.getFullYear() !== view.y || d.getMonth() + 1 !== view.m) {
      view = { y: d.getFullYear(), m: d.getMonth() + 1 };
    }
    renderCalendar();
  });

  /* ── 시계 / 트레이 ──────────────────────────── */
  const trayTime = byId('trayTime'), trayDate = byId('trayDate'), trayDayBadge = byId('trayDayBadge'), trayDday = byId('trayDday');
  function renderTray() {
    const now = new Date();
    const ap = nowAmPm(now);
    trayTime.textContent = `${ap.ampm} ${ap.h}:${ap.m}`;
    trayDate.textContent = toYmd(now);
    trayDayBadge.textContent = String(now.getDate());
    const near = upcomingDdays()[0];
    if (near && near.diff <= 999) {
      trayDday.hidden = false;
      trayDday.textContent = near.label;
      trayDday.title = `${near.title} · ${fmtDateKo(near.date)}`;
    } else {
      trayDday.hidden = true;
    }
  }
  function tickClock() {
    renderTray();
    const t = todayStr();
    if (t !== lastToday) {
      lastToday = t;
      if (!Array.isArray(state.todos[t])) state.todos[t] = [];
      if (t >= '2026-01-01' && t <= '2028-12-31') selected = t;
      refreshAll();
    }
  }

  /* ── 전체 갱신 ──────────────────────────────── */
  function refreshAll() {
    renderCalendar();
    renderDdays();
    renderTodos();
    renderAlarms();
    renderSpeech();
    renderSkins();
    renderTray();
    applyTheme();
  }

  /* ── 시작 ───────────────────────────────────── */
  function initAlarmInput() {
    const d = new Date(Date.now() + 10 * 60000);
    d.setSeconds(0, 0);
    const v = `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}T${pad2(d.getHours())}:${pad2(d.getMinutes())}`;
    alarmAt.value = v;
    alarmAt.min = `${todayStr()}T00:00`;
  }
  function initDdayDate() {
    const d = new Date(); d.setDate(d.getDate() + 7);
    const ds = toYmd(d);
    const el = byId('ddayDate');
    el.value = ds >= '2026-01-01' && ds <= '2028-12-31' ? ds : '2026-12-31';
  }

  initTimer();
  initAlarmInput();
  initDdayDate();
  applyTheme();
  applySections();
  renderSkins();
  refreshAll();
  renderTimer();
  setPanelOpen(true);
  tickClock();
  setInterval(tickClock, 1000);
  setInterval(tickTimer, 200);
  setInterval(checkAlarms, 1000);

  // 디버그·검수용 (읽기 전용)
  window.__jeondu = { state, timer, lunarFor, computeDdays, view: () => view };
})();
