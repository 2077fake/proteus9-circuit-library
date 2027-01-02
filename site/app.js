(() => {
  "use strict";

  const icon = (name, cls = "icon") => `<svg class="${cls}" aria-hidden="true"><use href="#i-${name}"/></svg>`;

  const FAMILIES = {
    "digital-logic": [
      { id: "flipflop", name: "触发器与锁存", match: (s) => /触发|74LS112|74LS76|74LS74|JK|抢答/i.test(s) },
      { id: "register-shift", name: "移位寄存器", match: (s) => /移位|寄存器|74LS194|74LS175/i.test(s) },
      { id: "counter", name: "计数器与分频", match: (s) => /计数|分频|74LS160|74LS161|74LS163|74LS192|74LS193|74LS90/i.test(s) },
      { id: "arith-compare", name: "加法器与数值比较", match: (s) => /283|加法|半加|全加|加一|减法|比较|85\b|280|校验/i.test(s) },
      { id: "mux-decoder", name: "数据选择器", match: (s) => /151|157|选择器|数据选择|mux/i.test(s) },
      { id: "decoder", name: "译码器与编码器", match: (s) => /138|139|译码|148|编码/i.test(s) },
      { id: "logic-gate", name: "基础逻辑门与码制变换", match: () => true },
    ],
    "analog-555": [
      { id: "ne555", name: "NE555 振荡与定时", match: (s) => /555/i.test(s) },
      { id: "bjt-amp", name: "三极管放大与偏置", match: (s) => /2N2222|共射|射极跟随|三极管/i.test(s) },
      { id: "opamp-comp", name: "电压比较器与滞回", match: (s) => /比较|滞回|施密特/i.test(s) },
      { id: "opamp-sum", name: "求和与差分减法运算", match: (s) => /求和|加法|减法|差分|均值|相加/i.test(s) },
      { id: "opamp-linear", name: "运放比例放大与跟随", match: (s) => /741|比例|跟随|增益|放大/i.test(s) },
      { id: "passive-rc", name: "RC 充放电与无源网络", match: () => true },
    ],
    "power-supply": [
      { id: "dual-rail", name: "正负对称双电源", match: (s) => /双电源|对称/i.test(s) },
      { id: "lm317", name: "LM317 可调稳压", match: (s) => /317/i.test(s) },
      { id: "reg-78xx", name: "78xx 正压稳压", match: (s, item) => /780[5689]|781[258]|7824/.test(item.title) },
      { id: "reg-79xx", name: "79xx 负压稳压", match: (s, item) => /790[589]|791[25]/.test(item.title) },
      { id: "zener-rect", name: "稳压管与整流滤波", match: () => true },
    ],
    "motor-interface": [
      { id: "l293d", name: "L293D H 桥驱动", match: (s) => /L293D|H 桥/i.test(s) },
      { id: "opto", name: "光耦隔离接口", match: (s) => /光耦|4N25|PC817/i.test(s) },
      { id: "mosfet", name: "MOSFET 功率开关", match: (s) => /MOSFET|IRLZ44N|场效应/i.test(s) },
      { id: "tip122", name: "TIP122 达林顿驱动", match: (s) => /TIP122|达林顿/i.test(s) },
      { id: "relay", name: "继电器控制", match: (s) => /继电器/i.test(s) },
      { id: "bjt-drive", name: "三极管开关与负载驱动", match: () => true },
    ],
    "mcu-8051": [
      { id: "lcd-seg", name: "LCD 与数码管显示", match: (s) => /LCD|1602|数码管/i.test(s) },
      { id: "uart", name: "串口通信与终端", match: (s) => /串口|UART|9600/i.test(s) },
      { id: "motor-pwm", name: "步进电机与 PWM 调速", match: (s) => /步进|PWM|电机|调速/i.test(s) },
      { id: "key-matrix", name: "键盘矩阵与外部中断", match: (s) => /键盘|矩阵|中断|按键/i.test(s) },
      { id: "adc-meter", name: "ADC 采集与测量", match: (s) => /ADC|电压表|测量/i.test(s) },
      { id: "clock-timer", name: "时钟与定时控制", match: (s) => /时钟|数字钟|定时|交通灯/i.test(s) },
      { id: "led-pattern", name: "LED 花样与流水灯", match: () => true },
    ],
  };

  const FAM_MAP = {};
  Object.values(FAMILIES).flat().forEach((f) => { FAM_MAP[f.id] = f.name; });

  const PRESETS = {
    ne555: { category: "analog-555", family: "ne555" },
    opamp: { category: "analog-555", family: "opamp-linear" },
    adder: { category: "digital-logic", family: "arith-compare" },
    lm317: { category: "power-supply", family: "lm317" },
    mcu: { category: "mcu-8051", family: "all" },
  };

  const DIFF_RANK = { "入门": 1, "中级": 2, "进阶": 3, "综合": 4 };

  // 学习路径：按「基础验证 → 典型应用 → 进阶设计」组织的精选电路（步骤均引用真实存在的 circuit id）
  const LEARNING_PATHS = [
    {
      id: "digital-basics",
      title: "数字电路实验入门",
      badge: "数字逻辑 · 6 步",
      accent: "#38bdf8",
      category: "digital-logic",
      desc: "从门电路搭异或、全加器，到译码器、数码管驱动和数值比较，覆盖数电实验最常考的中规模组合逻辑。",
      steps: [
        { id: "dig-01-nand-to-xor", note: "用 74LS00 四与非门搭出异或门，核对真值表" },
        { id: "dig-08-half-full-adder", note: "双半加器级联成一位全加器，观察本位和与进位" },
        { id: "dig-07-mux-74ls151-majority", note: "74LS151 八选一实现三人表决器" },
        { id: "dig-02-decoder-74ls138", note: "74LS138 + 74LS20 实现最小项之和逻辑函数" },
        { id: "dig-09-bcd-7seg-74ls48", note: "74LS48 驱动七段数码管显示 BCD 码" },
        { id: "dig-10-comparator-74ls85", note: "74LS85 四位二进制数值比较" },
      ],
    },
    {
      id: "analog-timer",
      title: "模拟电路与定时",
      badge: "模拟 · 555 · 6 步",
      accent: "#a78bfa",
      category: "analog-555",
      desc: "先看 NE555 振荡与单稳态延时，再练 LM741 比例、求和与滞回比较，把模电里的经典电路全部跑一遍。",
      steps: [
        { id: "ana-01-ne555-astable", note: "NE555 多谐振荡器驱动双色 LED 交替闪烁" },
        { id: "ana-03-555-monostable", note: "单稳态触发器输出约 1.1 秒延时脉冲" },
        { id: "ana-02-opamp-inverting", note: "LM741 反相比例放大，验证 Av = -Rf/Rin" },
        { id: "ana-04-opamp-noninverting", note: "同相比例放大电路（Av = +4）" },
        { id: "ana-05-opamp-adder", note: "反相求和电路实现加权模拟加法" },
        { id: "ana-08-opamp-hysteresis", note: "反相滞回比较器（双门限施密特触发器）" },
      ],
    },
    {
      id: "power-interface",
      title: "电源与驱动实战",
      badge: "电源 · 接口 · 6 步",
      accent: "#f59e0b",
      category: "power-supply",
      desc: "从整流滤波、三端稳压到 LM317 可调电源，再进入继电器与 L293D 电机驱动，串起强电与负载接口。",
      steps: [
        { id: "pwr-02-bridge-rectifier", note: "单相桥式整流 + 电容滤波，观察纹波变化" },
        { id: "pwr-01-7805-regulator", note: "7805 三端线性稳压输出 5V" },
        { id: "pwr-04-dual-7812-7912", note: "7812 / 7912 组成正负对称双 12V 电源" },
        { id: "pwr-05-lm317-adjustable", note: "LM317T 可调稳压 5V / 9V 档位切换" },
        { id: "ifc-02-bjt-relay-driver", note: "NPN 三极管 + 继电器驱动与续流保护" },
        { id: "ifc-01-l293d-dc-motor", note: "L293D H 桥控制直流电机正反转与制动" },
      ],
    },
    {
      id: "mcu-8051",
      title: "51 单片机实训",
      badge: "AT89C51 · 带源码 · 6 步",
      accent: "#10b981",
      category: "mcu-8051",
      desc: "从流水灯、二进制计数器到矩阵键盘、LCD1602、步进电机和数字钟，每一步都附带 51 固件源码与 HEX。",
      steps: [
        { id: "mcu-11-water-light-modes", note: "四模式彩色花样流水灯（带模式数码管）" },
        { id: "mcu-12-led-bin-up", note: "8 位二进制 LED 加法计数器" },
        { id: "mcu-08-keypad-7seg", note: "4×4 矩阵键盘扫描与数码管键值显示" },
        { id: "mcu-02-lcd1602", note: "LCD1602 字符液晶双页显示" },
        { id: "mcu-04-stepper-motor", note: "四相八拍步进电机驱动" },
        { id: "mcu-06-digital-clock", note: "六位数码管多功能数字时钟" },
      ],
    },
  ];
  const isMobile = window.matchMedia("(max-width: 768px)").matches;

  const state = {
    catalog: null,
    category: "all",
    family: "all",
    firmware: "all",
    difficulty: "all",
    liveOnly: false,
    query: "",
    sort: "default",
    view: (() => { try { return localStorage.getItem("p9lib_view") || "grid"; } catch (_) { return "grid"; } })(),
    animateCards: false,
    pageSize: isMobile ? 12 : 48,
    shownCount: isMobile ? 12 : 48,
    preset: "",
  };

  const $ = (id) => document.getElementById(id);
  const els = {
    searchInput: $("searchInput"), clearSearch: $("clearSearch"),
    learningPaths: $("learningPaths"),
    categoryTabs: $("categoryTabs"), categoryCards: $("categoryCards"),
    familySelect: $("familySelect"), sortSelect: $("sortSelect"),
    difficultyFilters: $("difficultyFilters"), firmwareFilters: $("firmwareFilters"),
    liveOnlyBtn: $("liveOnlyBtn"), liveOnlyState: $("liveOnlyState"),
    animToggle: $("animToggle"), animToggleLabel: $("animToggleLabel"),
    activeBar: $("activeBar"), activeChips: $("activeChips"),
    circuitGrid: $("circuitGrid"), loadMoreWrap: $("loadMoreWrap"), loadMoreBtn: $("loadMoreBtn"),
    emptyState: $("emptyState"), resultCount: $("resultCount"), resetFilters: $("resetFilters"),
    detailModal: $("detailModal"), modalContent: $("modalContent"), modalClose: $("modalClose"),
    lightbox: $("lightbox"), lightboxImg: $("lightboxImg"), lightboxViewport: $("lightboxViewport"),
    lightboxZoom: $("lightboxZoom"), lightboxClose: $("lightboxClose"), lightboxCaption: $("lightboxCaption"),
    backToTop: $("backToTop"),
    themeIcon: $("themeIcon"),
    themeLabel: $("themeLabel"),
  };
  const customSelects = [];

  function refreshCustomSelect(select) {
    const c = select && select._custom;
    if (!c) return;
    const { trigger, menu } = c;
    const optionHtml = (opt) => {
      const selected = opt.value === select.value;
      return `<button type="button" class="select-option" role="option" data-value="${esc(opt.value)}" aria-selected="${selected}">${esc(opt.textContent)}</button>`;
    };
    let html = "";
    [...select.children].forEach((child) => {
      if (child.tagName === "OPTGROUP") {
        html += `<div class="select-group-label" role="presentation">${esc(child.label)}</div>`;
        [...child.children].forEach((opt) => { if (opt.tagName === "OPTION") html += optionHtml(opt); });
      } else if (child.tagName === "OPTION") {
        html += optionHtml(child);
      }
    });
    menu.innerHTML = html;
    const selOpt = select.options[select.selectedIndex];
    const text = selOpt ? selOpt.textContent : "";
    trigger.querySelector(".select-value").textContent = text || "请选择";
    trigger.title = text;
    trigger.disabled = select.disabled;
  }

  function initCustomSelect(select) {
    if (!select) return;
    const wrap = select.closest(".select-wrap");
    if (!wrap || wrap.dataset.enhanced) return;
    wrap.dataset.enhanced = "1";
    wrap.classList.add("select-enhanced");
    select.classList.remove("select-input");
    select.classList.add("select-native");
    select.tabIndex = -1;
    select.setAttribute("aria-hidden", "true");

    const trigger = document.createElement("button");
    trigger.type = "button";
    trigger.className = "select-trigger select-input";
    trigger.setAttribute("role", "combobox");
    trigger.setAttribute("aria-haspopup", "listbox");
    trigger.setAttribute("aria-expanded", "false");
    const ariaLabel = select.getAttribute("aria-label");
    if (ariaLabel) trigger.setAttribute("aria-label", ariaLabel);
    trigger.innerHTML = `<span class="select-value"></span>`;

    const menu = document.createElement("div");
    menu.className = "select-menu";
    menu.id = `${select.id}Menu`;
    menu.setAttribute("role", "listbox");
    if (ariaLabel) menu.setAttribute("aria-label", ariaLabel);
    menu.hidden = true;
    trigger.setAttribute("aria-controls", menu.id);
    wrap.append(trigger, menu);
    select._custom = { wrap, trigger, menu };
    customSelects.push(select);

    const close = (focusTrigger = false) => {
      if (menu.hidden) return;
      menu.hidden = true;
      trigger.setAttribute("aria-expanded", "false");
      wrap.classList.remove("open");
      if (focusTrigger) trigger.focus();
    };
    const open = () => {
      customSelects.forEach((other) => {
        const c = other._custom;
        if (other !== select && c && !c.menu.hidden) {
          c.menu.hidden = true;
          c.trigger.setAttribute("aria-expanded", "false");
          c.wrap.classList.remove("open");
        }
      });
      menu.hidden = false;
      trigger.setAttribute("aria-expanded", "true");
      wrap.classList.add("open");
      const cur = menu.querySelector('.select-option[aria-selected="true"]');
      if (cur) cur.scrollIntoView({ block: "nearest" });
    };
    const choose = (value) => {
      if (select.value !== value) {
        select.value = value;
        select.dispatchEvent(new Event("change", { bubbles: true }));
      }
      close(true);
    };

    trigger.addEventListener("click", () => { menu.hidden ? open() : close(); });
    trigger.addEventListener("keydown", (e) => {
      if (e.key === "ArrowDown" || e.key === "ArrowUp") {
        e.preventDefault();
        if (menu.hidden) open();
        const opts = [...menu.querySelectorAll(".select-option")];
        const curIdx = opts.findIndex((o) => o.getAttribute("aria-selected") === "true");
        const next = e.key === "ArrowDown" ? Math.min(opts.length - 1, curIdx + 1) : Math.max(0, curIdx - 1);
        if (opts[next]) opts[next].focus();
      } else if (e.key === "Escape") {
        close();
      }
    });
    menu.addEventListener("click", (e) => {
      const opt = e.target.closest(".select-option");
      if (opt) choose(opt.dataset.value);
    });
    menu.addEventListener("keydown", (e) => {
      const opts = [...menu.querySelectorAll(".select-option")];
      const idx = opts.indexOf(document.activeElement);
      if (e.key === "ArrowDown") { e.preventDefault(); opts[Math.min(opts.length - 1, idx + 1)]?.focus(); }
      else if (e.key === "ArrowUp") { e.preventDefault(); if (idx <= 0) trigger.focus(); else opts[idx - 1].focus(); }
      else if (e.key === "Home") { e.preventDefault(); opts[0]?.focus(); }
      else if (e.key === "End") { e.preventDefault(); opts[opts.length - 1]?.focus(); }
      else if (e.key === "Enter" || e.key === " ") {
        if (idx >= 0) { e.preventDefault(); choose(opts[idx].dataset.value); }
      } else if (e.key === "Escape") { e.preventDefault(); close(true); }
      else if (e.key === "Tab") { close(); }
    });
    if (select.id) {
      const label = document.querySelector(`label[for="${select.id}"]`);
      if (label) label.addEventListener("click", (e) => { e.preventDefault(); trigger.focus(); open(); });
    }
    refreshCustomSelect(select);
  }

  document.addEventListener("click", (e) => {
    customSelects.forEach((select) => {
      const c = select._custom;
      if (c && !c.wrap.contains(e.target)) {
        c.menu.hidden = true;
        c.trigger.setAttribute("aria-expanded", "false");
        c.wrap.classList.remove("open");
      }
    });
  });

  const esc = (str) => String(str == null ? "" : str)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;").replace(/'/g, "&#39;");

  function familyOf(item) {
    const defs = FAMILIES[item.category] || [];
    const s = [item.title, item.subtitle, (item.tags || []).join(" "), (item.components || []).join(" ")].join(" ");
    for (const f of defs) if (f.match(s, item)) return f.id;
    return "logic-gate";
  }

  function familyName(id) { return FAM_MAP[id] || "全部系列"; }
  function catMeta(id) {
    if (!state.catalog) return { name: id, accent: "#38bdf8", icon: "grid" };
    return state.catalog.categories.find((c) => c.id === id) || { name: id, accent: "#38bdf8", icon: "grid" };
  }
  function catColor(id) { return catMeta(id).accent || "#38bdf8"; }

  function applyTheme(theme) {
    const isDark = theme === "dark";
    document.documentElement.setAttribute("data-theme", theme);
    // 图标与文字展示「当前模式」：深色显示月亮 + 深色，浅色显示太阳 + 浅色
    els.themeIcon.innerHTML = `<use href="#i-${isDark ? "moon" : "sun"}"/>`;
    if (els.themeLabel) els.themeLabel.textContent = isDark ? "深色" : "浅色";
    const btn = $("themeToggle");
    if (btn) {
      const tip = `当前${isDark ? "深色" : "浅色"}模式，点击切换为${isDark ? "浅色" : "深色"}`;
      btn.title = tip;
      btn.setAttribute("aria-label", tip);
      btn.setAttribute("aria-pressed", String(isDark));
    }
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", isDark ? "#0b1220" : "#f4f7fb");
    try { localStorage.setItem("p9lib_theme", theme); } catch (_) {}
  }

  function copyText(text, btn) {
    const done = () => {
      if (!btn) return;
      const old = btn.textContent;
      btn.textContent = "已复制 ✓";
      setTimeout(() => { btn.textContent = old; }, 1600);
    };
    const fallback = () => {
      const ta = document.createElement("textarea");
      ta.value = text;
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      try { document.execCommand("copy"); } catch (_) {}
      document.body.removeChild(ta);
      done();
    };
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(text).then(done).catch(fallback);
    } else {
      fallback();
    }
  }

  function resetPageSize() { state.shownCount = state.pageSize; }

  function searchMatch(item) {
    if (!state.query) return true;
    const hay = [
      item.id, item.title, item.subtitle, item.summary,
      (item.tags || []).join(" "), (item.components || []).join(" "),
      familyName(familyOf(item)),
    ].join(" ").toLowerCase();
    return state.query.toLowerCase().split(/\s+/).filter(Boolean).every((tok) => hay.includes(tok));
  }

  function queryTokens() {
    return state.query.toLowerCase().split(/\s+/).filter(Boolean);
  }

  // 搜索命中高亮：按空格分词、忽略大小写，先转义 HTML 再包裹 <mark>
  function highlightText(text) {
    const raw = String(text == null ? "" : text);
    const tokens = queryTokens();
    if (!tokens.length) return esc(raw);
    const pattern = tokens
      .map((t) => t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"))
      .sort((a, b) => b.length - a.length)
      .join("|");
    const re = new RegExp(`(${pattern})`, "gi");
    return raw.split(re).map((part, idx) => (idx % 2 ? `<mark class="q-mark">${esc(part)}</mark>` : esc(part))).join("");
  }

  function filteredCircuits() {
    if (!state.catalog) return [];
    const list = state.catalog.circuits.filter((item) => {
      if (state.category !== "all" && item.category !== state.category) return false;
      if (state.family !== "all" && familyOf(item) !== state.family) return false;
      if (state.firmware === "hardware" && item.hasFirmware) return false;
      if (state.firmware === "firmware" && !item.hasFirmware) return false;
      if (state.difficulty !== "all" && item.difficulty !== state.difficulty) return false;
      if (state.liveOnly && !item.hasAnimation) return false;
      return searchMatch(item);
    });
    if (state.sort !== "default") {
      list.sort((a, b) => {
        if (state.sort === "diff-asc") return (DIFF_RANK[a.difficulty] || 5) - (DIFF_RANK[b.difficulty] || 5) || a._idx - b._idx;
        if (state.sort === "diff-desc") return (DIFF_RANK[b.difficulty] || 0) - (DIFF_RANK[a.difficulty] || 0) || a._idx - b._idx;
        return a.id.localeCompare(b.id, "en", { numeric: true });
      });
    } else {
      list.sort((a, b) => a._idx - b._idx);
    }
    return list;
  }

  function hasActiveFilters() {
    return state.category !== "all" || state.family !== "all" || state.firmware !== "all"
      || state.difficulty !== "all" || state.liveOnly || !!state.query || state.sort !== "default";
  }

  function renderCategories(scrollActive = false) {
    const cats = state.catalog.categories;
    els.categoryTabs.innerHTML = cats.map((c) => {
      const count = c.id === "all" ? state.catalog.circuits.length : state.catalog.circuits.filter((i) => i.category === c.id).length;
      const active = state.category === c.id;
      return `<button type="button" role="tab" aria-selected="${active}" class="cat-tab${active ? " active" : ""}" data-cat="${esc(c.id)}" style="--cat-color:${c.accent || "#38bdf8"}">
        ${icon(c.icon || "grid")}<span>${esc(c.name)}</span><span class="tab-n">${count}</span>
      </button>`;
    }).join("");

    els.categoryCards.querySelectorAll(".cat-guide-card").forEach((card) => {
      card.classList.toggle("active", card.dataset.cat === state.category);
    });

    if (scrollActive) {
      const activeEl = els.categoryTabs.querySelector(".cat-tab.active");
      if (activeEl) {
        const wrap = els.categoryTabs;
        wrap.scrollTo({ left: Math.max(0, activeEl.offsetLeft - wrap.clientWidth / 2 + activeEl.clientWidth / 2), behavior: "smooth" });
      }
    }
  }

  function renderCategoryCards() {
    const cats = state.catalog.categories.filter((c) => c.id !== "all");
    els.categoryCards.innerHTML = cats.map((c) => {
      const items = state.catalog.circuits.filter((i) => i.category === c.id);
      const anim = items.filter((i) => i.hasAnimation).length;
      const chips = (c.chips || []).slice(0, 4).map((ch) => `<span class="cgc-chip">${esc(ch)}</span>`).join("");
      return `<button type="button" class="cat-guide-card" data-cat="${esc(c.id)}" style="--cat-color:${c.accent || "#38bdf8"}">
        <div class="cgc-head"><span class="cgc-icon">${icon(c.icon || "grid")}</span><span class="cgc-count">${items.length}</span></div>
        <h3>${esc(c.name)}</h3>
        <p class="cgc-desc">${esc(c.desc)}</p>
        <div class="cgc-chips">${chips}</div>
        <div class="cgc-foot"><span>进入分类 ${icon("arrow-right")}</span><span>${anim} 个 LIVE</span></div>
      </button>`;
    }).join("");
  }

  function renderLearningPaths() {
    if (!els.learningPaths || !state.catalog) return;
    const byId = new Map(state.catalog.circuits.map((c) => [c.id, c]));
    els.learningPaths.innerHTML = LEARNING_PATHS.map((path, pi) => {
      const steps = path.steps.map((st, si) => {
        const item = byId.get(st.id);
        const title = item ? item.title : st.id;
        const diff = item ? item.difficulty : "";
        return `<button type="button" class="path-step" data-path-open="${esc(st.id)}" title="点击打开：${esc(title)}">
          <span class="path-step-no">${String(si + 1).padStart(2, "0")}</span>
          <span class="path-step-text"><strong>${esc(title)}</strong><small>${esc(st.note)}</small></span>
          ${diff ? `<span class="diff-pill diff-${esc(diff)}">${esc(diff)}</span>` : ""}
          ${icon("chev-r", "icon path-step-arrow")}
        </button>`;
      }).join("");
      return `<article class="path-card" style="--path-accent:${path.accent}">
        <div class="path-head">
          <span class="path-index">路径 ${String(pi + 1).padStart(2, "0")}</span>
          <span class="path-badge">${esc(path.badge)}</span>
        </div>
        <h3>${esc(path.title)}</h3>
        <p class="path-desc">${esc(path.desc)}</p>
        <div class="path-steps">${steps}</div>
        <button type="button" class="path-more" data-path-cat="${esc(path.category)}">进入「${esc(catMeta(path.category).name)}」门类 ${icon("arrow-right")}</button>
      </article>`;
    }).join("");
  }

  function renderFamilySelect() {
    const counts = {};
    state.catalog.circuits.forEach((item) => {
      if (state.category !== "all" && item.category !== state.category) return;
      const fid = familyOf(item);
      counts[fid] = (counts[fid] || 0) + 1;
    });

    let opts = "";
    if (state.category === "all") {
      opts += `<option value="all">全部器件 / 功能系列（也可按下方分组挑选）</option>`;
      state.catalog.categories.filter((c) => c.id !== "all").forEach((c) => {
        const group = (FAMILIES[c.id] || [])
          .filter((f) => counts[f.id] > 0)
          .map((f) => `<option value="${f.id}">${esc(f.name)}（${counts[f.id]}）</option>`).join("");
        opts += `<optgroup label="${esc(c.name)}">${group}</optgroup>`;
      });
    } else {
      const total = Object.values(counts).reduce((a, b) => a + b, 0);
      opts += `<option value="all">全部 ${esc(catMeta(state.category).name)} 系列（${total}）</option>`;
      opts += (FAMILIES[state.category] || [])
        .filter((f) => counts[f.id] > 0)
        .map((f) => `<option value="${f.id}">${esc(f.name)}（${counts[f.id]}）</option>`).join("");
    }
    els.familySelect.innerHTML = opts;
    els.familySelect.value = state.family;
    refreshCustomSelect(els.familySelect);
  }

  function cardHtml(item) {
    const fid = familyOf(item);
    const famLabel = familyName(fid);
    const tags = (item.tags || []).filter((t) => t !== famLabel && t !== catMeta(item.category).name).slice(0, 3).map((t) => `<span class="tag">${esc(t)}</span>`).join("");
    const imgSrc = state.animateCards && item.hasAnimation && item.animation ? item.animation : item.cover;
    const liveBadge = item.hasAnimation
      ? `<span class="thumb-live"><i></i>LIVE 实测</span>`
      : `<span class="thumb-live is-static">静态直流</span>`;
    return `<article class="circuit-card" data-id="${esc(item.id)}" style="--cat-color:${catColor(item.category)}">
      <div class="card-thumb" data-open title="点击查看详情与实机演示">
        <img src="${esc(imgSrc)}" alt="${esc(item.title)}" width="1280" height="800" loading="lazy" decoding="async" />
        <div class="thumb-top-left">
          <span class="thumb-pill ${item.hasFirmware ? "mcu" : "fw"}">${item.hasFirmware ? "含固件源码" : "纯硬件免代码"}</span>
        </div>
        ${liveBadge}
      </div>
      <div class="card-body">
        <div class="card-topline">
          <span class="cat-chip">${esc(catMeta(item.category).name)}</span>
          <span class="diff-pill diff-${esc(item.difficulty)}">${esc(item.difficulty)}</span>
        </div>
        <h3 class="card-title" data-open title="${esc(item.title)}">${highlightText(item.title)}</h3>
        <p class="card-sub">${highlightText(item.subtitle || item.summary)}</p>
        <div class="card-tags">
          <span class="fam-chip">${esc(famLabel)}</span>
          ${tags}
        </div>
      </div>
      <div class="card-actions">
        <button type="button" class="btn btn-main" data-open>详情与演示</button>
        <div class="list-dl-row">
          <a class="btn btn-dl" href="${esc(item.pdsprjUrl)}" title="下载 Proteus 工程文件 .pdsprj">.pdsprj</a>
          <a class="btn btn-dl" href="${esc(item.zipUrl)}" title="下载完整 ZIP 工程包（${esc(item.zipSize)}）">ZIP</a>
        </div>
      </div>
    </article>`;
  }

  function updateActiveBar() {
    const chips = [];
    const pushChip = (key, label) => chips.push(`<span class="af-chip">${esc(label)}<button type="button" data-clear="${key}" aria-label="移除筛选 ${esc(label)}">×</button></span>`);
    if (state.category !== "all") pushChip("category", `门类：${catMeta(state.category).name}`);
    if (state.family !== "all") pushChip("family", `系列：${familyName(state.family)}`);
    if (state.firmware !== "all") pushChip("firmware", state.firmware === "hardware" ? "纯硬件免代码" : "含单片机固件");
    if (state.difficulty !== "all") pushChip("difficulty", `难度：${state.difficulty}`);
    if (state.liveOnly) pushChip("liveOnly", "只看 LIVE 动画电路");
    if (state.sort !== "default") pushChip("sort", `排序：${els.sortSelect.options[els.sortSelect.selectedIndex].textContent}`);
    if (state.query) pushChip("query", `搜索：“${state.query}”`);

    els.activeBar.classList.toggle("hidden", chips.length === 0);
    els.activeChips.innerHTML = chips.join("");
    els.resetFilters.classList.toggle("is-active", hasActiveFilters());

    document.querySelectorAll(".preset-chip").forEach((btn) => {
      btn.classList.toggle("active", state.preset === btn.dataset.preset);
    });
  }

  function syncControls() {
    els.difficultyFilters.querySelectorAll("[data-diff]").forEach((b) => b.classList.toggle("active", b.dataset.diff === state.difficulty));
    els.firmwareFilters.querySelectorAll("[data-fw]").forEach((b) => b.classList.toggle("active", b.dataset.fw === state.firmware));
    els.liveOnlyBtn.classList.toggle("active", state.liveOnly);
    els.liveOnlyBtn.setAttribute("aria-pressed", String(state.liveOnly));
    els.liveOnlyState.textContent = state.liveOnly ? "开" : "关";
    els.animToggle.classList.toggle("active", state.animateCards);
    els.animToggle.setAttribute("aria-pressed", String(state.animateCards));
    els.animToggleLabel.textContent = state.animateCards ? "开" : "关";
    els.sortSelect.value = state.sort;
    refreshCustomSelect(els.sortSelect);
    refreshCustomSelect(els.familySelect);
    if (els.searchInput.value !== state.query) els.searchInput.value = state.query;
    els.clearSearch.classList.toggle("show", !!state.query);
    document.querySelectorAll("#viewSwitch .view-btn").forEach((b) => b.classList.toggle("active", b.dataset.view === state.view));
  }

  function updateResultCount(shown, filteredTotal) {
    if (!state.catalog) return;
    const total = state.catalog.totalCircuits;
    els.resultCount.textContent = shown < filteredTotal
      ? `共找到 ${filteredTotal} / ${total} 个电路（当前显示 ${shown}）`
      : `共找到 ${filteredTotal} / ${total} 个电路`;
  }

  function renderGrid() {
    const filtered = filteredCircuits();
    const slice = filtered.slice(0, state.shownCount);
    els.circuitGrid.classList.toggle("list-view", state.view === "list");
    els.circuitGrid.innerHTML = slice.map(cardHtml).join("");
    els.emptyState.classList.toggle("hidden", filtered.length > 0);
    updateResultCount(slice.length, filtered.length);

    const remaining = filtered.length - slice.length;
    els.loadMoreWrap.classList.toggle("hidden", remaining <= 0);
    if (remaining > 0) {
      els.loadMoreBtn.textContent = `加载更多（还有 ${remaining} 个未显示）`;
    }

    syncControls();
    updateActiveBar();
  }

  function resetFiltersAll() {
    Object.assign(state, { category: "all", family: "all", firmware: "all", difficulty: "all", liveOnly: false, query: "", sort: "default", preset: "" });
    resetPageSize();
    renderCategories(true);
    renderFamilySelect();
    renderGrid();
  }

  function selectCategory(catId, scrollToCatalog = false) {
    state.category = catId;
    state.family = "all";
    state.preset = "";
    resetPageSize();
    renderCategories(true);
    renderFamilySelect();
    renderGrid();
    if (scrollToCatalog) $("catalog").scrollIntoView({ behavior: "smooth", block: "start" });
  }

  /* ---------------- 详情弹窗与画廊 ---------------- */
  let galleryState = { images: [], idx: 0, show: null, swipedAt: 0 };
  let modalLastFocus = null;
  let lightboxLastFocus = null;

  function trapFocus(container, event) {
    const focusables = [...container.querySelectorAll(
      'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'
    )].filter((el) => el.offsetParent !== null);
    if (!focusables.length) return;
    const first = focusables[0];
    const last = focusables[focusables.length - 1];
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first.focus();
    }
  }

  function openDetail(id, pushHistory = true) {
    const item = state.catalog.circuits.find((c) => c.id === id);
    if (!item) return;

    const wasOpen = !els.detailModal.classList.contains("hidden");
    if (!wasOpen) modalLastFocus = document.activeElement;

    const images = (item.images && item.images.length) ? item.images : [{ src: item.cover, label: "静态全图" }];
    const cat = catMeta(item.category);
    const fid = familyOf(item);
    const playCmd = `python scripts/pipeline.py play ${item.id}`;

    const thumbs = images.map((im, idx) => `<button type="button" class="g-thumb${idx === 0 ? " active" : ""}" data-idx="${idx}" aria-label="查看第 ${idx + 1} 张图：${esc(im.label)}"><img src="${esc(im.src)}" alt="" loading="lazy" /></button>`).join("");
    const analysisFormulas = Array.isArray(item.formulas) ? item.formulas : [];
    const analysisTriggers = Array.isArray(item.triggerFeedback) ? item.triggerFeedback : [];
    const analysisHtml = `
      <div class="analysis-grid">
        <section class="analysis-panel analysis-logic">
          <div class="analysis-head">
            <span class="analysis-icon">${icon("cpu")}</span>
            <div><span class="analysis-kicker">LOGIC ANALYSIS</span><h4>逻辑分析</h4></div>
          </div>
          <p class="analysis-text">${esc(item.logicAnalysis || "暂无逻辑分析")}</p>
        </section>
        <section class="analysis-panel analysis-formulas">
          <div class="analysis-head">
            <span class="analysis-icon">${icon("calculator")}</span>
            <div><span class="analysis-kicker">KEY FORMULAS</span><h4>计算公式</h4></div>
          </div>
          <div class="formula-list">${analysisFormulas.map((f) => `
            <div class="formula-item">
              <div class="formula-name">${esc(f.name || "")}</div>
              <div class="formula-expr">${esc(f.expression || "")}</div>
              ${f.note ? `<div class="formula-note">${esc(f.note)}</div>` : ""}
            </div>`).join("")}</div>
        </section>
      </div>
      <section class="analysis-panel analysis-triggers">
        <div class="analysis-head">
          <span class="analysis-icon">${icon("spark")}</span>
          <div><span class="analysis-kicker">TRIGGER &amp; FEEDBACK</span><h4>行为触发与反馈</h4></div>
        </div>
        <div class="tf-list">${analysisTriggers.map((t, idx) => `
          <div class="tf-row">
            <div class="tf-cell tf-trigger"><span class="tf-badge">触发 ${idx + 1}</span><span>${esc(t.trigger || "")}</span></div>
            <div class="tf-arrow" aria-hidden="true">→</div>
            <div class="tf-cell tf-feedback"><span class="tf-badge tf-badge-fb">反馈</span><span>${esc(t.feedback || "")}</span></div>
          </div>`).join("")}</div>
      </section>`;

    els.modalContent.innerHTML = `
      <div class="modal-header" style="--cat-color:${cat.accent}">
        <div class="breadcrumb">
          <span class="crumb-cat">${esc(cat.name)}</span><span>/</span>
          <span>${esc(familyName(fid))}</span><span>/</span>
          <span style="font-family:var(--font-mono)">${esc(item.id)}</span>
        </div>
        <div class="modal-pills">
          <span class="diff-pill diff-${esc(item.difficulty)}">${esc(item.difficulty)}</span>
          <span class="modal-pill">${item.hasFirmware ? "含 51 固件源码与 HEX" : "纯硬件免代码"}</span>
          <span class="modal-pill">${item.hasAnimation ? "含 LIVE 实操动画" : "静态电压实测"}</span>
          <span class="modal-pill">Proteus 9.1 SP2 验证</span>
        </div>
        <h2 id="modalTitle">${esc(item.title)}</h2>
        <p class="modal-sub">${esc(item.subtitle || "")}</p>
      </div>
      <div class="gallery">
        <div class="gallery-stage">
          <div class="gallery-img-wrap" id="galleryStage" title="点击放大查看元件与电压表细节">
            <img id="stageImg" src="${esc(images[0].src)}" alt="${esc(item.title)}" />
          </div>
          ${images.length > 1 ? `<button type="button" class="g-nav prev" id="gPrev" aria-label="上一张">${icon("chev-l")}</button>
          <button type="button" class="g-nav next" id="gNext" aria-label="下一张">${icon("chev-r")}</button>` : ""}
          <div class="gallery-caption"><span id="stageLabel">${esc(images[0].label)}</span><span class="g-idx" id="stageIdx">1 / ${images.length}</span></div>
        </div>
        ${images.length > 1 ? `<div class="gallery-thumbs" id="galleryThumbs">${thumbs}</div>` : ""}
      </div>
      <div class="modal-dl-bar">
        <a class="dl-card primary" href="${esc(item.zipUrl)}">
          <div class="dl-text"><span class="dl-title">下载完整 ZIP 工程包（推荐）</span><span class="dl-meta">含 .pdsprj、SDF 网表、日志截图${item.hasFirmware ? "、HEX 与源码" : ""} · ${esc(item.zipSize)}</span></div>
          <span class="dl-icon">${icon("download")}</span>
        </a>
        <a class="dl-card" href="${esc(item.pdsprjUrl)}">
          <div class="dl-text"><span class="dl-title">仅下载 .pdsprj 工程</span><span class="dl-meta">Proteus 9.1 直接双击打开 · ${esc(item.pdsprjSize)}</span></div>
          <span class="dl-icon">${icon("arrow-right")}</span>
        </a>
      </div>
      <div class="cmd-repro">
        <div class="cmd-left"><span style="color:#34d399">${icon("terminal")}</span><code id="reproCmd">${esc(playCmd)}</code></div>
        <button type="button" class="mini-copy" data-copy-cmd="${esc(playCmd)}">复制命令</button>
      </div>
      <div class="usage-banner"><strong>上机提示</strong>${esc(item.usageNote || "在 Proteus 9.1 中打开工程后，点击左下角运行按钮即可开始仿真。")}</div>
      <div class="detail-grid">
        <div class="detail-box">
          <h4>功能原理与实验亮点</h4>
          <p>${esc(item.summary)}</p>
          ${(item.highlights && item.highlights.length) ? `<ul class="hl-list">${item.highlights.map((h) => `<li>${esc(h)}</li>`).join("")}</ul>` : ""}
        </div>
        <div class="detail-box">
          <h4>核心元器件清单（BOM）</h4>
          <div class="bom-chips">${(item.components || []).map((c) => `<span class="bom-chip">${esc(c)}</span>`).join("")}</div>
        </div>
      </div>
      ${analysisHtml}
      ${item.sourceCode ? `<div class="code-panel">
        <div class="code-head"><span>51 单片机固件源码（${esc(item.sourceFile || "main.c / main.asm")}）</span><button type="button" class="copy-code-btn" id="copyCodeBtn">复制源码</button></div>
        <pre><code id="codeBlock">${esc(item.sourceCode)}</code></pre>
      </div>` : ""}
    `;

    let activeIdx = 0;
    const panel = els.detailModal.querySelector(".modal-panel");
    const showGalleryImage = (idx) => {
      const len = images.length;
      activeIdx = (idx + len) % len;
      const im = images[activeIdx];
      const stageImg = $("stageImg");
      stageImg.src = im.src;
      stageImg.dataset.isAnim = im.isAnimation ? "1" : "0";
      $("stageLabel").textContent = im.label;
      $("stageIdx").textContent = `${activeIdx + 1} / ${len}`;
      els.modalContent.querySelectorAll(".g-thumb").forEach((t) => t.classList.toggle("active", Number(t.dataset.idx) === activeIdx));
      const activeThumb = els.modalContent.querySelector(".g-thumb.active");
      const strip = $("galleryThumbs");
      if (activeThumb && strip) {
        strip.scrollTo({ left: activeThumb.offsetLeft - strip.clientWidth / 2 + activeThumb.clientWidth / 2, behavior: "smooth" });
      }
    };
    galleryState = { images, get idx() { return activeIdx; }, show: showGalleryImage, swipedAt: 0 };

    if (images.length > 1) {
      $("gPrev").addEventListener("click", (e) => { e.stopPropagation(); showGalleryImage(activeIdx - 1); });
      $("gNext").addEventListener("click", (e) => { e.stopPropagation(); showGalleryImage(activeIdx + 1); });
      els.modalContent.querySelectorAll(".g-thumb").forEach((t) => {
        t.addEventListener("click", () => showGalleryImage(Number(t.dataset.idx)));
      });
    }

    const stage = $("galleryStage");
    stage.addEventListener("click", () => {
      if (Date.now() - galleryState.swipedAt < 260) return;
      openLightbox(images[activeIdx].src, images[activeIdx].label);
    });
    let touchX = 0, touchY = 0;
    stage.addEventListener("touchstart", (e) => { touchX = e.touches[0].clientX; touchY = e.touches[0].clientY; }, { passive: true });
    stage.addEventListener("touchend", (e) => {
      const dx = e.changedTouches[0].clientX - touchX;
      const dy = e.changedTouches[0].clientY - touchY;
      if (Math.abs(dx) > 45 && Math.abs(dx) > Math.abs(dy) * 1.3) {
        galleryState.swipedAt = Date.now();
        showGalleryImage(activeIdx + (dx < 0 ? 1 : -1));
      }
    }, { passive: true });

    els.modalContent.querySelectorAll("[data-copy-cmd]").forEach((b) => b.addEventListener("click", () => copyText(b.dataset.copyCmd, b)));
    const codeBtn = $("copyCodeBtn");
    if (codeBtn) codeBtn.addEventListener("click", () => copyText(item.sourceCode, codeBtn));

    els.detailModal.classList.remove("hidden");
    els.detailModal.setAttribute("aria-hidden", "false");
    document.body.style.overflow = "hidden";
    panel.scrollTop = 0;
    if (!wasOpen && els.modalClose) els.modalClose.focus({ preventScroll: true });

    if (pushHistory) {
      try { history.pushState({ p9modal: true, id: item.id }, "", "#" + encodeURIComponent(item.id)); } catch (_) {}
    } else if (location.hash !== "#" + encodeURIComponent(item.id)) {
      try { history.replaceState({ p9modal: true, id: item.id }, "", "#" + encodeURIComponent(item.id)); } catch (_) {}
    }
  }

  function hideModalDom() {
    els.detailModal.classList.add("hidden");
    els.detailModal.setAttribute("aria-hidden", "true");
    document.body.style.overflow = "";
    if (modalLastFocus && typeof modalLastFocus.focus === "function") {
      try { modalLastFocus.focus({ preventScroll: true }); } catch (_) {}
    }
    modalLastFocus = null;
  }

  function closeModal() {
    hideModalDom();
    if (history.state && history.state.p9modal) {
      try { history.back(); } catch (_) {}
    } else if (location.hash && location.hash.length > 1) {
      try { history.replaceState(null, "", location.pathname + location.search); } catch (_) {}
    }
  }

  /* ---------------- Lightbox ---------------- */
  function openLightbox(src, label) {
    lightboxLastFocus = document.activeElement;
    els.lightboxImg.src = src;
    els.lightboxCaption.textContent = `${label}（点击图片或右上角按钮可放大查看元件引脚与电压表读数）`;
    els.lightboxViewport.classList.remove("zoomed");
    els.lightboxZoom.textContent = "放大看细节";
    els.lightbox.classList.remove("hidden");
    els.lightbox.setAttribute("aria-hidden", "false");
    document.body.style.overflow = "hidden";
    if (els.lightboxClose) els.lightboxClose.focus({ preventScroll: true });
  }

  function closeLightbox() {
    els.lightbox.classList.add("hidden");
    els.lightbox.setAttribute("aria-hidden", "true");
    if (els.detailModal.classList.contains("hidden")) document.body.style.overflow = "";
    if (lightboxLastFocus && typeof lightboxLastFocus.focus === "function") {
      try { lightboxLastFocus.focus({ preventScroll: true }); } catch (_) {}
    }
    lightboxLastFocus = null;
  }

  /* ---------------- 事件绑定 ---------------- */
  els.themeToggleInit = true;
  applyTheme(document.documentElement.getAttribute("data-theme") || "dark");
  try {
    const saved = localStorage.getItem("p9lib_theme");
    if (saved === "dark" || saved === "light") applyTheme(saved);
  } catch (_) {}
  $("themeToggle").addEventListener("click", () => {
    applyTheme(document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark");
  });

  document.addEventListener("click", (e) => {
    const copyBtn = e.target.closest("[data-copy-target]");
    if (copyBtn) {
      const target = $(copyBtn.dataset.copyTarget);
      if (target) copyText(target.textContent, copyBtn);
    }
  });

  els.circuitGrid.addEventListener("click", (e) => {
    const openTrigger = e.target.closest("[data-open]");
    if (!openTrigger) return;
    const card = e.target.closest(".circuit-card");
    if (card) openDetail(card.dataset.id);
  });

  els.categoryTabs.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-cat]");
    if (btn) selectCategory(btn.dataset.cat, false);
  });

  els.categoryCards.addEventListener("click", (e) => {
    const card = e.target.closest("[data-cat]");
    if (card) selectCategory(card.dataset.cat, true);
  });

  if (els.learningPaths) {
    els.learningPaths.addEventListener("click", (e) => {
      const step = e.target.closest("[data-path-open]");
      if (step) { openDetail(step.dataset.pathOpen); return; }
      const more = e.target.closest("[data-path-cat]");
      if (more) selectCategory(more.dataset.pathCat, true);
    });
  }
  document.querySelectorAll(".search-kbd").forEach((kbd) => {
    kbd.addEventListener("click", () => els.searchInput.focus());
  });

  els.familySelect.addEventListener("change", () => {
    state.family = els.familySelect.value;
    state.preset = "";
    resetPageSize();
    renderGrid();
  });

  els.sortSelect.addEventListener("change", () => {
    state.sort = els.sortSelect.value;
    resetPageSize();
    renderGrid();
  });

  els.difficultyFilters.addEventListener("click", (e) => {
    const b = e.target.closest("[data-diff]");
    if (!b) return;
    state.difficulty = b.dataset.diff;
    resetPageSize();
    renderGrid();
  });

  els.firmwareFilters.addEventListener("click", (e) => {
    const b = e.target.closest("[data-fw]");
    if (!b) return;
    state.firmware = b.dataset.fw;
    resetPageSize();
    renderGrid();
  });

  els.liveOnlyBtn.addEventListener("click", () => {
    state.liveOnly = !state.liveOnly;
    resetPageSize();
    renderGrid();
  });

  els.animToggle.addEventListener("click", () => {
    state.animateCards = !state.animateCards;
    renderGrid();
  });

  document.querySelectorAll(".preset-chip").forEach((btn) => {
    btn.addEventListener("click", () => {
      const key = btn.dataset.preset;
      if (state.preset === key) { resetFiltersAll(); return; }
      const p = PRESETS[key];
      Object.assign(state, { firmware: "all", difficulty: "all", liveOnly: false, query: "", sort: "default" });
      state.category = p.category;
      state.family = p.family;
      state.preset = key;
      resetPageSize();
      renderCategories(true);
      renderFamilySelect();
      renderGrid();
    });
  });

  $("viewSwitch").addEventListener("click", (e) => {
    const b = e.target.closest("[data-view]");
    if (!b) return;
    state.view = b.dataset.view;
    try { localStorage.setItem("p9lib_view", state.view); } catch (_) {}
    els.circuitGrid.classList.toggle("list-view", state.view === "list");
    document.querySelectorAll("#viewSwitch .view-btn").forEach((x) => x.classList.toggle("active", x.dataset.view === state.view));
  });

  let searchTimer = null;
  els.searchInput.addEventListener("input", () => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => {
      state.query = els.searchInput.value.trim();
      resetPageSize();
      renderGrid();
    }, 150);
  });

  els.clearSearch.addEventListener("click", () => {
    clearTimeout(searchTimer);
    state.query = "";
    els.searchInput.value = "";
    resetPageSize();
    renderGrid();
    els.searchInput.focus();
  });

  document.querySelectorAll(".hot-tag").forEach((btn) => {
    btn.addEventListener("click", () => {
      clearTimeout(searchTimer);
      state.query = btn.dataset.q;
      els.searchInput.value = btn.dataset.q;
      state.category = "all";
      state.family = "all";
      state.preset = "";
      resetPageSize();
      renderCategories(false);
      renderFamilySelect();
      renderGrid();
      $("catalog").scrollIntoView({ behavior: "smooth", block: "start" });
    });
  });

  $("browseBtn").addEventListener("click", () => $("catalog").scrollIntoView({ behavior: "smooth", block: "start" }));

  $("randomBtn").addEventListener("click", () => {
    if (!state.catalog) return;
    const pool = state.catalog.circuits;
    const pick = pool[Math.floor(Math.random() * pool.length)];
    openDetail(pick.id);
  });

  els.resetFilters.addEventListener("click", resetFiltersAll);
  $("emptyResetBtn").addEventListener("click", resetFiltersAll);

  els.activeChips.addEventListener("click", (e) => {
    const b = e.target.closest("[data-clear]");
    if (!b) return;
    const key = b.dataset.clear;
    switch (key) {
      case "liveOnly": state.liveOnly = false; break;
      case "category": state.category = "all"; state.preset = ""; break;
      case "family": state.family = "all"; state.preset = ""; break;
      case "firmware": state.firmware = "all"; break;
      case "difficulty": state.difficulty = "all"; break;
      case "sort": state.sort = "default"; break;
      case "query": state.query = ""; break;
      default: return;
    }
    resetPageSize();
    renderCategories(false);
    renderFamilySelect();
    renderGrid();
  });

  els.loadMoreBtn.addEventListener("click", () => {
    const filtered = filteredCircuits();
    const oldCount = state.shownCount;
    state.shownCount = Math.min(filtered.length, oldCount + state.pageSize);
    const html = filtered.slice(oldCount, state.shownCount).map(cardHtml).join("");
    els.circuitGrid.insertAdjacentHTML("beforeend", html);

    const remaining = filtered.length - state.shownCount;
    els.loadMoreWrap.classList.toggle("hidden", remaining <= 0);
    if (remaining > 0) els.loadMoreBtn.textContent = `加载更多（还有 ${remaining} 个未显示）`;
    updateResultCount(state.shownCount, filtered.length);
  });

  els.modalClose.addEventListener("click", closeModal);
  els.detailModal.addEventListener("click", (e) => { if (e.target === els.detailModal) closeModal(); });

  const toggleLightboxZoom = () => {
    const zoomed = els.lightboxViewport.classList.toggle("zoomed");
    els.lightboxZoom.textContent = zoomed ? "适应屏幕" : "放大看细节";
    if (zoomed) {
      requestAnimationFrame(() => {
        const vp = els.lightboxViewport;
        vp.scrollLeft = Math.max(0, (vp.scrollWidth - vp.clientWidth) / 2);
        vp.scrollTop = Math.max(0, (vp.scrollHeight - vp.clientHeight) / 4);
      });
    } else {
      els.lightboxViewport.scrollTop = 0;
      els.lightboxViewport.scrollLeft = 0;
    }
  };
  els.lightboxClose.addEventListener("click", closeLightbox);
  els.lightboxZoom.addEventListener("click", toggleLightboxZoom);
  els.lightboxImg.addEventListener("click", toggleLightboxZoom);

  if (els.backToTop) {
    const updateTopBtn = () => els.backToTop.classList.toggle("show", window.scrollY > 520);
    window.addEventListener("scroll", updateTopBtn, { passive: true });
    updateTopBtn();
    els.backToTop.addEventListener("click", () => window.scrollTo({ top: 0, behavior: "smooth" }));
  }

  window.addEventListener("popstate", () => {
    if (!els.lightbox.classList.contains("hidden")) closeLightbox();
    if (!els.detailModal.classList.contains("hidden")) hideModalDom();
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Tab") {
      if (!els.lightbox.classList.contains("hidden")) { trapFocus(els.lightbox, e); return; }
      if (!els.detailModal.classList.contains("hidden")) { trapFocus(els.detailModal, e); return; }
    }
    if (e.key === "Escape") {
      if (!els.lightbox.classList.contains("hidden")) closeLightbox();
      else if (!els.detailModal.classList.contains("hidden")) closeModal();
      return;
    }
    if ((e.key === "ArrowLeft" || e.key === "ArrowRight") && !els.detailModal.classList.contains("hidden") && els.lightbox.classList.contains("hidden")) {
      if (galleryState.show && galleryState.images.length > 1) {
        galleryState.show(galleryState.idx + (e.key === "ArrowRight" ? 1 : -1));
      }
    }
    const active = document.activeElement;
    const isTyping = active && (
      active.tagName === "INPUT"
      || active.tagName === "SELECT"
      || active.tagName === "TEXTAREA"
      || active.isContentEditable
    );
    if (e.key === "/" && !isTyping && els.detailModal.classList.contains("hidden")) {
      e.preventDefault();
      els.searchInput.focus();
    }
  });

  /* ---------------- 启动 ---------------- */
  initCustomSelect(els.familySelect);
  initCustomSelect(els.sortSelect);
  fetch("data/circuits.json?v=98a64dbb")
    .then((r) => {
      if (!r.ok) throw new Error("HTTP " + r.status);
      return r.json();
    })
    .then((data) => {
      data.circuits.forEach((item, idx) => { item._idx = idx; });
      state.catalog = data;
      $("statTotal").textContent = data.totalCircuits;
      $("statAnim").textContent = data.circuits.filter((c) => c.hasAnimation).length;
      $("statPureHw").textContent = data.circuits.filter((c) => !c.hasFirmware).length;
      const catCount = data.categories.filter((c) => c.id !== "all").length;
      $("statCategories").textContent = catCount;
      const famNote = $("statFamilyNote");
      if (famNote) {
        const famCount = Object.values(FAMILIES).reduce((acc, arr) => acc + arr.length, 0);
        famNote.textContent = `下含 ${famCount} 个器件子系列`;
      }
      $("catSummaryTag").textContent = `共 ${data.totalCircuits} 个电路 · ${catCount} 大门类`;
      $("statUpdated").textContent = `数据更新：${data.generatedAt || "2027-01-02"}`;

      renderLearningPaths();
      renderCategoryCards();
      renderCategories(false);
      renderFamilySelect();
      renderGrid();

      const hashId = decodeURIComponent((location.hash || "").replace(/^#/, ""));
      if (hashId && data.circuits.some((c) => c.id === hashId)) {
        openDetail(hashId, false);
      }
    })
    .catch((err) => {
      console.error(err);
      els.resultCount.textContent = "数据加载失败";
      els.emptyState.classList.remove("hidden");
    });
})();
