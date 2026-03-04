// ===== Job actions =====

async function post(url) {
  try {
    const resp = await fetch(url, { method: "POST" });
    return resp.ok ? await resp.json() : null;
  } catch (e) {
    console.error("Request failed:", e);
    return null;
  }
}

function removeCard(jobId) {
  const card = document.getElementById("job-" + jobId);
  if (card) {
    card.style.transition = "opacity 0.3s, transform 0.3s";
    card.style.opacity = "0";
    card.style.transform = "translateX(8px)";
    setTimeout(() => card.remove(), 300);
  }
}

function updateNewBadge(jobId) {
  const card = document.getElementById("job-" + jobId);
  if (!card) return;
  card.classList.remove("is-new");
  const badge = card.querySelector(".badge-new");
  if (badge) badge.remove();
}

async function markSeen(jobId) {
  await post("/jobs/" + jobId + "/seen");
  updateNewBadge(jobId);
  updateNewCount(-1);
}

async function toggleSave(jobId, btn) {
  const data = await post("/jobs/" + jobId + "/save");
  if (!data) return;
  const card = document.getElementById("job-" + jobId);
  if (data.is_saved) {
    btn.textContent = "★ Saved";
    btn.classList.add("saved");
    card && card.classList.add("is-saved");
  } else {
    btn.textContent = "☆ Save";
    btn.classList.remove("saved");
    card && card.classList.remove("is-saved");
  }
}

async function dismissJob(jobId) {
  await post("/jobs/" + jobId + "/dismiss");
  removeCard(jobId);
  updateNewCount(-1);
}

async function markAllSeen() {
  const data = await post("/jobs/mark-all-seen");
  if (!data) return;
  // Remove all "new" styling
  document.querySelectorAll(".job-card.is-new").forEach(card => {
    card.classList.remove("is-new");
    const badge = card.querySelector(".badge-new");
    if (badge) badge.remove();
  });
  // Update counter to 0
  const counter = document.querySelector(".badge-new");
  if (counter) counter.textContent = "0 new";
  const markAllBtn = document.querySelector(".btn-outline[onclick='markAllSeen()']");
  if (markAllBtn) markAllBtn.style.display = "none";
}

// Update the new count badge in the page header
function updateNewCount(delta) {
  const badge = document.querySelector(".page-header .badge-new");
  if (!badge) return;
  const current = parseInt(badge.textContent) || 0;
  const next = Math.max(0, current + delta);
  badge.textContent = next + " new";
}

// ===== Auto-refresh =====
// Poll for new jobs every 5 minutes
let autoRefreshTimer = null;

function startAutoRefresh(intervalMs = 5 * 60 * 1000) {
  autoRefreshTimer = setInterval(() => {
    // Soft refresh: reload only if the user is not actively filtering
    const url = new URL(window.location.href);
    if (!url.searchParams.get("search")) {
      window.location.reload();
    }
  }, intervalMs);
}

// Start auto-refresh when on the dashboard
if (window.location.pathname === "/") {
  startAutoRefresh();
}
