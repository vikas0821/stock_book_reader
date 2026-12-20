/* Reading theme: colours, font, size, progress bar. Shared by the local pages and the login shell. */
(function () {
  var S = { theme: null, size: 1, font: "sans" };
  try { Object.assign(S, JSON.parse(localStorage.getItem("reader") || "{}")); } catch (e) {}
  if (!S.theme) S.theme = matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "paper";
  var root = document.documentElement;
  function apply() {
    root.dataset.theme = S.theme; root.dataset.font = S.font;
    root.style.setProperty("--scale", S.size);
    try { localStorage.setItem("reader", JSON.stringify(S)); } catch (e) {}
    var m = document.querySelector('meta[name="theme-color"]');
    if (m) m.content = getComputedStyle(root).getPropertyValue("--bg").trim();
  }
  var css = [
    ':root{--ff:"Kohinoor Devanagari","Noto Sans Devanagari","Nirmala UI","Mangal",system-ui,-apple-system,"Segoe UI",sans-serif;}',
    ':root[data-font=serif]{--ff:"Noto Serif Devanagari","Sylfaen","Kohinoor Devanagari","Nirmala UI",Georgia,serif;}',
    ':root,:root[data-theme=paper]{--bg:#fbf8f1;--fg:#2b2723;--muted:#8a8072;--accent:#b4501e;--card:#f3eee3;--line:#e2dacb;--link:#1f5fa8;--shade:rgba(60,40,10,.08);color-scheme:light}',
    ':root[data-theme=sepia]{--bg:#f3e9d2;--fg:#4a3a2a;--muted:#8d7a5e;--accent:#9a4a1c;--card:#ebdfc2;--line:#d9c9a5;--link:#7a4a1a;--shade:rgba(80,50,10,.1);color-scheme:light}',
    ':root[data-theme=dark]{--bg:#15171c;--fg:#d5d2cb;--muted:#8b8a85;--accent:#e8a06a;--card:#1e2128;--line:#2e323b;--link:#7db3ee;--shade:rgba(255,255,255,.06);color-scheme:dark}',
    ':root[data-theme=dark] img{filter:brightness(.9)}',
    '#rd-prog{position:fixed;top:0;left:0;height:3px;width:0;background:var(--accent);z-index:60;transition:width .1s}',
    '#rd-btn{position:fixed;right:14px;bottom:16px;width:46px;height:46px;border-radius:50%;border:1px solid var(--line);background:var(--card);color:var(--fg);font:600 17px var(--ff);box-shadow:0 2px 10px rgba(0,0,0,.18);z-index:55;cursor:pointer;display:none}',
    '#rd-panel{position:fixed;right:14px;bottom:72px;width:250px;background:var(--card);color:var(--fg);border:1px solid var(--line);border-radius:14px;padding:12px 14px;box-shadow:0 6px 24px rgba(0,0,0,.25);z-index:55;display:none;font:15px var(--ff)}',
    '#rd-panel .row{display:flex;align-items:center;justify-content:space-between;margin:8px 0}',
    '#rd-panel button{font:inherit;color:inherit;background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:5px 12px;cursor:pointer}',
    '#rd-panel button.on{border-color:var(--accent);color:var(--accent);font-weight:700}',
    '#rd-panel .dot{width:30px;height:30px;border-radius:50%;padding:0;border:2px solid var(--line)}',
    '#rd-panel .dot.on{border-color:var(--accent)}',
    '.rd-fig{margin:.6em 0 1.4em;overflow-x:auto;border:1px solid var(--line);border-radius:10px;background:#fff}',
    '.rd-fig img{display:block;width:100%;max-width:none;border:0;border-radius:0;margin:0}',
    '.rd-fig.zoom img{width:220%}',
    '.rd-fig small{display:block;padding:4px 10px;background:var(--card);color:var(--muted);font-size:.75em;position:sticky;left:0}'
  ].join("\n");
  var st = document.createElement("style"); st.textContent = css; document.head.appendChild(st);
  apply();

  // Figure links open right under the paragraph (same window); tap the picture to zoom, tap the link again to close.
  window.readerSrc = window.readerSrc || function (p) { return Promise.resolve(p); };
  window.readerFigure = function (a) {
    var key = a.getAttribute("href");
    var host = a.closest("p,li,td,blockquote") || a.parentNode, last = host, hit = null;
    while (last.nextElementSibling && last.nextElementSibling.classList.contains("rd-fig")) {
      last = last.nextElementSibling; if (last.dataset.k === key) hit = last;
    }
    if (hit) { hit.remove(); return; }
    var fig = document.createElement("div"); fig.className = "rd-fig"; fig.dataset.k = key;
    fig.innerHTML = '<small>लोड हो रहा है… (picture पर tap = zoom)</small><img alt="">';
    last.after(fig);
    var img = fig.querySelector("img");
    window.readerSrc(key).then(function (u) { img.src = u; fig.querySelector("small").textContent = "picture पर tap = zoom, link पर दोबारा tap = बंद"; })
      .catch(function () { fig.querySelector("small").textContent = "picture नहीं खुल सकी"; });
    img.onclick = function () { fig.classList.toggle("zoom"); };
  };
  document.addEventListener("click", function (e) {
    if (window.readerShell) return;
    var a = e.target.closest && e.target.closest("a");
    if (!a || a.querySelector("img") || !/(^|\/)charts\/[^?#]+\.png/.test(a.getAttribute("href") || "")) return;
    e.preventDefault(); window.readerFigure(a);
  });

  function init() {
    var bar = document.createElement("div"); bar.id = "rd-prog"; document.body.appendChild(bar);
    var btn = document.createElement("button"); btn.id = "rd-btn"; btn.textContent = "Aa"; btn.setAttribute("aria-label", "Reading settings");
    var panel = document.createElement("div"); panel.id = "rd-panel";
    var themes = { paper: "#fbf8f1", sepia: "#f3e9d2", dark: "#15171c" };
    panel.innerHTML = '<div class="row"><button data-a="smaller">A−</button><span id="rd-pct"></span><button data-a="bigger">A+</button></div>' +
      '<div class="row">' + Object.keys(themes).map(function (t) { return '<button class="dot" data-t="' + t + '" style="background:' + themes[t] + '" aria-label="' + t + '"></button>'; }).join("") + '</div>' +
      '<div class="row"><button data-f="sans">सरल</button><button data-f="serif">Serif</button></div>';
    document.body.appendChild(btn); document.body.appendChild(panel);
    function sync() {
      panel.querySelector("#rd-pct").textContent = Math.round(S.size * 100) + "%";
      panel.querySelectorAll("[data-t]").forEach(function (b) { b.classList.toggle("on", b.dataset.t === S.theme); });
      panel.querySelectorAll("[data-f]").forEach(function (b) { b.classList.toggle("on", b.dataset.f === S.font); });
    }
    btn.onclick = function () { panel.style.display = panel.style.display === "block" ? "none" : "block"; sync(); };
    panel.addEventListener("click", function (e) {
      var b = e.target.closest("button"); if (!b) return;
      if (b.dataset.a === "bigger") S.size = Math.min(1.8, +(S.size + 0.1).toFixed(2));
      if (b.dataset.a === "smaller") S.size = Math.max(0.8, +(S.size - 0.1).toFixed(2));
      if (b.dataset.t) S.theme = b.dataset.t;
      if (b.dataset.f) S.font = b.dataset.f;
      apply(); sync();
    });
    function prog() {
      var h = document.documentElement.scrollHeight - innerHeight;
      bar.style.width = (h > 0 ? Math.min(100, scrollY / h * 100) : 0) + "%";
    }
    addEventListener("scroll", prog, { passive: true });
    addEventListener("resize", prog);
    window.readerShow = function (on) { btn.style.display = on ? "block" : "none"; if (!on) panel.style.display = "none"; prog(); };
    window.readerProg = prog;
    if (!document.getElementById("login")) window.readerShow(true);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
