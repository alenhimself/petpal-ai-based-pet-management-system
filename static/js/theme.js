// Petpal — Theme Persistence, Navbar Scroll State & Scroll Reveals
(function () {
  const STORAGE_KEY = "petpal-theme";

  function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    document.documentElement.setAttribute("data-bs-theme", theme);
    const btn = document.getElementById("themeToggle");
    if (btn) {
      const next = theme === "dark" ? "light" : "dark";
      btn.setAttribute("aria-label", `Switch to ${next} mode`);
      btn.setAttribute("title", `Switch to ${next} mode`);
    }
  }

  function initThemeToggle() {
    const current = document.documentElement.getAttribute("data-theme") || "light";
    applyTheme(current);

    const btn = document.getElementById("themeToggle");
    if (!btn) return;
    btn.addEventListener("click", function () {
      const now = document.documentElement.getAttribute("data-theme") || "light";
      const next = now === "dark" ? "light" : "dark";
      try {
        localStorage.setItem(STORAGE_KEY, next);
      } catch (e) {}
      applyTheme(next);
    });
  }

  function initNavbarScroll() {
    const nav = document.querySelector(".pp-nav");
    if (!nav) return;
    const sync = function () {
      nav.classList.toggle("is-scrolled", window.scrollY > 8);
    };
    sync();
    window.addEventListener("scroll", sync, { passive: true });
  }

  function initScrollReveals() {
    const targets = document.querySelectorAll("[data-reveal]");
    if (!targets.length) return;

    targets.forEach(function (el) {
      const delay = el.getAttribute("data-delay");
      if (delay) {
        el.style.setProperty("--delay", delay + "ms");
      }
    });

    if (!("IntersectionObserver" in window)) {
      targets.forEach(function (el) { el.classList.add("is-visible"); });
      return;
    }

    const observer = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.08, rootMargin: "0px 0px -24px 0px" }
    );

    targets.forEach(function (el) {
      observer.observe(el);
    });
  }

  function initPasswordToggles() {
    const buttons = document.querySelectorAll("[data-pw-toggle]");
    if (!buttons.length) return;
    buttons.forEach(function (btn) {
      btn.addEventListener("click", function () {
        const wrap = btn.closest(".pp-input-wrap");
        if (!wrap) return;
        const input = wrap.querySelector("input");
        if (!input) return;
        const show = input.type === "password";
        input.type = show ? "text" : "password";
        btn.setAttribute("aria-label", show ? "Hide password" : "Show password");
        btn.setAttribute("aria-pressed", show ? "true" : "false");
      });
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    initThemeToggle();
    initNavbarScroll();
    initScrollReveals();
    initPasswordToggles();
  });
})();
