(() => {
    const storageKey = "notespark-theme";
    const root = document.documentElement;
    const storedTheme = localStorage.getItem(storageKey);

    if (storedTheme === "light") {
        root.classList.add("light");
        root.classList.remove("dark");
    }

    document.querySelectorAll("#profile-button, [data-account-menu-button]").forEach(button => {
        button.querySelectorAll("img").forEach(image => image.remove());

        let icon = button.querySelector(".material-symbols-outlined");
        if (!icon) {
            icon = document.createElement("span");
            button.append(icon);
        }
        icon.className = "material-symbols-outlined text-primary text-lg";
        icon.textContent = "person";
        icon.setAttribute("aria-hidden", "true");
        button.classList.add("flex", "items-center", "justify-center");
        button.classList.remove("object-cover");
    });

    const settingsButton = document.createElement("button");
    settingsButton.id = "theme-settings-button";
    settingsButton.type = "button";
    settingsButton.className = "fixed right-4 bottom-4 z-[100] flex h-12 w-12 items-center justify-center rounded-full border border-outline-variant/30 bg-surface-container-highest text-on-surface shadow-xl transition hover:scale-105 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary";
    settingsButton.setAttribute("aria-label", "Open display settings");
    settingsButton.setAttribute("aria-expanded", "false");
    settingsButton.innerHTML = '<span class="material-symbols-outlined" aria-hidden="true">settings</span>';

    const panel = document.createElement("section");
    panel.id = "theme-settings-panel";
    panel.className = "fixed bottom-20 right-4 z-[100] hidden w-64 rounded-xl border border-outline-variant/30 bg-surface-container-highest p-4 text-on-surface shadow-2xl";
    panel.setAttribute("aria-label", "Display settings");
    panel.innerHTML = `
        <h2 class="mb-3 text-sm font-bold">Display settings</h2>
        <button id="theme-mode-toggle" type="button" class="flex w-full items-center justify-between rounded-lg border border-outline-variant/30 bg-surface-container px-3 py-3 text-left text-sm font-medium transition hover:bg-surface-container-high focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary">
            <span id="theme-mode-label"></span>
            <span id="theme-mode-icon" class="material-symbols-outlined" aria-hidden="true"></span>
        </button>
    `;

    document.body.append(settingsButton, panel);

    const modeButton = panel.querySelector("#theme-mode-toggle");
    const modeLabel = panel.querySelector("#theme-mode-label");
    const modeIcon = panel.querySelector("#theme-mode-icon");

    function updateControl() {
        const lightMode = root.classList.contains("light");
        modeLabel.textContent = lightMode ? "Switch to dark mode" : "Switch to light mode";
        modeIcon.textContent = lightMode ? "dark_mode" : "light_mode";
        modeButton.setAttribute("aria-pressed", String(lightMode));
        modeButton.setAttribute("aria-label", modeLabel.textContent);
    }

    function positionButton() {
        const hasBottomNav = [...document.querySelectorAll("nav")].some(nav => {
            const style = getComputedStyle(nav);
            return style.position === "fixed" && style.display !== "none" && style.bottom === "0px";
        });
        settingsButton.style.bottom = hasBottomNav ? "5rem" : "1rem";
    }

    settingsButton.addEventListener("click", () => {
        const opening = panel.classList.contains("hidden");
        panel.classList.toggle("hidden", !opening);
        settingsButton.setAttribute("aria-expanded", String(opening));
    });

    document.querySelectorAll("[data-theme-settings-trigger]").forEach(trigger => {
        trigger.addEventListener("click", event => {
            event.preventDefault();
            event.stopPropagation();
            panel.classList.remove("hidden");
            settingsButton.setAttribute("aria-expanded", "true");
        });
    });

    modeButton.addEventListener("click", () => {
        const lightMode = !root.classList.contains("light");
        root.classList.toggle("light", lightMode);
        root.classList.toggle("dark", !lightMode);
        localStorage.setItem(storageKey, lightMode ? "light" : "dark");
        updateControl();
    });

    document.addEventListener("click", event => {
        if (!panel.contains(event.target) && !settingsButton.contains(event.target)) {
            panel.classList.add("hidden");
            settingsButton.setAttribute("aria-expanded", "false");
        }
    });

    window.addEventListener("resize", positionButton);
    updateControl();
    positionButton();
})();
