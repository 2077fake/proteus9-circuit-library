(() => {
  const state = {
    catalog: null,
    category: "all",
    firmware: "all",
    difficulty: "all",
    query: "",
    animateCards: true,
  };

  const els = {
    themeToggle: document.getElementById("themeToggle"),
    themeIcon: document.getElementById("themeIcon"),
    searchInput: document.getElementById("searchInput"),
    clearSearch: document.getElementById("clearSearch"),
    categoryTabs: document.getElementById("categoryTabs"),
    firmwareFilters: document.getElementById("firmwareFilters"),
    difficultyFilters: document.getElementById("difficultyFilters"),
    animToggle: document.getElementById("animToggle"),
    animToggleLabel: document.getElementById("animToggleLabel"),
    resultCount: document.getElementById("resultCount"),
    circuitGrid: document.getElementById("circuitGrid"),
    emptyState: document.getElementById("emptyState"),
    resetFilters: document.getElementById("resetFilters"),
    statTotal: document.getElementById("statTotal"),
    statCategories: document.getElementById("statCategories"),
    statPureHw: document.getElementById("statPureHw"),
    statUpdated: document.getElementById("statUpdated"),
    detailModal: document.getElementById("detailModal"),
    modalClose: document.getElementById("modalClose"),
    modalContent: document.getElementById("modalContent"),
    lightbox: document.getElementById("lightbox"),
    lightboxClose: document.getElementById("lightboxClose"),
    lightboxImg: document.getElementById("lightboxImg"),
    lightboxCaption: document.getElementById("lightboxCaption"),
  };

  // Theme setup
  const savedTheme = localStorage.getItem("p9lib_theme") || "dark";
  applyTheme(savedTheme);
  els.themeToggle.addEventListener("click", () => {
    const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    applyTheme(next);
    localStorage.setItem("p9lib_theme", next);
  });

  function applyTheme(theme) {
    document.documentElement.dataset.theme = theme;
    els.themeIcon.textContent = theme === "dark" ? "☀" : "☾";
  }

  function escapeHtml(text) {
    return String(text)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;");
  }

  function categoryName(id) {
    const found = (state.catalog?.categories || []).find((c) => c.id === id);
    return found ? found.name : id;
  }

  function filteredCircuits() {
    const q = state.query.trim().toLowerCase();
    return (state.catalog?.circuits || []).filter((item) => {
      if (state.category !== "all" && item.category !== state.category) return false;
      if (state.firmware === "hardware" && item.hasFirmware) return false;
      if (state.firmware === "firmware" && !item.hasFirmware) return false;
      if (state.difficulty !== "all" && item.difficulty !== state.difficulty) return false;
      if (q) {
        const haystack = [
          item.id,
          item.title,
          item.subtitle,
          item.summary,
          ...(item.components || []),
          ...(item.tags || []),
        ]
          .join(" ")
          .toLowerCase();
        if (!haystack.includes(q)) return false;
      }
      return true;
    });
  }

  function renderCategories() {
    const circuits = state.catalog.circuits;
    const counts = { all: circuits.length };
    for (const c of circuits) {
      counts[c.category] = (counts[c.category] || 0) + 1;
    }
    els.categoryTabs.innerHTML = state.catalog.categories
      .map(
        (cat) => `
        <button class="cat-tab ${state.category === cat.id ? "active" : ""}" data-cat="${cat.id}" type="button" role="tab">
          <span>${escapeHtml(cat.name)}</span>
          <span class="cat-count">${counts[cat.id] || 0}</span>
        </button>`
      )
      .join("");
    els.categoryTabs.querySelectorAll(".cat-tab").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.category = btn.dataset.cat;
        renderCategories();
        renderGrid();
      });
    });
  }

  function renderGrid() {
    const items = filteredCircuits();
    els.resultCount.textContent = `显示 ${items.length} / ${state.catalog.circuits.length} 个电路`;

    if (items.length === 0) {
      els.circuitGrid.innerHTML = "";
      els.emptyState.classList.remove("hidden");
      return;
    }
    els.emptyState.classList.add("hidden");

    els.circuitGrid.innerHTML = items
      .map(
        (item) => {
          const previewSrc =
            state.animateCards && item.hasAnimation && item.animation
              ? item.animation
              : item.cover;
          const liveBadge = item.hasAnimation
            ? `<span class="badge badge-live"><span class="live-dot"></span>LIVE 实操</span>`
            : "";
          return `
        <article class="circuit-card" data-id="${escapeHtml(item.id)}">
          <div class="card-thumb" data-open="${escapeHtml(item.id)}">
            <img src="${escapeHtml(previewSrc)}" alt="${escapeHtml(item.title)}" loading="lazy" />
          </div>
          <div class="card-body">
            <div class="card-meta-row">
              <div class="card-pills">
                <span class="badge badge-cat">${escapeHtml(categoryName(item.category))}</span>
                <span class="badge ${item.hasFirmware ? "badge-fw" : "badge-hw"}">
                  ${item.hasFirmware ? "含汇编固件" : "纯硬件免代码"}
                </span>
                ${liveBadge}
              </div>
              <span class="diff-pill">${escapeHtml(item.difficulty)}</span>
            </div>
            <h3 class="card-title" data-open="${escapeHtml(item.id)}">${escapeHtml(item.title)}</h3>
            <p class="card-sub">${escapeHtml(item.subtitle)}</p>
            <div class="tag-row">
              ${(item.tags || [])
                .slice(0, 4)
                .map((tag) => `<span class="tag">${escapeHtml(tag)}</span>`)
                .join("")}
            </div>
            <div class="card-actions">
              <button class="btn" type="button" data-open="${escapeHtml(item.id)}">查看详情与演示</button>
              <a class="btn btn-dl" href="${escapeHtml(item.pdsprjUrl)}" download="${escapeHtml(item.pdsprjFile)}" title="直接下载 Proteus 9.1 .pdsprj 工程文件">
                .pdsprj
              </a>
              <a class="btn btn-dl" href="${escapeHtml(item.zipUrl)}" download="${escapeHtml(item.id)}.zip" title="下载完整压缩包（含 .pdsprj / 源码 / HEX / 网表 / 截图）">
                ZIP (${escapeHtml(item.zipSize)})
              </a>
            </div>
          </div>
        </article>`;
        }
      )
      .join("");

    els.circuitGrid.querySelectorAll("[data-open]").forEach((node) => {
      node.addEventListener("click", () => openDetail(node.dataset.open));
    });
  }

  function openDetail(id) {
    const item = state.catalog.circuits.find((c) => c.id === id);
    if (!item) return;

    const initialIdx = item.hasAnimation ? 0 : (item.images.length > 1 ? 1 : 0);
    const activeImg = item.images[initialIdx];

    const codeSection = item.sourceCode
      ? `
        <div class="code-panel">
          <div class="code-header">
            <span>固件源码：${escapeHtml(item.sourceFile)}</span>
            <button class="chip" id="copyCodeBtn" type="button">复制源码</button>
          </div>
          <pre><code>${escapeHtml(item.sourceCode)}</code></pre>
        </div>`
      : "";

    els.modalContent.innerHTML = `
      <div class="modal-header">
        <div class="card-meta-row" style="justify-content:flex-start; gap:10px;">
          <span class="badge badge-cat">${escapeHtml(categoryName(item.category))}</span>
          <span class="badge ${item.hasFirmware ? "badge-fw" : "badge-hw"}">
            ${item.hasFirmware ? "AT89C51 + 汇编固件" : "纯硬件免代码"}
          </span>
          <span class="diff-pill">${escapeHtml(item.difficulty)}</span>
          <span>${escapeHtml(item.proteusVersion)}</span>
        </div>
        <h2 id="modalTitle">${escapeHtml(item.title)}</h2>
        <p>${escapeHtml(item.subtitle)}</p>
      </div>

      <div class="gallery-stage" id="galleryStage">
        <img id="stageImg" src="${escapeHtml(activeImg.src)}" alt="${escapeHtml(activeImg.label)}" />
        <div class="gallery-caption">
          <span id="stageLabel">${escapeHtml(activeImg.label)}</span>
          <span>点击图片可全屏放大</span>
        </div>
      </div>

      <div class="gallery-thumbs" id="galleryThumbs">
        ${item.images
          .map(
            (img, idx) => `
            <button class="g-thumb ${idx === initialIdx ? "active" : ""}" data-idx="${idx}" type="button">
              ${escapeHtml(img.label)}
            </button>`
          )
          .join("")}
      </div>

      <div class="modal-dl-bar">
        <a class="primary-btn" href="${escapeHtml(item.zipUrl)}" download="${escapeHtml(item.id)}.zip">
          下载完整工程包 .zip（${escapeHtml(item.zipSize)}）
        </a>
        <a class="btn btn-dl" href="${escapeHtml(item.pdsprjUrl)}" download="${escapeHtml(item.pdsprjFile)}">
          直接下载 ${escapeHtml(item.pdsprjFile)}（${escapeHtml(item.pdsprjSize)}）
        </a>
      </div>

      <div class="usage-banner">
        <strong>快速上手：</strong>${escapeHtml(item.usageNote || "使用 Proteus 9.1 打开即可直接仿真。")}
      </div>

      <div class="detail-grid">
        <div class="detail-box">
          <h3>电路简介与仿真亮点</h3>
          <p style="margin:0 0 10px; font-size:0.89rem; color:var(--text);">${escapeHtml(item.summary)}</p>
          <ul>
            ${(item.highlights || []).map((h) => `<li>${escapeHtml(h)}</li>`).join("")}
          </ul>
        </div>
        <div class="detail-box">
          <h3>核心器件清单 (BOM)</h3>
          <div class="bom-list">
            ${(item.components || []).map((c) => `<span class="bom-chip">${escapeHtml(c)}</span>`).join("")}
          </div>
        </div>
      </div>

      ${codeSection}
    `;

    // Bind gallery switching
    const stageImg = document.getElementById("stageImg");
    const stageLabel = document.getElementById("stageLabel");
    document.querySelectorAll("#galleryThumbs .g-thumb").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.dataset.idx);
        const chosen = item.images[idx];
        stageImg.src = chosen.src;
        stageImg.alt = chosen.label;
        stageLabel.textContent = chosen.label;
        document.querySelectorAll("#galleryThumbs .g-thumb").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
      });
    });

    document.getElementById("galleryStage").addEventListener("click", () => {
      els.lightboxImg.src = stageImg.src;
      els.lightboxCaption.textContent = `${item.title} — ${stageLabel.textContent}`;
      els.lightbox.classList.remove("hidden");
    });

    const copyBtn = document.getElementById("copyCodeBtn");
    if (copyBtn && item.sourceCode) {
      copyBtn.addEventListener("click", async () => {
        try {
          await navigator.clipboard.writeText(item.sourceCode);
          copyBtn.textContent = "已复制 ✓";
          setTimeout(() => (copyBtn.textContent = "复制源码"), 1600);
        } catch {
          copyBtn.textContent = "复制失败";
        }
      });
    }

    els.detailModal.classList.remove("hidden");
    document.body.style.overflow = "hidden";
    history.replaceState(null, "", `#${encodeURIComponent(item.id)}`);
  }

  function closeModal() {
    els.detailModal.classList.add("hidden");
    document.body.style.overflow = "";
    if (location.hash) history.replaceState(null, "", location.pathname + location.search);
  }

  function closeLightbox() {
    els.lightbox.classList.add("hidden");
  }

  // Filter event bindings
  els.searchInput.addEventListener("input", () => {
    state.query = els.searchInput.value;
    els.clearSearch.classList.toggle("hidden", !state.query);
    renderGrid();
  });

  els.clearSearch.addEventListener("click", () => {
    state.query = "";
    els.searchInput.value = "";
    els.clearSearch.classList.add("hidden");
    renderGrid();
  });

  els.firmwareFilters.querySelectorAll(".chip").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.firmware = btn.dataset.fw;
      els.firmwareFilters.querySelectorAll(".chip").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      renderGrid();
    });
  });

  els.difficultyFilters.querySelectorAll(".chip").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.difficulty = btn.dataset.diff;
      els.difficultyFilters.querySelectorAll(".chip").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      renderGrid();
    });
  });

  if (els.animToggle) {
    els.animToggle.addEventListener("click", () => {
      state.animateCards = !state.animateCards;
      els.animToggle.classList.toggle("active", state.animateCards);
      els.animToggleLabel.textContent = state.animateCards ? "实操动画：开" : "实操动画：关";
      renderGrid();
    });
  }

  els.resetFilters.addEventListener("click", () => {
    state.category = "all";
    state.firmware = "all";
    state.difficulty = "all";
    state.query = "";
    els.searchInput.value = "";
    els.clearSearch.classList.add("hidden");
    els.firmwareFilters.querySelectorAll(".chip").forEach((b) => b.classList.toggle("active", b.dataset.fw === "all"));
    els.difficultyFilters.querySelectorAll(".chip").forEach((b) => b.classList.toggle("active", b.dataset.diff === "all"));
    renderCategories();
    renderGrid();
  });

  els.modalClose.addEventListener("click", closeModal);
  els.detailModal.addEventListener("click", (e) => {
    if (e.target === els.detailModal) closeModal();
  });
  els.lightboxClose.addEventListener("click", closeLightbox);
  els.lightbox.addEventListener("click", (e) => {
    if (e.target === els.lightbox) closeLightbox();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      if (!els.lightbox.classList.contains("hidden")) closeLightbox();
      else if (!els.detailModal.classList.contains("hidden")) closeModal();
    }
  });

  // Boot
  fetch("data/circuits.json?v=d56cd069")
    .then((res) => {
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return res.json();
    })
    .then((data) => {
      state.catalog = data;
      const pureHw = data.circuits.filter((c) => !c.hasFirmware).length;
      els.statTotal.textContent = String(data.totalCircuits);
      els.statCategories.textContent = String(data.categories.length - 1);
      els.statPureHw.textContent = String(pureHw);
      els.statUpdated.textContent = data.generatedAt;
      renderCategories();
      renderGrid();

      const hashId = decodeURIComponent(location.hash.replace(/^#/, ""));
      if (hashId && data.circuits.some((c) => c.id === hashId)) {
        openDetail(hashId);
      }
    })
    .catch((err) => {
      els.circuitGrid.innerHTML = `<div class="empty-state"><p>加载电路目录失败：${escapeHtml(err.message)}</p></div>`;
    });
})();
