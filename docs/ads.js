/* Google AdSense, placed where Finviz places its ads.
   Fill in PUB (ca-pub-...) once AdSense approves the site, and the slot ids of the ad units made in AdSense.
   The AdSense script itself sits in each page's head (build_shell.ADS_HEAD). Until a slot id is set its box stays collapsed, so no empty boxes show. */
(function(){
  var PUB = "ca-pub-6607259439200306";
  var SLOTS = {                       // ad unit ids from AdSense > Ads > By ad unit (display ads)
    leader: "",                       // 728x90, top of the page
    rect: "",                         // 300x250, right column
    wide: ""                          // 970x250, bottom of the quote page
  };
  window.KS_ADS = !!(PUB && SLOTS.rect);
  if (!PUB) return;
  try { if (localStorage.getItem("ks_internal") === "1") return; } catch(e){}   // no ads on our own visits
  try { var ku = JSON.parse(localStorage.getItem("ks_user") || "null"); if (ku && ku.plan === "elite"){ window.KS_ADS = false; return; } } catch(e){}   // Elite is ad free
  if (!document.querySelector('script[src*="adsbygoogle.js"]')){
    var s = document.createElement("script");
    s.async = true; s.crossOrigin = "anonymous";
    s.src = "https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=" + PUB;
    document.head.appendChild(s);
  }
  function fill(){
    [].forEach.call(document.querySelectorAll(".ad[data-ad]"), function(box){
      var kind = box.getAttribute("data-ad"), slot = SLOTS[kind];
      if (!slot || box.getAttribute("data-done")) return;
      box.setAttribute("data-done", "1"); box.hidden = false;
      var size = {leader: [728, 90], rect: [300, 250], wide: [970, 250]}[kind];
      box.innerHTML = '<ins class="adsbygoogle" style="display:inline-block;width:' + size[0] + 'px;height:' + size[1] + 'px" data-ad-client="' + PUB + '" data-ad-slot="' + slot + '"></ins>';
      (window.adsbygoogle = window.adsbygoogle || []).push({});
    });
  }
  window.KS_ADFILL = fill;
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", fill); else fill();
})();
