/* NoteSpark library store: which lessons a person saved, and how far they got.
   Kept in localStorage, one bucket per signed-in user (uid). */
(function () {
  var PREFIX = 'notespark-library-v1:';
  function key(uid) { return PREFIX + (uid || 'guest'); }
  function load(uid) {
    try {
      var d = JSON.parse(localStorage.getItem(key(uid)) || 'null');
      if (d && Array.isArray(d.saved)) { d.progress = d.progress || {}; return d; }
    } catch (e) {}
    return { saved: [], progress: {} };
  }
  function save(uid, d) {
    try { localStorage.setItem(key(uid), JSON.stringify(d)); return true; } catch (e) { return false; }
  }
  function statusOf(pct) { return pct >= 95 ? 'completed' : pct > 0 ? 'in-progress' : 'not-started'; }

  window.NSLibrary = {
    list: function (uid) { return load(uid).saved.slice(); },
    has: function (uid, id) { return load(uid).saved.some(function (s) { return s.id === id; }); },
    add: function (uid, item) {
      var d = load(uid);
      if (d.saved.some(function (s) { return s.id === item.id; })) return true;
      d.saved.push({ id: item.id, title: item.title || item.id, addedAt: Date.now() });
      return save(uid, d);
    },
    remove: function (uid, id) {
      var d = load(uid);
      d.saved = d.saved.filter(function (s) { return s.id !== id; });
      return save(uid, d);
    },
    removeGeneratedFromAllUsers: function (id) {
      var keys = [];
      var succeeded = true;
      for (var i = 0; i < localStorage.length; i++) {
        var storageKey = localStorage.key(i);
        if (storageKey && storageKey.indexOf(PREFIX) === 0) keys.push(storageKey);
      }

      keys.forEach(function (storageKey) {
        var data;
        try {
          data = JSON.parse(localStorage.getItem(storageKey) || 'null');
        } catch (error) {
          console.error('Unable to read a saved library while deleting a generated video:', error);
          succeeded = false;
          return;
        }
        if (!data || !Array.isArray(data.saved)) return;

        var saved = data.saved.filter(function (item) { return item.id !== id; });
        var progress = data.progress && typeof data.progress === 'object' ? data.progress : {};
        var hadProgress = Object.prototype.hasOwnProperty.call(progress, id);
        if (saved.length === data.saved.length && !hadProgress) return;
        data.saved = saved;
        delete progress[id];
        data.progress = progress;

        try {
          localStorage.setItem(storageKey, JSON.stringify(data));
        } catch (error) {
          console.error('Unable to update a saved library while deleting a generated video:', error);
          succeeded = false;
        }
      });

      return succeeded;
    },
    removeAllGeneratedFromAllUsers: function () {
      var keys = [];
      var succeeded = true;
      for (var i = 0; i < localStorage.length; i++) {
        var storageKey = localStorage.key(i);
        if (storageKey && storageKey.indexOf(PREFIX) === 0) keys.push(storageKey);
      }

      keys.forEach(function (storageKey) {
        var data;
        try {
          data = JSON.parse(localStorage.getItem(storageKey) || 'null');
        } catch (error) {
          console.error('Unable to read a saved library while removing generated videos:', error);
          succeeded = false;
          return;
        }
        if (!data || !Array.isArray(data.saved)) return;

        var saved = data.saved.filter(function (item) {
          return !item || typeof item.id !== 'string' || item.id.indexOf('generated-') !== 0;
        });
        var progress = data.progress && typeof data.progress === 'object' ? data.progress : {};
        var progressIds = Object.keys(progress).filter(function (id) {
          return id.indexOf('generated-') === 0;
        });
        if (saved.length === data.saved.length && progressIds.length === 0) return;

        data.saved = saved;
        progressIds.forEach(function (id) { delete progress[id]; });
        data.progress = progress;

        try {
          localStorage.setItem(storageKey, JSON.stringify(data));
        } catch (error) {
          console.error('Unable to update a saved library while removing generated videos:', error);
          succeeded = false;
        }
      });

      return succeeded;
    },
    progress: function (uid, id) {
      var p = load(uid).progress[id];
      return p ? p.pct : 0;
    },
    setProgress: function (uid, id, pct) {
      if (!isFinite(pct)) return;
      var d = load(uid);
      var prev = d.progress[id] ? d.progress[id].pct : 0;
      pct = Math.max(0, Math.min(100, Math.round(pct)));
      if (prev >= 95 && pct < 95) return;          // a finished lesson stays finished
      d.progress[id] = { pct: pct, updatedAt: Date.now() };
      save(uid, d);
    },
    status: statusOf
  };
})();
