/**
 * Shared Application Shell — Provides XSS-safe HTML escaping, responsive mobile
 * sidebar toggle, unified navigation links, auth status widget, and PDF export helper.
 */
(function () {
  window.escapeHtml = function (str) {
    if (str === null || str === undefined) return "";
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  };

  window.renderEmptyState = function (containerEl, title, message) {
    if (!containerEl) return;
    containerEl.innerHTML = `
      <div class="empty-state">
        <h3>${window.escapeHtml(title)}</h3>
        <p>${window.escapeHtml(message)}</p>
        <p id="ephemeralStorageHint" class="muted" style="display:none; font-size:12.5px; color:#fde68a; margin-bottom:16px;"></p>
        <div style="display:flex; gap:12px; justify-content:center; flex-wrap:wrap;">
          <a href="page.html" class="btn-primary">Upload Resume</a>
          <a href="history.html" class="btn-secondary">View Saved History</a>
        </div>
      </div>
    `;
    fetch("/api/health")
      .then((r) => (r.ok ? r.json() : null))
      .then((h) => {
        const hint = document.getElementById("ephemeralStorageHint");
        if (hint && h && h.storage_persistent === false) {
          hint.style.display = "block";
          hint.textContent =
            "Server notice: Ephemeral /tmp storage is active because DATABASE_URL is not configured. Add a PostgreSQL/Supabase DATABASE_URL in Vercel Environment Variables so sessions persist across all serverless routes.";
        }
      })
      .catch(() => {});
  };

  window.fetchSessionData = async function (endpoint, sessionId) {
    const cacheKey = "ephemeral_cache_" + sessionId;
    let res;
    let data = null;
    try {
      res = await fetch(`${endpoint}?session_id=${encodeURIComponent(sessionId)}`, {
        credentials: "same-origin"
      });
      data = await res.json();
    } catch (e) {
      res = null;
    }

    if (res && res.ok && data && !data.error) {
      // Refresh browser-tab fallback cache if one was initialized on an ephemeral host
      const existingRaw = sessionStorage.getItem(cacheKey);
      if (existingRaw) {
        try {
          const parsed = JSON.parse(existingRaw);
          parsed[endpoint] = data;
          sessionStorage.setItem(cacheKey, JSON.stringify(parsed));
        } catch (_e) {}
      }
      return { ok: true, data: data, fromCache: false };
    }

    if ((!res || res.status === 404) && sessionStorage.getItem(cacheKey)) {
      try {
        const cached = JSON.parse(sessionStorage.getItem(cacheKey));
        if (cached && cached[endpoint]) {
          return { ok: true, data: cached[endpoint], fromCache: true };
        }
      } catch (_e) {}
    }

    return {
      ok: false,
      data: data || { error: "Failed to load data. Check server connection." },
      fromCache: false,
    };
  };

  window.downloadPdfReport = function () {
    const sessionId = localStorage.getItem("session_id");
    if (!sessionId) {
      alert("Please upload or open an analyzed resume first.");
      return;
    }
    window.location.href = `/api/report/pdf?session_id=${encodeURIComponent(sessionId)}`;
  };

  const NAV_ITEMS = [
    { href: "page.html", label: "📄 Upload Resume" },
    { href: "page3.html", label: "📊 Dashboard" },
    { href: "resume-summary.html", label: "📑 Resume Summary" },
    { href: "ats-analysis.html", label: "🧾 ATS Analysis" },
    { href: "job-match.html", label: "🎯 JD Matcher" },
    { href: "recommended-job-role.html", label: "💼 Recommended Role" },
    { href: "suggested-courses.html", label: "📚 Suggested Courses" },
    { href: "learning-roadmap.html", label: "🚀 Learning Roadmap" },
    { href: "history.html", label: "🗂 Analysis History" },
    { href: "settings.html", label: "⚙ Settings" },
  ];

  function initShell() {
    const sidebar = document.querySelector(".sidebar");
    if (!sidebar) return;

    const currentPage = window.location.pathname.split("/").pop() || "page.html";

    // Build mobile top bar if missing
    if (!document.querySelector(".mobile-topbar")) {
      const topbar = document.createElement("header");
      topbar.className = "mobile-topbar";
      topbar.innerHTML = `
        <span class="brand">Career AI · Skills Check</span>
        <button type="button" class="menu-toggle" aria-label="Toggle navigation" aria-expanded="false">☰ Menu</button>
      `;
      document.body.insertBefore(topbar, document.body.firstChild);

      const toggleBtn = topbar.querySelector(".menu-toggle");
      toggleBtn.addEventListener("click", function () {
        const isOpen = sidebar.classList.toggle("open");
        toggleBtn.setAttribute("aria-expanded", String(isOpen));
      });
    }

    // Standardize sidebar nav links
    const navListHtml = NAV_ITEMS.map((item) => {
      const activeCls = item.href === currentPage ? ' class="active"' : "";
      return `<li${activeCls}><a href="${item.href}">${item.label}</a></li>`;
    }).join("");

    sidebar.innerHTML = `
      <div class="sidebar-nav-wrap">
        <h2>Career AI</h2>
        <nav aria-label="Main navigation">
          <ul>${navListHtml}</ul>
        </nav>
      </div>
      <div class="sidebar-auth" id="sidebarAuth">
        <div class="user-badge">Guest Mode</div>
        <div class="auth-actions">
          <a href="auth.html" class="btn-sm">Sign In / Register</a>
        </div>
      </div>
    `;

    // Populate live auth state
    fetch("/api/auth/me", { credentials: "same-origin" })
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        const authBox = document.getElementById("sidebarAuth");
        if (!authBox || !data) return;
        if (data.authenticated && data.user) {
          localStorage.setItem("auth_user", JSON.stringify(data.user));
          authBox.innerHTML = `
            <div class="user-badge">👤 ${window.escapeHtml(data.user.name)}</div>
            <div class="auth-actions">
              <a href="history.html" class="btn-sm">History</a>
              <button type="button" class="btn-sm" id="logoutBtn">Logout</button>
            </div>
          `;
          const logoutBtn = document.getElementById("logoutBtn");
          if (logoutBtn) {
            logoutBtn.addEventListener("click", async function () {
              await fetch("/api/auth/logout", { method: "POST", credentials: "same-origin" });
              localStorage.removeItem("auth_user");
              window.location.href = "auth.html";
            });
          }
        } else {
          localStorage.removeItem("auth_user");
        }
      })
      .catch(() => {});
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initShell);
  } else {
    initShell();
  }
})();
