(function () {
    function storageKey(uid) {
        return `watchHistory_${uid}`;
    }

    function readHistory(uid) {
        if (!uid) return [];
        try {
            const value = JSON.parse(localStorage.getItem(storageKey(uid)) || "[]");
            if (!Array.isArray(value)) return [];
            const ids = new Set();
            return value.filter(item => {
                const id = String(item?.id ?? "");
                if (!id || ids.has(id)) return false;
                ids.add(id);
                return true;
            });
        } catch (error) {
            console.error("Unable to read watch history:", error);
            return [];
        }
    }

    function writeHistory(uid, items) {
        if (!uid) return;
        try {
            localStorage.setItem(storageKey(uid), JSON.stringify(items));
        } catch (error) {
            console.error("Unable to save watch history:", error);
        }
    }

    // TODO: replace with Firestore later
    window.getHistory = function (uid) {
        return readHistory(uid).sort((a, b) => Number(b.watchedAt) - Number(a.watchedAt));
    };

    window.recordWatch = function (uid, video) {
        if (!uid || !video || !video.id) return;
        const items = readHistory(uid);
        const index = items.findIndex(item => String(item.id) === String(video.id));
        if (index >= 0) {
            items[index].watchedAt = Date.now();
            writeHistory(uid, items);
            return;
        }
        items.push({
            id: String(video.id),
            title: video.title || "",
            thumbnail: video.thumbnail || "",
            course: video.course || "",
            watchedAt: Date.now(),
            progress: 0
        });
        writeHistory(uid, items);
    };

    window.updateProgress = function (uid, id, pct) {
        if (!uid || !id) return;
        const items = readHistory(uid);
        const item = items.find(video => String(video.id) === String(id));
        if (!item) return;
        const progress = Math.max(0, Math.min(100, Number(pct) || 0));
        item.progress = Math.max(Number(item.progress) || 0, progress);
        writeHistory(uid, items);
    };

    window.removeFromHistory = function (uid, ids) {
        if (!uid || !Array.isArray(ids)) return;
        const removed = new Set(ids.map(String));
        writeHistory(uid, readHistory(uid).filter(item => !removed.has(String(item.id))));
    };
})();
