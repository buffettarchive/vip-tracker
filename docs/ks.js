/* Korean Stocks shared script: email alert dialog and language menu.
   Used by dashboard.html and guru.html; index.html carries the same code inline. */
(function(){
  /* Email alerts.
     Sign-ups go to the Kit form 10258300 (account koreanstocks), which sends one confirmation email.
     Filing alerts are not sent yet; the list is collected ahead of launch. */
  var ALERTS_ENDPOINT = "https://app.kit.com/forms/10258300/subscriptions";
  var PROMPT_KEY = "ks_alert_prompt";
  var PROMPT_DELAY_MS = 6000;
  var PROMPT_QUIET_DAYS = 30;

  var modal = document.getElementById("alerts-modal");
  var dlg = document.getElementById("dlg");
  var form = document.getElementById("alerts-form");
  var msg = document.getElementById("alerts-msg");
  var emailInput = document.getElementById("alert-email");
  var lastFocus = null;
  var KO = document.documentElement.lang === "ko";
  function T(en, ko){ return KO ? ko : en; }

  function remember(){ try { localStorage.setItem(PROMPT_KEY, String(Date.now())); } catch(_){} }
  function openAlerts(){
    lastFocus = document.activeElement;
    dlg.classList.remove("sent"); msg.textContent = "";
    modal.classList.add("open"); modal.setAttribute("aria-hidden", "false");
    document.body.style.overflow = "hidden";
    setTimeout(function(){ emailInput.focus(); }, 30);
    remember();
  }
  function closeAlerts(){
    modal.classList.remove("open"); modal.setAttribute("aria-hidden", "true");
    document.body.style.overflow = "";
    if (lastFocus && lastFocus.focus) lastFocus.focus();
  }
  document.querySelectorAll("[data-open-alerts]").forEach(function(b){ b.addEventListener("click", openAlerts); });
  document.querySelectorAll("[data-close-alerts]").forEach(function(b){ b.addEventListener("click", closeAlerts); });
  modal.addEventListener("click", function(e){ if (e.target === modal) closeAlerts(); });
  document.addEventListener("keydown", function(e){ if (e.key === "Escape" && modal.classList.contains("open")) closeAlerts(); });

  // First visit: invite the reader to subscribe once, then stay quiet for a month
  (function(){
    var last = 0; try { last = +localStorage.getItem(PROMPT_KEY) || 0; } catch(_){}
    if (Date.now() - last > PROMPT_QUIET_DAYS * 864e5) setTimeout(function(){ if (!modal.classList.contains("open")) openAlerts(); }, PROMPT_DELAY_MS);
  })();

  form.addEventListener("submit", function(e){
    e.preventDefault();
    var email = emailInput.value.trim();
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) { msg.textContent = T("Please enter a valid email address.", "올바른 이메일 주소를 입력해 주세요."); emailInput.focus(); return; }
    if (!ALERTS_ENDPOINT) { msg.textContent = T("Email alerts are being set up. Please try again soon.", "이메일 알림을 준비하고 있습니다. 잠시 후 다시 시도해 주세요."); return; }
    var body = new URLSearchParams(); body.append("email_address", email);
    msg.textContent = T("Sending", "보내는 중");
    fetch(ALERTS_ENDPOINT, { method: "POST", mode: "no-cors", body: body }).then(function(){
      document.getElementById("done-email").textContent = email;
      dlg.classList.add("sent");
      if (window.gtag) gtag("event", "alerts_subscribe");
    }).catch(function(){ msg.textContent = T("Something went wrong. Please try again.", "오류가 발생했습니다. 다시 시도해 주세요."); });
  });

  // Language menu
  var lang = document.getElementById("lang");
  var lbtn = lang.querySelector("button");
  var setOpen = function(open){ lang.classList.toggle("open", open); lbtn.setAttribute("aria-expanded", open ? "true" : "false"); };
  lbtn.addEventListener("click", function(e){ e.stopPropagation(); setOpen(!lang.classList.contains("open")); });
  document.addEventListener("click", function(e){ if (!lang.contains(e.target)) setOpen(false); });
  document.addEventListener("keydown", function(e){ if (e.key === "Escape") setOpen(false); });
  document.querySelectorAll("[data-lang]").forEach(function(a){
    a.addEventListener("click", function(){ try { localStorage.setItem("ba_lang_pref", a.getAttribute("data-lang")); } catch(_){} });
  });
})();
