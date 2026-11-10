(() => {
  const loadingPage = "loading.html";
  const transitionDuration = 1800;

  function getSafeTarget(target) {
    const url = new URL(target, window.location.href);
    const isLocalHtmlPage = url.origin === window.location.origin && url.pathname.endsWith(".html");
    return isLocalHtmlPage ? `${url.pathname.split("/").pop()}${url.search}${url.hash}` : null;
  }

  window.navigateWithLoading = (target) => {
    const safeTarget = getSafeTarget(target);
    if (!safeTarget || safeTarget === window.location.pathname.split("/").pop()) return;
    const targetPage = safeTarget.split(/[?#]/)[0];
    const verification = targetPage === "dashboard.html" ? "&verify=auth" : "";
    window.location.href = `${loadingPage}?next=${encodeURIComponent(safeTarget)}${verification}`;
  };

  document.addEventListener("click", (event) => {
    const link = event.target.closest("a[href]");
    if (!link || event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || link.target === "_blank") return;
    if (link.hasAttribute("data-skip-page-transition")) return;

    const target = getSafeTarget(link.href);
    if (!target || target === window.location.pathname.split("/").pop()) return;
    if (target.startsWith(`${loadingPage}?`)) return;

    const currentPage = window.location.pathname.split("/").pop();
    const targetPage = target.split(/[?#]/)[0];
    if (targetPage === currentPage) return;
    const isBrowseLessonsNavigation =
      (currentPage === "library.html" && targetPage === "lessons.html") ||
      (currentPage === "lessons.html" && targetPage === "library.html");
    if (isBrowseLessonsNavigation) return;

    event.preventDefault();
    window.navigateWithLoading(target);
  });

  if (window.location.pathname.endsWith(`/${loadingPage}`)) {
    if (new URLSearchParams(window.location.search).get("verify") === "auth") return;

    const requestedTarget = new URLSearchParams(window.location.search).get("next");
    const safeTarget = requestedTarget && getSafeTarget(requestedTarget);
    const destination = safeTarget || "landing.html";
    window.setTimeout(() => {
      window.location.replace(destination);
    }, transitionDuration);
  }
})();
