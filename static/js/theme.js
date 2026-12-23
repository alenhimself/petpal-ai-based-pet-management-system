// Petpal — Light/Dark theme persistence (zero external dependencies)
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

  document.addEventListener("DOMContentLoaded", function () {
    const current = document.documentElement.getAttribute("data-theme") || "light";
    applyTheme(current);

    const btn = document.getElementById("themeToggle");
    if (!btn) return;
    btn.addEventListener("click", function () {
      const now = document.documentElement.getAttribute("data-theme") || "light";
      const next = now === "dark" ? "light" : "dark";
      localStorage.setItem(STORAGE_KEY, next);
      applyTheme(next);
    });
  });
})();
