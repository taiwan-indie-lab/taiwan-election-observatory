// 安裝成 App：Android / 電腦版 Chrome、Edge 用瀏覽器的安裝提示；iPhone / iPad 顯示「加入主畫面」步驟。
(() => {
  if ("serviceWorker" in navigator) {
    window.addEventListener("load", () => navigator.serviceWorker.register("sw.js").catch(() => {}));
  }
  const btn = document.getElementById("install-btn");
  const dlg = document.getElementById("install-help");
  if (!btn) return;
  const standalone = matchMedia("(display-mode: standalone)").matches || navigator.standalone;
  if (standalone) return; // 已經是 App
  const ios = /iphone|ipad|ipod/i.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  let deferred = null;
  window.addEventListener("beforeinstallprompt", e => { e.preventDefault(); deferred = e; btn.hidden = false; });
  window.addEventListener("appinstalled", () => { btn.hidden = true; deferred = null; });
  if (ios) btn.hidden = false;
  btn.onclick = async () => {
    if (deferred) { deferred.prompt(); await deferred.userChoice; deferred = null; btn.hidden = true; return; }
    if (dlg) dlg.showModal ? dlg.showModal() : dlg.setAttribute("open", "");
  };
  // 其他瀏覽器（例如 Firefox、Safari 電腦版）沒有安裝提示：按鈕仍顯示，點了看說明
  setTimeout(() => { if (!deferred && !ios) btn.hidden = false; }, 2500);
})();
