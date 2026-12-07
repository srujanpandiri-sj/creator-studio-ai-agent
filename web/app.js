/* Creator Studio Frontend — Apple.com-inspired SPA + Scroll Choreography */

const TOKEN_KEY = "creator_session_token";
const PAGE_KEY = "creator_active_page";

const state = {
  user: null,
  page: "overview",
  studioOutput: "",
  studioDraftId: null,
  chatHistory: [],
  libFilter: "All",
  aiProvider: "auto",
  aiModel: "",
  providerStatus: null,
};

const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => Array.from(document.querySelectorAll(sel));

function showToast(msg) {
  const el = $("#toast");
  el.textContent = msg;
  el.classList.remove("hidden");
  clearTimeout(showToast._t);
  showToast._t = setTimeout(() => el.classList.add("hidden"), 2800);
}

async function api(path, options = {}) {
  const token = localStorage.getItem(TOKEN_KEY) || "";
  const authHeader = token ? { Authorization: `Bearer ${token}` } : {};
  const res = await fetch(path, {
    credentials: "include",
    headers: { "Content-Type": "application/json", ...authHeader, ...(options.headers || {}) },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    if (res.status === 401 && path !== "/api/auth/login") {
      localStorage.removeItem(TOKEN_KEY);
    }
    throw new Error(data.detail || `Request failed (${res.status})`);
  }
  return data;
}

function escapeHtml(str) {
  return String(str || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

/* --- 60fps Aurora Canvas --- */
function startAurora(canvasId) {
  const canvas = document.getElementById(canvasId);
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  let w = 0;
  let h = 0;
  let t = 0;

  function resize() {
    const parent = canvas.parentElement;
    if (!parent) return;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    w = canvas.width = parent.clientWidth * dpr;
    h = canvas.height = parent.clientHeight * dpr;
  }
  window.addEventListener("resize", resize);
  resize();

  function frame() {
    if (w > 0 && h > 0) {
      t += 0.013;
      ctx.clearRect(0, 0, w, h);
      for (let b = 0; b < 3; b++) {
        ctx.beginPath();
        const baseY = h * (0.52 + b * 0.11);
        for (let x = 0; x <= w; x += 26) {
          const y = baseY + Math.sin(x * 0.0026 + t + b * 1.3) * (h * 0.1) + Math.cos(x * 0.0014 - t * 0.6) * (h * 0.05);
          if (x === 0) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        }
        ctx.lineTo(w, h);
        ctx.lineTo(0, h);
        ctx.closePath();
        const grad = ctx.createLinearGradient(0, 0, w, h);
        grad.addColorStop(0, b === 0 ? "rgba(0, 113, 227, 0.22)" : "rgba(41, 151, 255, 0.12)");
        grad.addColorStop(1, "rgba(94, 92, 230, 0.04)");
        ctx.fillStyle = grad;
        ctx.fill();
      }
    }
    requestAnimationFrame(frame);
  }
  frame();
}

/* --- Apple Scroll Choreography & 3D Hero Parallax --- */
function initScrollChoreography() {
  const heroStage = $("#heroStage");
  const hardwareWrap = $("#heroHardwareWrap");
  const nav = $("#appleNav");
  const heroBand = $("#heroSection");

  if (heroStage && hardwareWrap) {
    heroStage.addEventListener("mousemove", (e) => {
      const r = heroStage.getBoundingClientRect();
      const nx = (e.clientX - r.left) / r.width - 0.5;
      const ny = (e.clientY - r.top) / r.height - 0.5;
      hardwareWrap.style.transform = `rotateY(${nx * 12}deg) rotateX(${-ny * 9}deg) translateY(${Math.min(window.scrollY * 0.06, 28)}px)`;
    });
    heroStage.addEventListener("mouseleave", () => {
      hardwareWrap.style.transform = `translateY(${Math.min(window.scrollY * 0.06, 28)}px)`;
    });
  }

  window.addEventListener("scroll", () => {
    const y = window.scrollY;
    if (!state.user && heroBand) {
      const heroBottom = heroBand.offsetTop + heroBand.offsetHeight - 60;
      nav.classList.toggle("over-dark", y < heroBottom);
      if (hardwareWrap) {
        const scale = Math.min(1 + y * 0.00025, 1.07);
        hardwareWrap.style.transform = `translateY(${Math.min(y * 0.08, 36)}px) scale(${scale})`;
      }
    } else {
      nav.classList.remove("over-dark");
    }
  }, { passive: true });

  // Reveal elements on scroll
  const revealObs = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) entry.target.classList.add("revealed");
    });
  }, { threshold: 0.14 });
  $$("[data-reveal]").forEach((el) => revealObs.observe(el));

  // Sticky chapter step switching
  const steps = $$(".story-step");
  const panels = $$(".showcase-panel");
  const stepObs = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        const idx = entry.target.dataset.step;
        steps.forEach((s) => s.classList.toggle("active", s.dataset.step === idx));
        panels.forEach((p) => p.classList.toggle("active", p.dataset.panel === idx));
      }
    });
  }, { rootMargin: "-35% 0px -45% 0px", threshold: 0.1 });
  steps.forEach((s) => stepObs.observe(s));
}

/* --- Auth Modal --- */
function openAuthModal(tab = "login") {
  $("#authModal").classList.remove("hidden");
  switchAuthTab(tab);
}

function closeAuthModal() {
  $("#authModal").classList.add("hidden");
  $("#loginError").classList.add("hidden");
  $("#signupError").classList.add("hidden");
}

function switchAuthTab(tab) {
  const isLogin = tab === "login";
  $("#tabLoginBtn").classList.toggle("active", isLogin);
  $("#tabSignupBtn").classList.toggle("active", !isLogin);
  $("#loginForm").classList.toggle("hidden", !isLogin);
  $("#signupForm").classList.toggle("hidden", isLogin);
  $("#authModalTitle").textContent = isLogin ? "Sign in to Creator Studio" : "Create your Creator ID";
}

/* --- Mode Switching (Landing vs Workspace) --- */
function applyAuthState(user, providerStatus = null) {
  state.user = user;
  if (providerStatus) state.providerStatus = providerStatus;
  const loggedIn = Boolean(user);

  $("#landingView").classList.toggle("hidden", loggedIn);
  $("#workspaceView").classList.toggle("hidden", !loggedIn);
  $("#navLinksLanding").classList.toggle("hidden", loggedIn);
  $("#navLinksWorkspace").classList.toggle("hidden", !loggedIn);
  $("#navActionsLoggedOut").classList.toggle("hidden", loggedIn);
  $("#navActionsLoggedIn").classList.toggle("hidden", !loggedIn);

  if (loggedIn) {
    $("#appleNav").classList.remove("over-dark");
    $("#navUsernamePill").textContent = `@${user.username}`;
    closeAuthModal();
    const savedPage = localStorage.getItem(PAGE_KEY) || "overview";
    const validPages = new Set(["overview", "studio", "chat", "library", "calendar", "performance", "profile"]);
    navigateWorkspace(validPages.has(savedPage) ? savedPage : "overview");
  } else {
    $("#appleNav").classList.add("over-dark");
  }
  renderMobileDrawer();
}

function renderMobileDrawer() {
  const drawer = $("#mobileDrawer");
  if (!state.user) {
    drawer.innerHTML = `
      <a href="#heroSection" onclick="$('#mobileDrawer').classList.add('hidden')">Overview</a>
      <a href="#storySection" onclick="$('#mobileDrawer').classList.add('hidden')">Intelligence</a>
      <a href="#bentoSection" onclick="$('#mobileDrawer').classList.add('hidden')">Ecosystem</a>
      <button type="button" onclick="$('#mobileDrawer').classList.add('hidden'); openAuthModal('login')">Sign in</button>
      <button type="button" onclick="$('#mobileDrawer').classList.add('hidden'); openAuthModal('signup')">Create Creator ID</button>
    `;
  } else {
    const pages = ["overview", "studio", "chat", "library", "calendar", "performance", "profile"];
    drawer.innerHTML = pages
      .map((p) => `<button type="button" onclick="navigateWorkspace('${p}'); $('#mobileDrawer').classList.add('hidden')">${p[0].toUpperCase() + p.slice(1)}</button>`)
      .join("") + `<button type="button" onclick="$('#mobileDrawer').classList.add('hidden'); handleLogout()">Sign out</button>`;
  }
}

async function handleLogout() {
  $("#mobileDrawer").classList.add("hidden");
  await api("/api/auth/logout", { method: "POST" }).catch(() => {});
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(PAGE_KEY);
  state.chatHistory = [];
  state.studioOutput = "";
  state.studioDraftId = null;
  $("#studioResultWrap").classList.add("hidden");
  applyAuthState(null);
  showToast("Signed out.");
}

/* --- Workspace Navigation & Loaders --- */
function navigateWorkspace(page) {
  state.page = page;
  localStorage.setItem(PAGE_KEY, page);
  $$(".ws-page").forEach((el) => el.classList.toggle("active", el.id === `page-${page}`));
  $$(".ws-nav-btn").forEach((btn) => btn.classList.toggle("active", btn.dataset.page === page));
  window.scrollTo({ top: 0, behavior: "smooth" });

  if (page === "overview") loadOverview();
  if (page === "studio") loadLatestStudioDraft();
  if (page === "library") loadLibrary();
  if (page === "calendar") loadCalendar();
  if (page === "performance") loadPerformance();
  if (page === "profile") loadProfile();
  if (page === "chat") loadChatHistory();
}

function renderAgentTrace(containerEl, trace, review = null) {
  if (!containerEl) return;
  if (!trace || !trace.length) {
    containerEl.innerHTML = "";
    containerEl.classList.add("hidden");
    return;
  }
  const scoreBadge = review
    ? `<span class="badge">Score ${review.quality_score}/100 · ${escapeHtml(review.decision)}</span>`
    : "";
  containerEl.innerHTML = `
    <div class="agent-trace-head">
      <h4>4-Agent Pipeline Trace (Classifier → Retriever → Strategist → Reviewer)</h4>
      ${scoreBadge}
    </div>
    <div class="agent-trace-grid">
      ${trace
        .map((step) => `
          <div class="agent-trace-step">
            <div class="trace-head">
              <span>${escapeHtml(step.agent)}</span>
              <span class="badge">${step.duration_ms} ms</span>
            </div>
            <div class="trace-io">
              <div><strong>Input:</strong> ${escapeHtml(JSON.stringify(step.input))}</div>
              <div><strong>Process:</strong> ${escapeHtml(step.processing)}</div>
              <div><strong>Output:</strong> ${escapeHtml(JSON.stringify(step.output))}</div>
            </div>
          </div>`)
        .join("")}
    </div>`;
  containerEl.classList.remove("hidden");
}

function showStudioDraft(draft, trace = null, review = null) {
  if (!draft) return;
  state.studioDraftId = draft.id;
  state.studioOutput = draft.body || "";
  $("#stOutputBody").textContent = state.studioOutput;
  $("#stSaveTitle").value = draft.title || "Untitled draft";
  $("#stPlatform").value = draft.platform || "Instagram";
  $("#stType").value = draft.content_type || "Reel";
  const words = state.studioOutput.split(/\s+/).filter(Boolean).length;
  $("#stWordMeta").textContent = `${words} words · ~${Math.max(10, Math.round(words / 2.3))}s spoken · Saved in Library (#${draft.id})`;
  renderAgentTrace($("#stAgentTraceWrap"), trace, review);
  $("#studioResultWrap").classList.remove("hidden");
}

async function loadLatestStudioDraft() {
  if (state.studioOutput) return;
  try {
    const data = await api("/api/drafts");
    if (data.drafts && data.drafts.length) {
      showStudioDraft(data.drafts[0]);
    }
  } catch {
    // Ignore silently
  }
}

async function loadOverview() {
  try {
    const data = await api("/api/overview");
    state.providerStatus = data.provider;
    const display = data.profile.creator_name || `@${state.user.username}`;
    $("#ovUserBadge").textContent = `@${state.user.username}`;
    $("#ovBrandHeading").textContent = `${display}.`;
    $("#kpiDrafts").textContent = data.drafts_count;
    $("#kpiScheduled").textContent = data.scheduled_count;
    $("#kpiViews").textContent = Number(data.performance.views || 0).toLocaleString();
    $("#kpiFollowers").textContent = Number(data.performance.followers_gained || 0).toLocaleString();

    const activeProv = state.aiProvider === "auto" ? data.provider.active_provider : state.aiProvider;
    const defaultModel = activeProv === "openai" ? data.provider.default_openai_model : data.provider.default_gemini_model;
    if (!state.aiModel) state.aiModel = defaultModel;
    $("#ovModelPill").textContent = state.aiModel;
    $("#ovKeyPill").textContent = activeProv === "none" ? "API Key Missing" : `${activeProv.toUpperCase()} Ready`;

    const listEl = $("#ovUpcomingList");
    if (!data.upcoming.length) {
      listEl.innerHTML = `<div class="mini-card"><strong>Calendar clear</strong><p>Click Schedule Post above to plan your next upload.</p></div>`;
    } else {
      listEl.innerHTML = data.upcoming
        .map((i) => `<div class="mini-card"><strong>${escapeHtml(i.title)} <span class="badge">${escapeHtml(i.status)}</span></strong><p>${escapeHtml(i.scheduled_date)} · ${escapeHtml(i.platform)} · ${escapeHtml(i.content_type)}</p></div>`)
        .join("");
    }
  } catch (err) {
    showToast(err.message);
  }
}

async function loadLibrary() {
  const query = encodeURIComponent($("#libSearch").value || "");
  const plat = encodeURIComponent(state.libFilter);
  const data = await api(`/api/drafts?query=${query}&platform=${plat}`);
  const el = $("#libraryList");
  if (!data.drafts.length) {
    el.innerHTML = `<div class="apple-panel"><p class="muted">No matching drafts yet. Generate content in Studio and it auto-saves here.</p></div>`;
    return;
  }
  el.innerHTML = data.drafts
    .map((d) => `
      <div class="item-card" style="flex-direction:column;align-items:stretch;">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;">
          <div style="flex:1;min-width:220px;">
            <h4>${escapeHtml(d.title)} <span class="badge">${escapeHtml(d.platform)} · ${escapeHtml(d.content_type)}</span></h4>
            <div class="item-meta">Saved ${escapeHtml(d.created_at)} · ${escapeHtml(d.body.slice(0, 110))}…</div>
          </div>
          <div class="result-actions">
            <button type="button" class="pill-btn secondary sm" onclick="toggleDraftBody(${d.id})">View</button>
            <button type="button" class="pill-btn secondary sm" onclick="copyDraftBody(${d.id})">Copy</button>
            <button type="button" class="pill-btn secondary sm" onclick="exportDraftBody(${d.id})">Export .md</button>
            <button type="button" class="pill-btn secondary sm" onclick="removeDraft(${d.id})">Delete</button>
          </div>
        </div>
        <div id="draftBody-${d.id}" class="markdown-body hidden" style="margin-top:8px;">${escapeHtml(d.body)}</div>
      </div>`)
    .join("");
}

window.toggleDraftBody = (id) => {
  const box = document.getElementById(`draftBody-${id}`);
  if (box) box.classList.toggle("hidden");
};

window.copyDraftBody = (id) => {
  const box = document.getElementById(`draftBody-${id}`);
  if (!box) return;
  navigator.clipboard.writeText(box.textContent || "");
  showToast("Copied to clipboard");
};

window.exportDraftBody = (id) => {
  const box = document.getElementById(`draftBody-${id}`);
  if (!box) return;
  exportText(box.textContent || "", `draft_${id}.md`);
};

window.removeDraft = async (id) => {
  await api(`/api/drafts/${id}`, { method: "DELETE" });
  showToast("Draft deleted.");
  loadLibrary();
};

window.exportText = (content, filename) => {
  const blob = new Blob([content], { type: "text/markdown" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = filename;
  a.click();
  URL.revokeObjectURL(a.href);
};

async function loadCalendar() {
  const data = await api("/api/calendar");
  const items = data.items || [];
  $("#calCountPlanned").textContent = items.filter((i) => i.status === "Planned").length;
  $("#calCountProgress").textContent = items.filter((i) => i.status === "In progress").length;
  $("#calCountReady").textContent = items.filter((i) => i.status === "Ready").length;
  $("#calCountPublished").textContent = items.filter((i) => i.status === "Published").length;

  const el = $("#calendarList");
  if (!items.length) {
    el.innerHTML = `<div class="apple-panel"><p class="muted">Nothing scheduled yet.</p></div>`;
    return;
  }
  const statuses = ["Planned", "In progress", "Ready", "Published", "Skipped"];
  el.innerHTML = items
    .map((i) => `
      <div class="item-card">
        <div>
          <h4>${escapeHtml(i.scheduled_date)} · ${escapeHtml(i.title)} <span class="badge">${escapeHtml(i.status)}</span></h4>
          <div class="item-meta">${escapeHtml(i.platform)} · ${escapeHtml(i.content_type)} ${i.notes ? "· " + escapeHtml(i.notes) : ""}</div>
        </div>
        <div class="result-actions">
          <select style="width:auto;" onchange="updateCalStatus(${i.id}, this.value)">
            ${statuses.map((s) => `<option ${s === i.status ? "selected" : ""}>${s}</option>`).join("")}
          </select>
        </div>
      </div>`)
    .join("");
}

window.updateCalStatus = async (id, status) => {
  await api(`/api/calendar/${id}`, { method: "PATCH", body: JSON.stringify({ status }) });
  showToast("Status updated.");
  loadCalendar();
};

async function loadPerformance() {
  const data = await api("/api/performance");
  const s = data.summary;
  $("#perfPosts").textContent = s.posts;
  $("#perfViews").textContent = Number(s.views || 0).toLocaleString();
  $("#perfEng").textContent = `${s.engagement_rate_by_views}%`;
  $("#perfFollowers").textContent = Number(s.followers_gained || 0).toLocaleString();

  const rows = data.rows || [];
  const byPlat = {};
  rows.forEach((r) => { byPlat[r.platform] = (byPlat[r.platform] || 0) + Number(r.views || 0); });
  const maxViews = Math.max(1, ...Object.values(byPlat));
  const barsEl = $("#perfBars");
  if (!Object.keys(byPlat).length) {
    barsEl.innerHTML = `<p class="muted">Log your first post below to see views by platform.</p>`;
  } else {
    barsEl.innerHTML = Object.entries(byPlat)
      .map(([p, v]) => `<div class="m-bar"><label>${escapeHtml(p)}</label><div class="track"><div class="fill" style="width:${Math.round((v / maxViews) * 100)}%"></div></div><span>${v.toLocaleString()}</span></div>`)
      .join("");
  }

  const tw = $("#perfTableWrap");
  if (!rows.length) {
    tw.innerHTML = `<p class="muted">No performance entries yet.</p>`;
  } else {
    tw.innerHTML = `<h3>Recent posts</h3><table class="data-table"><thead><tr><th>Date</th><th>Title</th><th>Platform</th><th>Views</th><th>Likes</th><th>Saves</th><th>Followers +</th></tr></thead><tbody>${rows
      .map((r) => `<tr><td>${escapeHtml(r.published_date)}</td><td>${escapeHtml(r.title)}</td><td>${escapeHtml(r.platform)}</td><td>${r.views}</td><td>${r.likes}</td><td>${r.saves}</td><td>${r.followers_gained}</td></tr>`)
      .join("")}</tbody></table>`;
  }

  try {
    const ml = await api("/api/ml/metrics");
    const cv = ml.classification_metrics.validation;
    const ct = ml.classification_metrics.test;
    const rv = ml.regression_metrics.validation;
    const rt = ml.regression_metrics.test;
    $("#mlMetricsWrap").innerHTML = `
      <div class="result-head">
        <div>
          <h3>NLP Preprocessing &amp; ML Model Evaluation (${escapeHtml(ml.dataset.split_ratio)})</h3>
          <span class="muted">${ml.dataset.total_samples} samples (${ml.dataset.split_counts.train} train / ${ml.dataset.split_counts.validation} val / ${ml.dataset.split_counts.test} test) · ${escapeHtml(ml.preprocessing.vectorization)}</span>
        </div>
      </div>
      <table class="data-table">
        <thead><tr><th>Model Task</th><th>Split</th><th>Accuracy / MAE</th><th>Precision / RMSE</th><th>Recall / R²</th><th>F1</th><th>ROC-AUC</th></tr></thead>
        <tbody>
          <tr><td>Intent Classification (LogisticRegression)</td><td>Validation (20%)</td><td>${(cv.accuracy * 100).toFixed(1)}%</td><td>${(cv.precision_macro * 100).toFixed(1)}%</td><td>${(cv.recall_macro * 100).toFixed(1)}%</td><td>${(cv.f1_macro * 100).toFixed(1)}%</td><td>${cv.roc_auc_ovr_macro.toFixed(4)}</td></tr>
          <tr><td>Intent Classification (LogisticRegression)</td><td>Test (10%)</td><td>${(ct.accuracy * 100).toFixed(1)}%</td><td>${(ct.precision_macro * 100).toFixed(1)}%</td><td>${(ct.recall_macro * 100).toFixed(1)}%</td><td>${(ct.f1_macro * 100).toFixed(1)}%</td><td>${ct.roc_auc_ovr_macro.toFixed(4)}</td></tr>
          <tr><td>Engagement Regression (Ridge)</td><td>Validation (20%)</td><td>MAE ${rv.mae}</td><td>RMSE ${rv.rmse}</td><td>R² ${rv.r2}</td><td>—</td><td>—</td></tr>
          <tr><td>Engagement Regression (Ridge)</td><td>Test (10%)</td><td>MAE ${rt.mae}</td><td>RMSE ${rt.rmse}</td><td>R² ${rt.r2}</td><td>—</td><td>—</td></tr>
        </tbody>
      </table>`;
  } catch {
    $("#mlMetricsWrap").innerHTML = `<p class="muted">ML evaluation metrics unavailable.</p>`;
  }
}

async function loadProfile() {
  const [profData, memData] = await Promise.all([api("/api/profile"), api("/api/memories")]);
  const p = profData.profile;
  state.providerStatus = profData.provider;
  $("#prName").value = p.creator_name || "";
  $("#prAudience").value = p.audience || "";
  $("#prLanguage").value = p.primary_language || "";
  $("#prGoal").value = p.posting_goal || "";
  $("#prPlatforms").value = (p.platforms || []).join(", ");
  $("#prPillars").value = (p.content_pillars || []).join("\n");
  $("#prVoice").value = p.voice || "";
  $("#prProblem").value = p.audience_problem || "";
  $("#prAvoid").value = p.avoid || "";
  $("#prNotes").value = p.brand_notes || "";

  $("#secEmail").value = state.user.email || "";
  $("#secPhone").value = state.user.phone || "";

  const st = profData.provider;
  $("#aiProviderSelect").value = state.aiProvider;
  $("#aiModelInput").value = state.aiModel || (st.active_provider === "openai" ? st.default_openai_model : st.default_gemini_model);
  $("#aiStatusText").textContent = `Gemini key: ${st.gemini_configured ? "Configured" : "Not set"} · OpenAI key: ${st.openai_configured ? "Configured" : "Not set"}`;

  renderMemories(memData.memories || []);
}

function renderMemories(memories) {
  const el = $("#memoryList");
  if (!memories.length) {
    el.innerHTML = `<div class="apple-panel"><p class="muted">No saved memories yet.</p></div>`;
    return;
  }
  el.innerHTML = memories
    .map((m) => `
      <div class="item-card">
        <div><strong>${escapeHtml(m.category)}</strong> · ${escapeHtml(m.note)}<div class="item-meta">${escapeHtml(m.created_at)}</div></div>
        <button type="button" class="pill-btn secondary sm" onclick="deleteMemory(${m.id})">Remove</button>
      </div>`)
    .join("");
}

window.deleteMemory = async (id) => {
  await api(`/api/memories/${id}`, { method: "DELETE" });
  loadProfile();
};

/* --- Chat --- */
async function loadChatHistory() {
  try {
    const res = await api("/api/chat");
    state.chatHistory = (res.messages || []).map((m) => ({ role: m.role, content: m.content }));
  } catch {
    // Keep existing state on transient error
  }
  renderChatMessages();
}

function renderChatMessages() {
  const box = $("#chatMessages");
  $("#chatStarters").classList.toggle("hidden", state.chatHistory.length > 0);
  box.innerHTML = state.chatHistory
    .map((m) => `<div class="chat-msg ${m.role}">${escapeHtml(m.content)}</div>`)
    .join("");
  box.scrollTop = box.scrollHeight;
}

async function sendChat(prompt) {
  if (!prompt.trim()) return;
  const previous = [...state.chatHistory];
  state.chatHistory.push({ role: "user", content: prompt });
  renderChatMessages();

  const box = $("#chatMessages");
  const thinking = document.createElement("div");
  thinking.className = "chat-msg assistant";
  thinking.textContent = "Thinking…";
  box.appendChild(thinking);
  box.scrollTop = box.scrollHeight;

  try {
    const res = await api("/api/chat", {
      method: "POST",
      body: JSON.stringify({
        prompt,
        history: previous,
        use_web: $("#chatWeb").checked,
        provider: state.aiProvider,
        model: state.aiModel || null,
      }),
    });
    if (res.messages && res.messages.length) {
      state.chatHistory = res.messages.map((m) => ({ role: m.role, content: m.content }));
    } else {
      state.chatHistory.push({ role: "assistant", content: res.reply });
    }
    if (res.agent_trace && res.agent_trace.length) {
      renderAgentTrace($("#chatAgentTrace"), res.agent_trace, res.review);
      $("#chatAgentTraceWrap").classList.remove("hidden");
    }
  } catch (err) {
    state.chatHistory.push({ role: "assistant", content: `Error: ${err.message}` });
  }
  renderChatMessages();
}

/* --- Event Bindings --- */
function bindEvents() {
  $("#openSigninBtn").onclick = () => openAuthModal("login");
  $("#heroSigninBtn").onclick = () => openAuthModal("login");
  $("#closingSigninBtn").onclick = () => openAuthModal("login");
  $("#openSignupBtn").onclick = () => openAuthModal("signup");
  $("#heroGetStartedBtn").onclick = () => openAuthModal("signup");
  $("#bentoStartBtn").onclick = () => openAuthModal("signup");
  $("#closingSignupBtn").onclick = () => openAuthModal("signup");
  $("#closeAuthModal").onclick = closeAuthModal;
  $("#tabLoginBtn").onclick = () => switchAuthTab("login");
  $("#tabSignupBtn").onclick = () => switchAuthTab("signup");
  $("#signOutBtn").onclick = handleLogout;

  $("#mobileMenuBtn").onclick = () => $("#mobileDrawer").classList.toggle("hidden");
  $("#mobileWsMenuBtn").onclick = () => $("#mobileDrawer").classList.toggle("hidden");
  window.addEventListener("resize", () => {
    if (window.innerWidth > 820) $("#mobileDrawer").classList.add("hidden");
  });
  $("#navBrandBtn").onclick = () => (state.user ? navigateWorkspace("overview") : window.scrollTo({ top: 0, behavior: "smooth" }));

  $$(".ws-nav-btn").forEach((b) => (b.onclick = () => navigateWorkspace(b.dataset.page)));
  $$("[data-goto]").forEach((b) => (b.onclick = () => navigateWorkspace(b.dataset.goto)));

  $("#loginForm").onsubmit = async (e) => {
    e.preventDefault();
    const errEl = $("#loginError");
    errEl.classList.add("hidden");
    try {
      const res = await api("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({
          identifier: $("#loginIdentifier").value,
          password: $("#loginPassword").value,
        }),
      });
      if (res.token) localStorage.setItem(TOKEN_KEY, res.token);
      applyAuthState(res.user);
      showToast(`Welcome back, @${res.user.username}`);
    } catch (err) {
      errEl.textContent = err.message;
      errEl.classList.remove("hidden");
    }
  };

  $("#signupForm").onsubmit = async (e) => {
    e.preventDefault();
    const errEl = $("#signupError");
    errEl.classList.add("hidden");
    const pw = $("#regPassword").value;
    if (pw !== $("#regConfirm").value) {
      errEl.textContent = "Passwords do not match.";
      errEl.classList.remove("hidden");
      return;
    }
    try {
      const res = await api("/api/auth/register", {
        method: "POST",
        body: JSON.stringify({
          full_name: $("#regName").value,
          username: $("#regUsername").value,
          email: $("#regEmail").value,
          phone: $("#regPhone").value,
          password: pw,
        }),
      });
      if (res.token) localStorage.setItem(TOKEN_KEY, res.token);
      applyAuthState(res.user);
      showToast(`Creator ID created: @${res.user.username}`);
    } catch (err) {
      errEl.textContent = err.message;
      errEl.classList.remove("hidden");
    }
  };

  // Studio presets
  const presets = {
    reel: ["Write an Instagram Reel script", "Instagram", "Reel", "30–45 seconds", "Storytelling"],
    youtube: ["Write a YouTube video plan/script", "YouTube", "Long-form video", "8–12 minutes", "Storytelling"],
    captions: ["Write a caption + SEO keywords", "Instagram", "Caption", "Flexible", "Direct and punchy"],
    weekly: ["Build a weekly content plan", "Instagram", "Other", "Flexible", "Use my saved voice"],
  };
  $$(".preset-btn").forEach((b) => {
    b.onclick = () => {
      const [task, plat, type, dur, tone] = presets[b.dataset.preset];
      $("#stTask").value = task;
      $("#stPlatform").value = plat;
      $("#stType").value = type;
      $("#stDuration").value = dur;
      $("#stTone").value = tone;
      showToast(`${b.textContent} preset applied`);
    };
  });

  $("#studioForm").onsubmit = async (e) => {
    e.preventDefault();
    const btn = $("#stGenerateBtn");
    btn.disabled = true;
    btn.textContent = "Generating…";
    try {
      const res = await api("/api/studio/generate", {
        method: "POST",
        body: JSON.stringify({
          task: $("#stTask").value,
          platform: $("#stPlatform").value,
          content_type: $("#stType").value,
          topic: $("#stTopic").value,
          language: $("#stLanguage").value,
          duration: $("#stDuration").value,
          tone: $("#stTone").value,
          extra: $("#stExtra").value,
          use_web: $("#stWeb").checked,
          provider: state.aiProvider,
          model: state.aiModel || null,
        }),
      });
      showStudioDraft(
        {
          id: res.draft?.id,
          title: res.draft?.title || $("#stTopic").value.trim().slice(0, 75),
          platform: res.draft?.platform || $("#stPlatform").value,
          content_type: res.draft?.content_type || $("#stType").value,
          body: res.output,
        },
        res.agent_trace,
        res.review
      );
      showToast(`Generated & auto-saved to Library (#${res.draft?.id})`);
    } catch (err) {
      showToast(err.message);
    } finally {
      btn.disabled = false;
      btn.textContent = "Generate Draft";
    }
  };

  $("#stCopyBtn").onclick = () => {
    navigator.clipboard.writeText(state.studioOutput);
    showToast("Copied to clipboard");
  };
  $("#stExportBtn").onclick = () => exportText(state.studioOutput, "creator_draft.md");
  $("#stSaveBtn").onclick = async () => {
    if (state.studioDraftId) {
      const res = await api(`/api/drafts/${state.studioDraftId}`, {
        method: "PATCH",
        body: JSON.stringify({
          title: $("#stSaveTitle").value,
          platform: $("#stPlatform").value,
          content_type: $("#stType").value,
        }),
      });
      showStudioDraft(res.draft);
      showToast(`Updated draft #${res.draft.id}`);
    } else {
      const res = await api("/api/drafts", {
        method: "POST",
        body: JSON.stringify({
          title: $("#stSaveTitle").value,
          platform: $("#stPlatform").value,
          content_type: $("#stType").value,
          body: state.studioOutput,
        }),
      });
      state.studioDraftId = res.id;
      showToast(`Saved as draft #${res.id}`);
    }
  };
  $("#stScheduleBtn").onclick = async () => {
    const tomorrow = new Date(Date.now() + 86400000).toISOString().slice(0, 10);
    await api("/api/calendar", {
      method: "POST",
      body: JSON.stringify({
        title: $("#stSaveTitle").value,
        platform: $("#stPlatform").value,
        content_type: $("#stType").value === "Caption" ? "Other" : $("#stType").value,
        scheduled_date: tomorrow,
        notes: "Scheduled from Content Studio",
      }),
    });
    showToast("Added to tomorrow's calendar");
  };

  // Chat
  $("#chatForm").onsubmit = (e) => {
    e.preventDefault();
    const val = $("#chatInput").value;
    $("#chatInput").value = "";
    sendChat(val);
  };
  $("#chatClearBtn").onclick = async () => {
    await api("/api/chat", { method: "DELETE" }).catch(() => {});
    state.chatHistory = [];
    $("#chatAgentTraceWrap").classList.add("hidden");
    renderChatMessages();
    showToast("Chat cleared");
  };
  $$(".chat-starter").forEach((b) => (b.onclick = () => sendChat(b.dataset.prompt)));

  // Library
  $("#libSearch").oninput = () => loadLibrary();
  $$("#libPlatformPills .seg-pill").forEach((b) => {
    b.onclick = () => {
      $$("#libPlatformPills .seg-pill").forEach((x) => x.classList.remove("active"));
      b.classList.add("active");
      state.libFilter = b.dataset.plat;
      loadLibrary();
    };
  });

  // Calendar
  const tomorrowISO = new Date(Date.now() + 86400000).toISOString().slice(0, 10);
  $("#calDate").value = tomorrowISO;
  $("#pfDate").value = new Date().toISOString().slice(0, 10);
  $("#calForm").onsubmit = async (e) => {
    e.preventDefault();
    await api("/api/calendar", {
      method: "POST",
      body: JSON.stringify({
        title: $("#calTitle").value,
        platform: $("#calPlatform").value,
        content_type: $("#calType").value,
        scheduled_date: $("#calDate").value,
        notes: $("#calNotes").value,
      }),
    });
    $("#calTitle").value = "";
    $("#calNotes").value = "";
    showToast("Scheduled");
    loadCalendar();
  };

  // Performance
  $("#perfForm").onsubmit = async (e) => {
    e.preventDefault();
    await api("/api/performance", {
      method: "POST",
      body: JSON.stringify({
        title: $("#pfTitle").value,
        platform: $("#pfPlatform").value,
        published_date: $("#pfDate").value,
        views: Number($("#pfViews").value || 0),
        likes: Number($("#pfLikes").value || 0),
        comments: Number($("#pfComments").value || 0),
        shares: Number($("#pfShares").value || 0),
        saves: Number($("#pfSaves").value || 0),
        followers_gained: Number($("#pfFollowers").value || 0),
        notes: $("#pfNotes").value,
      }),
    });
    $("#pfTitle").value = "";
    $("#pfNotes").value = "";
    showToast("Metrics logged");
    loadPerformance();
  };

  // Profile tabs
  $$("#profileTabPills .seg-pill").forEach((b) => {
    b.onclick = () => {
      $$("#profileTabPills .seg-pill").forEach((x) => x.classList.remove("active"));
      b.classList.add("active");
      $$(".ptab-pane").forEach((p) => p.classList.toggle("active", p.id === `ptab-${b.dataset.ptab}`));
    };
  });

  $("#profileForm").onsubmit = async (e) => {
    e.preventDefault();
    await api("/api/profile", {
      method: "PUT",
      body: JSON.stringify({
        creator_name: $("#prName").value,
        audience: $("#prAudience").value,
        primary_language: $("#prLanguage").value,
        posting_goal: $("#prGoal").value,
        platforms: $("#prPlatforms").value.split(",").map((s) => s.trim()).filter(Boolean),
        content_pillars: $("#prPillars").value.split("\n").map((s) => s.trim()).filter(Boolean),
        voice: $("#prVoice").value,
        audience_problem: $("#prProblem").value,
        avoid: $("#prAvoid").value,
        brand_notes: $("#prNotes").value,
      }),
    });
    showToast("Creator profile saved");
  };

  $("#memoryForm").onsubmit = async (e) => {
    e.preventDefault();
    const res = await api("/api/memories", {
      method: "POST",
      body: JSON.stringify({ category: $("#memCategory").value, note: $("#memNote").value }),
    });
    $("#memNote").value = "";
    renderMemories(res.memories);
    showToast("Memory saved");
  };

  $("#aiSavePrefsBtn").onclick = () => {
    state.aiProvider = $("#aiProviderSelect").value;
    state.aiModel = $("#aiModelInput").value.trim();
    showToast("AI engine settings applied");
  };

  $("#securityForm").onsubmit = async (e) => {
    e.preventDefault();
    try {
      const res = await api("/api/auth/account", {
        method: "PATCH",
        body: JSON.stringify({
          current_password: $("#secCurrentPw").value,
          new_email: $("#secEmail").value,
          new_phone: $("#secPhone").value,
          new_password: $("#secNewPw").value,
        }),
      });
      state.user = res.user;
      $("#secCurrentPw").value = "";
      $("#secNewPw").value = "";
      showToast("Account updated");
    } catch (err) {
      showToast(err.message);
    }
  };
}

/* --- Boot --- */
(async function init() {
  if (localStorage.getItem(TOKEN_KEY)) {
    $("#landingView").classList.add("hidden");
  }
  bindEvents();
  initScrollChoreography();
  startAurora("heroAurora");
  startAurora("wsAurora");
  try {
    const me = await api("/api/auth/me");
    applyAuthState(me.user, me.provider);
  } catch {
    applyAuthState(null);
  }
})();
