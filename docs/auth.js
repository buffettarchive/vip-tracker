/* koreanstocks sign in (Google) and Elite status, shown at the right of the header like finviz.com (Login, Sign up free) */
(function(){
  var C = window.KS_CFG || {}, KO = document.documentElement.lang === "ko";
  function T(en, ko){ return KO ? ko : en; }
  function get(k){ try { return JSON.parse(localStorage.getItem(k) || "null"); } catch(e){ return null; } }
  function set(k, v){ try { if (v == null) localStorage.removeItem(k); else localStorage.setItem(k, JSON.stringify(v)); } catch(e){} }
  function user(){ return get("ks_user"); }
  function token(){ return get("ks_token"); }
  function elite(){ var u = user(); return !!(u && u.plan === "elite"); }
  function api(path, opts){
    opts = opts || {}; opts.headers = opts.headers || {};
    var t = token(); if (t) opts.headers.Authorization = "Bearer " + t;
    if (opts.body && typeof opts.body !== "string"){ opts.headers["Content-Type"] = "application/json"; opts.body = JSON.stringify(opts.body); }
    return fetch(C.api + path, opts).then(function(r){ return r.json().then(function(j){ if (!r.ok) throw j; return j; }); });
  }
  var gsi = null;
  function loadGsi(){
    if (gsi) return gsi;
    gsi = new Promise(function(ok, no){ var s = document.createElement("script"); s.src = "https://accounts.google.com/gsi/client"; s.async = true; s.onload = ok; s.onerror = no; document.head.appendChild(s); });
    return gsi;
  }
  function modal(html){
    var m = document.getElementById("ks-auth-modal");
    if (!m){ m = document.createElement("div"); m.id = "ks-auth-modal"; m.className = "ks-modal"; document.body.appendChild(m);
      m.addEventListener("click", function(e){ if (e.target === m || e.target.closest("[data-close]")) m.hidden = true; }); }
    m.innerHTML = '<div class="ks-box"><button class="ks-x" type="button" data-close aria-label="Close">&times;</button>' + html + '</div>'; m.hidden = false; return m;
  }
  function login(next){
    if (!C.api || !C.google){
      modal('<h3>' + T("Accounts are opening soon", "계정 기능을 곧 엽니다") + '</h3><p>' + T("Sign in with Google and Elite subscriptions are being set up. Everything on the site stays free to use in the meantime.", "구글 로그인과 Elite 구독을 준비하고 있습니다. 그동안 사이트의 모든 기능은 무료로 쓸 수 있습니다.") + '</p>');
      return;
    }
    var m = modal('<h3>' + T("Sign in to koreanstocks", "koreanstocks 로그인") + '</h3><p>' + T("Use your Google account. We only receive your name and email.", "구글 계정으로 로그인합니다. 이름과 이메일만 받습니다.") + '</p><div id="ks-gbtn"></div><p class="ks-small">' + T("By signing in you agree to the ", "로그인하면 ") + '<a href="terms.html">' + T("Terms", "이용약관") + '</a>' + T(" and ", "과 ") + '<a href="privacy.html">' + T("Privacy Policy", "개인정보 처리방침") + '</a>' + T(".", "에 동의합니다.") + '</p>');
    loadGsi().then(function(){
      google.accounts.id.initialize({client_id: C.google, callback: function(resp){
        api("/auth/google", {method: "POST", body: {credential: resp.credential}}).then(function(j){
          set("ks_token", j.token); set("ks_user", j.user); m.hidden = true; render(); document.dispatchEvent(new CustomEvent("ks-auth", {detail: j.user}));
          if (next) location.href = next;
        }).catch(function(){ m.querySelector("p").textContent = T("Sign in failed. Please try again.", "로그인에 실패했습니다. 다시 시도해 주세요."); });
      }});
      google.accounts.id.renderButton(document.getElementById("ks-gbtn"), {theme: "filled_black", size: "large", text: "continue_with", shape: "pill", width: 280});
    }).catch(function(){ m.querySelector("p").textContent = T("Google sign in could not load.", "구글 로그인을 불러오지 못했습니다."); });
  }
  function logout(){ set("ks_token", null); set("ks_user", null); render(); document.dispatchEvent(new CustomEvent("ks-auth", {detail: null})); }
  function render(){
    var hc = document.querySelector(".fv-hc"); if (!hc) return;
    var box = document.getElementById("ks-acct");
    if (!box){ box = document.createElement("div"); box.id = "ks-acct"; box.className = "ks-acct"; var lang = hc.querySelector(".fv-lang"); hc.insertBefore(box, lang); }
    var u = user();
    if (!u){
      box.innerHTML = '<button type="button" class="ks-login">' + T("Login", "로그인") + '</button><button type="button" class="ks-signup">' + T("Sign up free", "무료 가입") + '</button>';
      box.querySelector(".ks-login").onclick = function(){ login(); };
      box.querySelector(".ks-signup").onclick = function(){ login(); };
    } else {
      box.innerHTML = (u.plan === "elite" ? '<span class="ks-elite">Elite</span>' : '<a class="ks-up" href="pricing.html">' + T("Upgrade", "업그레이드") + '</a>') +
        '<button type="button" class="ks-me" title="' + (u.email || "").replace(/"/g, "") + '">' + (u.picture ? '<img src="' + u.picture + '" alt="" referrerpolicy="no-referrer">' : (u.email || "?").charAt(0).toUpperCase()) + '</button>' +
        '<div class="ks-menu" hidden><p>' + (u.email || "") + '</p><a href="account.html">' + T("Account", "계정") + '</a><a href="pricing.html">' + T("Pricing", "요금제") + '</a><button type="button" class="ks-out">' + T("Log out", "로그아웃") + '</button></div>';
      var menu = box.querySelector(".ks-menu");
      box.querySelector(".ks-me").onclick = function(e){ e.stopPropagation(); menu.hidden = !menu.hidden; };
      document.addEventListener("click", function(){ menu.hidden = true; });
      box.querySelector(".ks-out").onclick = logout;
    }
  }
  window.KS_AUTH = {user: user, token: token, elite: elite, api: api, login: login, logout: logout};
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", render); else render();
  // refresh the plan once per page view (a renewal or cancellation shows without signing in again)
  if (token() && C.api) api("/me").then(function(j){ set("ks_user", j.user); render(); document.dispatchEvent(new CustomEvent("ks-auth", {detail: j.user})); }).catch(function(e){ if (e && e.error === "login required") logout(); });
})();
