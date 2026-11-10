(function () {
    const MAX_NOTIFICATIONS = 20;

    function storageKey(uid) {
        return `notifications_${uid}`;
    }

    function read(uid) {
        if (!uid) return [];
        try {
            const value = JSON.parse(localStorage.getItem(storageKey(uid)) || "[]");
            return Array.isArray(value) ? value : [];
        } catch (error) {
            console.error("Unable to read notifications:", error);
            return [];
        }
    }

    function write(uid, items) {
        if (!uid) return;
        try {
            localStorage.setItem(storageKey(uid), JSON.stringify(items.slice(0, MAX_NOTIFICATIONS)));
        } catch (error) {
            console.error("Unable to save notifications:", error);
        }
    }

    function escapeHtml(value) {
        return String(value ?? "").replace(/[&<>"']/g, character => ({
            "&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;", "'": "&#39;"
        })[character]);
    }

    function relativeTime(timestamp) {
        const elapsed = Math.max(0, Date.now() - Number(timestamp || 0));
        const minutes = Math.floor(elapsed / 60000);
        if (minutes < 1) return "Just now";
        if (minutes < 60) return `${minutes} min ago`;
        const hours = Math.floor(minutes / 60);
        if (hours < 24) return `${hours} hr ago`;
        const days = Math.floor(hours / 24);
        return `${days} day${days === 1 ? "" : "s"} ago`;
    }

    window.addNotification = function (uid, notification) {
        if (!uid || !notification) return;
        const items = read(uid);
        items.unshift({
            id: `${Date.now()}-${Math.random().toString(36).slice(2)}`,
            title: String(notification.title || ""),
            message: String(notification.message || ""),
            createdAt: Date.now(),
            read: false
        });
        write(uid, items);
        if (window.currentNotificationUid === uid) window.renderNotifications();
    };

    window.getNotifications = function (uid) {
        return read(uid).sort((a, b) => Number(b.createdAt) - Number(a.createdAt)).slice(0, MAX_NOTIFICATIONS);
    };

    window.markAllRead = function (uid) {
        write(uid, read(uid).map(item => ({ ...item, read: true })));
    };

    window.renderNotifications = function () {
        const uid = window.currentNotificationUid;
        const dropdown = document.getElementById("notification-dropdown");
        const dot = document.getElementById("notification-dot");
        if (!dropdown || !dot) return;
        if (!uid) {
            dot.classList.add("hidden");
            dropdown.innerHTML = `<p class="px-4 py-8 text-sm text-on-surface-variant text-center">No notifications</p>`;
            return;
        }
        const items = window.getNotifications(uid);
        dot.classList.toggle("hidden", !items.some(item => !item.read));
        const list = items.length
            ? `<div class="max-h-80 overflow-y-auto">${items.map(item => `<div class="flex gap-3 px-4 py-3 border-t border-outline-variant/10">
<span class="material-symbols-outlined text-primary text-xl">notifications</span>
<div class="min-w-0 flex-1"><p class="text-sm font-bold text-on-surface">${escapeHtml(item.title)}</p><p class="text-xs text-on-surface-variant mt-0.5">${escapeHtml(item.message)}</p><p class="text-[10px] text-slate-400 mt-1">${relativeTime(item.createdAt)}</p></div>
</div>`).join("")}</div>`
            : `<p class="px-4 py-8 text-sm text-on-surface-variant text-center">No notifications</p>`;
        dropdown.innerHTML = `<div class="px-4 py-3 font-bold text-sm text-on-surface">Notifications</div>${list}`;
    };

    // Backend: call addNotification when a video finishes generating.
    window.initNotifications = function (uid) {
        window.currentNotificationUid = uid;
        const button = document.getElementById("notification-button");
        const dropdown = document.getElementById("notification-dropdown");
        const profileDropdown = document.getElementById("profile-dropdown")
            || document.querySelector("[data-account-menu] [data-account-menu-panel]");
        const profileButton = document.getElementById("profile-button")
            || profileDropdown?.closest("[data-account-menu]")?.querySelector("[data-account-menu-button]");
        if (!button || !dropdown) return;

        window.renderNotifications();
        if (button.dataset.notificationsBound === "true") return;
        button.dataset.notificationsBound = "true";

        button.addEventListener("click", event => {
            event.stopPropagation();
            profileDropdown?.classList.add("hidden");
            profileButton?.setAttribute("aria-expanded", "false");
            const opening = dropdown.classList.contains("hidden");
            dropdown.classList.toggle("hidden", !opening);
            if (opening) {
                window.markAllRead(window.currentNotificationUid);
                window.renderNotifications();
            }
        });
        dropdown.addEventListener("click", event => event.stopPropagation());
        document.addEventListener("click", () => dropdown.classList.add("hidden"));
    };
})();
