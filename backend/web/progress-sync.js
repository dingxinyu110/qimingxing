(function () {
  "use strict";
  const legacyKey = "xl_college_progress";
  let account = "";
  function key() { return account ? "xl_college_progress_" + account : "xl_college_progress_guest"; }
  function parse(raw) { try { const data = JSON.parse(raw || "{}"); return data && typeof data === "object" && !Array.isArray(data) ? data : {}; } catch (_) { return {}; } }
  function read() { return parse(localStorage.getItem(key())); }
  function write(records) { localStorage.setItem(key(), JSON.stringify(records)); window.dispatchEvent(new Event("xl-progress-updated")); }
  function setAccount(value) {
    account = value || "";
    if (account) {
      const current = parse(localStorage.getItem("xl_current"));
      const old = parse(localStorage.getItem(legacyKey));
      if (current.account === account && Object.keys(old).length && !localStorage.getItem(key())) write(old);
    }
  }
  async function sync() {
    const me = await fetch("/api/auth/me");
    if (!me.ok) { setAccount(""); return false; }
    const user = await me.json();
    setAccount(user.account);
    const response = await fetch("/api/profile");
    if (!response.ok) return false;
    const remote = (await response.json()).profile.progress || {};
    const local = read();
    const merged = {...local};
    for (const [id, record] of Object.entries(remote)) {
      if (!merged[id] || (record.updatedAt || 0) > (merged[id].updatedAt || 0)) merged[id] = record;
    }
    write(merged);
    await Promise.all(Object.entries(merged).filter(([id, record]) => !remote[id] || (record.updatedAt || 0) > (remote[id].updatedAt || 0)).map(([id, record]) => upload(id, record)));
    return true;
  }
  async function upload(id, record) {
    if (!account) return false;
    try {
      const response = await fetch("/api/profile/progress/" + encodeURIComponent(id), {
        method: "PUT", headers: {"Content-Type": "application/json"}, body: JSON.stringify(record)
      });
      return response.ok;
    } catch (_) { return false; }
  }
  function save(id, record) { const records = read(); records[id] = record; write(records); void upload(id, record); }
  setAccount(parse(localStorage.getItem("xl_current")).account || "");
  window.XLProgress = {read, save, sync, setAccount};
})();
