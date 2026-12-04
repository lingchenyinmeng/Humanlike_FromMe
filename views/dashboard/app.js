/* 「我」的面板 */
(function () {
  "use strict";
  var PREFIX = "/page";
  var api = null;

  function $(id) { return document.getElementById(id); }
  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }

  async function call(path, params) {
    if (api && api.apiGet) return await api.apiGet(PREFIX + path, params || {});
    var qs = "";
    if (params) {
      var parts = [];
      for (var k in params) {
        if (params[k] === undefined || params[k] === null || params[k] === "") continue;
        parts.push(encodeURIComponent(k) + "=" + encodeURIComponent(params[k]));
      }
      if (parts.length) qs = "?" + parts.join("&");
    }
    var r = await fetch(PREFIX + path + qs);
    var d = await r.json();
    if (d && d.status === "ok") return d.data;
    throw new Error((d && d.message) || "请求失败");
  }

  function render(d) {
    var me = d.me || {};
    var st = d.stats || {};
    $("hint").textContent = (me.name || "还没有名字") +
      (me.version ? " · 第 " + me.version + " 版" : "") +
      " · " + (st.scanned_text || "");

    var rows = [];
    if (me.name) rows.push(["名字", me.name]);
    if (me.identity) rows.push(["我是谁", me.identity]);
    if (me.aliases && me.aliases.length) rows.push(["别人叫我", me.aliases.join("、")]);
    rows.push(["记忆", "记得 " + (st.atoms || 0) + " 段事 · 知道 " + (st.knowledge || 0) +
      " 条 · 有 " + (st.unknowns || 0) + " 件没弄明白 · 认得 " + (st.people || 0) + " 个人"]);
    rows.push(["学习", "学过 " + (st.learnings || 0) + " 条"]);
    rows.push(["工具", (st.tools || 0) + " 个"]);
    $("meBox").innerHTML = rows.map(function (r) {
      return '<div class="row"><div class="k">' + r[0] + '</div><div class="v">' + esc(r[1]) + '</div></div>';
    }).join("");

    var organs = d.organs || [];
    $("organBox").innerHTML = organs.map(function (o) {
      return '<div class="organ">' +
        '<div class="organ-top"><b>' + esc(o.name) + '</b>' +
        '<span class="tag">' + esc(o.role) + '</span></div>' +
        '<div class="organ-state">' + esc(o.state || "暂时感觉不到") + '</div>' +
        '</div>';
    }).join("");

    $("momentBox").textContent = d.moment || "（此刻没什么特别的）";
    $("growthBox").textContent = d.growth || "（最近没改过什么看法）";
    $("lexiconBox").textContent = d.lexicon || "（还没记下家里的叫法）";
    var al = d.alignment || [];
    $("alignBox").innerHTML = al.length
      ? "称呼对齐：" + al.map(function (a) {
          return esc(a.name) + " 叫「" + esc(a.used || "?") + "」" +
            (a.total ? "（" + Math.round((a.score || 0) * 100) + "%）" : "");
        }).join(" · ")
      : "";

    var extras = d.extras || [];
    $("extraBox").textContent = extras.length
      ? extras.join("、")
      : "（没有别的插件了）";

    $("textBox").textContent = d.text || "";
    $("footHint").textContent = "器官 " + organs.length + " 个 · 附属 " + extras.length + " 个";
  }

  async function load() {
    try {
      render(await call("/body"));
    } catch (e) {
      $("footHint").textContent = "加载失败：" + e.message;
    }
  }

  (function bind() {
    $("refreshBtn").addEventListener("click", load);
    var tries = 0;
    var t = setInterval(function () {
      if (window.AstrBotPluginPage) {
        api = window.AstrBotPluginPage;
        clearInterval(t);
        load();
      } else if (++tries > 40) {
        clearInterval(t);
        load();
      }
    }, 100);
  })();
})();
