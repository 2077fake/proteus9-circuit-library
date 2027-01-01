(() => {
  const state = {
    catalog: null,
    category: "all",
    firmware: "all",
    difficulty: "all",
    query: "",
    animateCards: !window.matchMedia("(max-width: 768px)").matches,
    pageSize: window.matchMedia("(max-width: 768px)").matches ? 12 : 60,
    shownCount: window.matchMedia("(max-width: 768px)").matches ? 12 : 60,
  };

  const loadMoreWrap = document.createElement("div");
  loadMoreWrap.className = "load-more-wrap hidden";
  loadMoreWrap.innerHTML = '<button id="loadMoreBtn" class="btn" type="button">加载更多</button>';
  document.getElementById("circuitGrid").insertAdjacentElement("afterend", loadMoreWrap);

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
    lightboxZoom: document.getElementById("lightboxZoom"),
    lightboxViewport: document.getElementById("lightboxViewport"),
    lightboxImg: document.getElementById("lightboxImg"),
    lightboxCaption: document.getElementById("lightboxCaption"),
  };

  const loadMoreBtn = loadMoreWrap.querySelector("#loadMoreBtn");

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

  function renderCategories(scrollActive = false) {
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
        renderCategories(true);
        renderGrid();
      });
    });
    if (scrollActive) {
      const activeBtn = els.categoryTabs.querySelector(".cat-tab.active");
      if (activeBtn && els.categoryTabs.scrollWidth > els.categoryTabs.clientWidth) {
        const targetLeft = activeBtn.offsetLeft - els.categoryTabs.clientWidth / 2 + activeBtn.clientWidth / 2;
        els.categoryTabs.scrollTo({ left: Math.max(0, targetLeft), behavior: "smooth" });
      }
    }
  }

  function cardHtml(item) {
    const previewSrc =
      state.animateCards && item.hasAnimation && item.animation
        ? item.animation
        : item.cover;
    const liveBadge = item.hasAnimation
      ? `<span class="badge badge-live"><span class="live-dot"></span>LIVE</span>`
      : "";
    return `
        <article class="circuit-card" data-id="${escapeHtml(item.id)}">
          <div class="card-thumb" data-open="${escapeHtml(item.id)}">
            <img src="${escapeHtml(previewSrc)}" alt="${escapeHtml(item.title)}" loading="lazy" decoding="async" />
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

  function bindGridClicks() {
    els.circuitGrid.querySelectorAll("[data-open]:not([data-bound])").forEach((node) => {
      node.dataset.bound = "1";
      node.addEventListener("click", () => openDetail(node.dataset.open));
    });
  }

  function updateLoadMore(totalFiltered) {
    const visible = Math.min(state.shownCount, totalFiltered);
    els.resultCount.textContent = `显示 ${visible} / ${totalFiltered} 个电路`;
    const remaining = totalFiltered - visible;
    if (remaining > 0 && totalFiltered > 0) {
      loadMoreWrap.classList.remove("hidden");
      loadMoreBtn.textContent = `加载更多（剩余 ${remaining} 个）`;
    } else {
      loadMoreWrap.classList.add("hidden");
    }
  }

  function renderGrid() {
    const items = filteredCircuits();
    state.shownCount = state.pageSize;

    if (items.length === 0) {
      els.circuitGrid.innerHTML = "";
      els.emptyState.classList.remove("hidden");
      updateLoadMore(0);
      return;
    }
    els.emptyState.classList.add("hidden");

    const slice = items.slice(0, state.shownCount);
    els.circuitGrid.innerHTML = slice.map(cardHtml).join("");
    bindGridClicks();
    updateLoadMore(items.length);
  }

  loadMoreBtn.addEventListener("click", () => {
    const items = filteredCircuits();
    const start = Math.min(state.shownCount, items.length);
    state.shownCount = Math.min(state.shownCount + state.pageSize, items.length);
    const html = items.slice(start, state.shownCount).map(cardHtml).join("");
    els.circuitGrid.insertAdjacentHTML("beforeend", html);
    bindGridClicks();
    updateLoadMore(items.length);
  });

  function hideModalDom() {
    els.detailModal.classList.add("hidden");
    if (els.lightbox.classList.contains("hidden")) {
      document.body.style.overflow = "";
    }
    if (location.hash && !history.state?.p9modal) {
      history.replaceState(null, "", location.pathname + location.search);
    }
  }

  function openDetail(id, pushHistory = true) {
    const item = state.catalog.circuits.find((c) => c.id === id);
    if (!item) return;

    const initialIdx = item.hasAnimation ? 0 : (item.images.length > 1 ? 1 : 0);
    let activeIdx = initialIdx;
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
        <div class="card-meta-row" style="justify-content:flex-start; gap:8px;">
          <span class="badge badge-cat">${escapeHtml(categoryName(item.category))}</span>
          <span class="badge ${item.hasFirmware ? "badge-fw" : "badge-hw"}">
            ${item.hasFirmware ? "AT89C51 + 固件" : "纯硬件免代码"}
          </span>
          <span class="diff-pill">${escapeHtml(item.difficulty)}</span>
        </div>
        <h2 id="modalTitle">${escapeHtml(item.title)}</h2>
        <p>${escapeHtml(item.subtitle)}</p>
      </div>

      <div class="gallery-stage" id="galleryStage">
        <img id="stageImg" src="${escapeHtml(activeImg.src)}" alt="${escapeHtml(activeImg.label)}" />
        <div class="gallery-caption">
          <span id="stageLabel">${escapeHtml(activeImg.label)}</span>
          <span>左右滑动切图 · 点图放大</span>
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

    const stageImg = document.getElementById("stageImg");
    const stageLabel = document.getElementById("stageLabel");
    const thumbsEl = document.getElementById("galleryThumbs");

    function showGalleryImage(idx) {
      activeIdx = (idx + item.images.length) % item.images.length;
      const chosen = item.images[activeIdx];
      stageImg.src = chosen.src;
      stageImg.alt = chosen.label;
      stageLabel.textContent = chosen.label;
      thumbsEl.querySelectorAll(".g-thumb").forEach((b, bi) => {
        b.classList.toggle("active", bi === activeIdx);
      });
      const activeThumb = thumbsEl.querySelectorAll(".g-thumb")[activeIdx];
      if (activeThumb && thumbsEl.scrollWidth > thumbsEl.clientWidth) {
        const left = activeThumb.offsetLeft - thumbsEl.clientWidth / 2 + activeThumb.clientWidth / 2;
        thumbsEl.scrollTo({ left: Math.max(0, left), behavior: "smooth" });
      }
    }

    thumbsEl.querySelectorAll(".g-thumb").forEach((btn) => {
      btn.addEventListener("click", () => showGalleryImage(Number(btn.dataset.idx)));
    });

    let touchStartX = 0;
    let touchStartY = 0;
    let swipedAt = 0;
    const stage = document.getElementById("galleryStage");
    stage.addEventListener("touchstart", (e) => {
      if (e.touches.length === 1) {
        touchStartX = e.touches[0].clientX;
        touchStartY = e.touches[0].clientY;
      }
    }, { passive: true });
    stage.addEventListener("touchend", (e) => {
      if (!e.changedTouches.length) return;
      const dx = e.changedTouches[0].clientX - touchStartX;
      const dy = e.changedTouches[0].clientY - touchStartY;
      if (Math.abs(dx) > 45 && Math.abs(dx) > Math.abs(dy) * 1.3) {
        swipedAt = Date.now();
        showGalleryImage(activeIdx + (dx < 0 ? 1 : -1));
      }
    }, { passive: true });

    stage.addEventListener("click", () => {
      if (Date.now() - swipedAt < 350) return;
      openLightbox(stageImg.src, `${item.title} — ${stageLabel.textContent}`);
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

    els.detailModal.querySelector(".modal-panel").scrollTop = 0;
    els.detailModal.classList.remove("hidden");
    document.body.style.overflow = "hidden";
    if (pushHistory) {
      history.pushState({ p9modal: true, id: item.id }, "", `#${encodeURIComponent(item.id)}`);
    } else {
      history.replaceState(null, "", `#${encodeURIComponent(item.id)}`);
    }
  }

  function closeModal() {
    hideModalDom();
    if (history.state && history.state.p9modal) {
      history.back();
    }
  }

  function setLightboxZoom(zoomed) {
    els.lightbox.classList.toggle("zoomed", zoomed);
    if (els.lightboxZoom) {
      els.lightboxZoom.textContent = zoomed ? "适应屏幕" : "放大看细节";
    }
    if (els.lightboxViewport) {
      els.lightboxViewport.scrollTop = 0;
      if (zoomed) {
        requestAnimationFrame(() => {
          const overflowX = els.lightboxImg.clientWidth - els.lightboxViewport.clientWidth;
          els.lightboxViewport.scrollLeft = Math.max(0, Math.round(overflowX / 2));
        });
      } else {
        els.lightboxViewport.scrollLeft = 0;
      }
    }
  }

  function openLightbox(src, caption) {
    els.lightboxImg.src = src;
    els.lightboxCaption.textContent = `${caption}（点图或上方按钮切换放大拖动）`;
    setLightboxZoom(false);
    els.lightbox.classList.remove("hidden");
    document.body.style.overflow = "hidden";
  }

  function closeLightbox() {
    els.lightbox.classList.add("hidden");
    els.lightboxImg.src = "";
    if (els.detailModal.classList.contains("hidden")) {
      document.body.style.overflow = "";
    }
  }

  // Filter event bindings (debounced search keeps low-end phones responsive)
  let searchTimer = null;
  els.searchInput.addEventListener("input", () => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => {
      state.query = els.searchInput.value;
      els.clearSearch.classList.toggle("hidden", !state.query);
      renderGrid();
    }, 160);
  });

  els.clearSearch.addEventListener("click", () => {
    clearTimeout(searchTimer);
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
    const syncAnimLabel = () => {
      els.animToggle.classList.toggle("active", state.animateCards);
      els.animToggleLabel.textContent = state.animateCards ? "实操动画：开" : "实操动画：关";
    };
    syncAnimLabel();
    els.animToggle.addEventListener("click", () => {
      state.animateCards = !state.animateCards;
      syncAnimLabel();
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
    renderCategories(false);
    renderGrid();
  });

  els.modalClose.addEventListener("click", closeModal);
  els.detailModal.addEventListener("click", (e) => {
    if (e.target === els.detailModal) closeModal();
  });
  els.lightboxClose.addEventListener("click", closeLightbox);
  if (els.lightboxZoom) {
    els.lightboxZoom.addEventListener("click", () => setLightboxZoom(!els.lightbox.classList.contains("zoomed")));
  }
  if (els.lightboxImg) {
    els.lightboxImg.addEventListener("click", () => setLightboxZoom(!els.lightbox.classList.contains("zoomed")));
  }
  els.lightbox.addEventListener("click", (e) => {
    if (e.target === els.lightbox || e.target === els.lightboxViewport) closeLightbox();
  });
  window.addEventListener("popstate", () => {
    if (!els.lightbox.classList.contains("hidden")) closeLightbox();
    if (!els.detailModal.classList.contains("hidden")) hideModalDom();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      if (!els.lightbox.classList.contains("hidden")) closeLightbox();
      else if (!els.detailModal.classList.contains("hidden")) closeModal();
    }
  });

  // Boot
  fetch("data/circuits.json?v=8ab8c988")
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
      renderCategories(false);
      renderGrid();

      const hashId = decodeURIComponent(location.hash.replace(/^#/, ""));
      if (hashId && data.circuits.some((c) => c.id === hashId)) {
        openDetail(hashId, false);
      }
    })
    .catch((err) => {
      els.circuitGrid.innerHTML = `<div class="empty-state"><p>加载电路目录失败：${escapeHtml(err.message)}</p></div>`;
    });
})();
