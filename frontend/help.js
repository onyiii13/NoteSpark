(() => {
    const triggers = [...document.querySelectorAll("[data-help-trigger]")];
    if (triggers.length === 0) return;

    const dialog = document.createElement("div");
    dialog.id = "notespark-help-dialog";
    dialog.className = "fixed inset-0 z-[110] hidden items-center justify-center bg-slate-950/70 p-4 backdrop-blur-sm";
    dialog.setAttribute("role", "dialog");
    dialog.setAttribute("aria-modal", "true");
    dialog.setAttribute("aria-labelledby", "notespark-help-title");
    dialog.innerHTML = `
        <section class="relative max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-2xl border border-outline-variant/30 bg-surface-container-highest p-6 text-on-surface shadow-2xl sm:p-8">
            <button type="button" data-help-close class="absolute right-4 top-4 flex h-10 w-10 items-center justify-center rounded-full text-on-surface-variant transition hover:bg-surface-container-high focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary" aria-label="Close help">
                <span class="material-symbols-outlined" aria-hidden="true">close</span>
            </button>
            <span class="mb-2 inline-flex items-center gap-2 text-sm font-bold uppercase tracking-widest text-primary">
                <span class="material-symbols-outlined" aria-hidden="true">help</span>
                NoteSpark Help
            </span>
            <h2 id="notespark-help-title" class="mb-2 pr-12 text-3xl font-bold">How can we help?</h2>
            <p class="mb-6 text-sm text-on-surface-variant">Quick answers for creating, finding, and saving lessons.</p>

            <div class="space-y-3">
                <details class="rounded-xl border border-outline-variant/20 bg-surface-container p-4" open>
                    <summary class="cursor-pointer font-semibold">Create a video from your material</summary>
                    <p class="mt-3 text-sm leading-6 text-on-surface-variant">
                        Open Dashboard and upload a PDF, DOCX, JPG, or PNG file up to 20 MB. Choose a clear, focused section of notes. Generation can take a few minutes; keep the page open and follow the status message until it finishes.
                    </p>
                </details>
                <details class="rounded-xl border border-outline-variant/20 bg-surface-container p-4">
                    <summary class="cursor-pointer font-semibold">Find and save lessons</summary>
                    <p class="mt-3 text-sm leading-6 text-on-surface-variant">
                        Browse the course library for existing lessons. After watching a lesson, use its save-to-library control to keep it in My Lessons and track your progress. New videos from your uploads appear in Dashboard's recent videos.
                    </p>
                </details>
                <details class="rounded-xl border border-outline-variant/20 bg-surface-container p-4">
                    <summary class="cursor-pointer font-semibold">An upload failed or no lesson matched</summary>
                    <p class="mt-3 text-sm leading-6 text-on-surface-variant">
                        Check the file type and 20 MB limit, then try a clearer file with selectable text or readable, well-lit pages. If no existing lesson is a close match, NoteSpark may create a new video from the material instead.
                    </p>
                </details>
                <details class="rounded-xl border border-outline-variant/20 bg-surface-container p-4">
                    <summary class="cursor-pointer font-semibold">A video will not play</summary>
                    <p class="mt-3 text-sm leading-6 text-on-surface-variant">
                        Reopen the lesson from its card and allow the video a moment to load. If it still does not play, refresh the page and try again after generation has completed.
                    </p>
                </details>
            </div>

            <nav aria-label="Help shortcuts" class="mt-6 flex flex-wrap gap-3">
                <a href="dashboard.html" class="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2.5 text-sm font-bold text-on-primary transition hover:opacity-90">
                    <span class="material-symbols-outlined text-lg" aria-hidden="true">upload_file</span>
                    Open Dashboard
                </a>
                <a href="library.html" class="inline-flex items-center gap-2 rounded-lg border border-outline-variant/30 px-4 py-2.5 text-sm font-semibold transition hover:bg-surface-container">
                    <span class="material-symbols-outlined text-lg" aria-hidden="true">menu_book</span>
                    Browse Lessons
                </a>
            </nav>
        </section>
    `;
    document.body.append(dialog);

    const closeButton = dialog.querySelector("[data-help-close]");
    let previousFocus = null;

    function closeHelp() {
        dialog.classList.add("hidden");
        dialog.classList.remove("flex");
        document.body.classList.remove("overflow-hidden");
        if (previousFocus && previousFocus.isConnected) previousFocus.focus();
    }

    function openHelp(trigger) {
        previousFocus = trigger;
        dialog.classList.remove("hidden");
        dialog.classList.add("flex");
        document.body.classList.add("overflow-hidden");
        closeButton.focus();
    }

    triggers.forEach(trigger => {
        trigger.addEventListener("click", event => {
            event.preventDefault();
            openHelp(trigger);
        });
    });

    closeButton.addEventListener("click", closeHelp);
    dialog.addEventListener("click", event => {
        if (event.target === dialog) closeHelp();
    });
    dialog.addEventListener("keydown", event => {
        if (event.key === "Escape") {
            closeHelp();
            return;
        }
        if (event.key !== "Tab") return;

        const focusable = [...dialog.querySelectorAll("button:not(:disabled), a[href], summary")]
            .filter(element => element.getClientRects().length > 0);
        if (focusable.length === 0) return;

        const first = focusable[0];
        const last = focusable[focusable.length - 1];
        if (event.shiftKey && document.activeElement === first) {
            event.preventDefault();
            last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
            event.preventDefault();
            first.focus();
        }
    });
})();
