/* koreanstocks heatmap: squarified treemap on canvas, sector > industry > stock, sized by market cap,
   colored by change. Drawing rules follow the finviz.com map (dark). */
(function(){
  var BG = "#22262f";
  // Legend colors of the finviz.com dark map: -3%, -2%, -1%, 0%, +1%, +2%, +3%
  var UP = [[0,[65,69,84]],[1,[53,118,78]],[2,[47,158,79]],[3,[48,204,90]]];
  var DN = [[0,[65,69,84]],[1,[139,68,78]],[2,[191,64,69]],[3,[246,53,56]]];
  function color(v, scale){
    if (v == null || isNaN(v)) return "rgb(65,69,84)";
    var s = v >= 0 ? UP : DN, a = Math.min(Math.abs(v) * 3 / (scale || 3), 3);
    for (var i = 1; i < s.length; i++){
      if (a <= s[i][0]){
        var p = s[i-1], q = s[i], f = (a - p[0]) / (q[0] - p[0]);
        return "rgb(" + [0,1,2].map(function(k){ return Math.round(p[1][k] + (q[1][k] - p[1][k]) * f); }).join(",") + ")";
      }
    }
    return "rgb(" + s[s.length-1][1].join(",") + ")";
  }

  // Squarified treemap (Bruls, Huizing, van Wijk)
  function squarify(items, x, y, w, h){
    var out = [], total = 0;
    items.forEach(function(it){ total += it.v; });
    if (!total || w <= 0 || h <= 0) return out;
    var scale = w * h / total, rest = items.map(function(it){ return {it: it, a: it.v * scale}; });
    function worst(row, side){
      var s = 0, mx = 0, mn = Infinity;
      row.forEach(function(r){ s += r.a; mx = Math.max(mx, r.a); mn = Math.min(mn, r.a); });
      return Math.max(side * side * mx / (s * s), s * s / (side * side * mn));
    }
    while (rest.length){
      var side = Math.min(w, h), row = [rest[0]], i = 1;
      while (i < rest.length && worst(row.concat([rest[i]]), side) <= worst(row, side)){ row.push(rest[i]); i++; }
      rest = rest.slice(i);
      var s = 0; row.forEach(function(r){ s += r.a; });
      if (w >= h){
        var cw = s / h, cy = y;
        row.forEach(function(r){ var rh = r.a / cw; out.push({it: r.it, x: x, y: cy, w: cw, h: rh}); cy += rh; });
        x += cw; w -= cw;
      } else {
        var rh2 = s / w, cx = x;
        row.forEach(function(r){ var rw = r.a / rh2; out.push({it: r.it, x: cx, y: y, w: rw, h: rh2}); cx += rw; });
        y += rh2; h -= rh2;
      }
    }
    return out;
  }

  function short(n){
    return String(n || "").replace(/\s+(Co\.?,?\s*Ltd\.?|Co\.?|Corp\.?|Corporation|Inc\.?|Ltd\.?|Limited|Company)$/i, "").trim();
  }

  // rows: [{t, name, sec, ind, mcap, chg, price}]
  function Heatmap(canvas, opts){
    this.c = canvas; this.o = opts || {}; this.tiles = []; this.rows = []; this.key = "chg";
    var self = this;
    this.tip = document.createElement("div"); this.tip.className = "hm-tip"; document.body.appendChild(this.tip);
    canvas.addEventListener("mousemove", function(e){ self.hover(e); });
    canvas.addEventListener("mouseleave", function(){ self.tip.style.display = "none"; self.hot = null; self.paint(); });
    canvas.addEventListener("click", function(e){ var t = self.at(e); if (!t) return; if (self.o.click) self.o.click(t.it.r); else location.href = FV.stock(t.it.t); });
  }
  Heatmap.prototype.set = function(rows, key, scale){ this.rows = rows; if (key) this.key = key; this.scale = scale || 3; this.layout(); this.paint(); };
  Heatmap.prototype.val = function(r){ return r[this.key]; };
  Heatmap.prototype.layout = function(){
    var W = this.c.clientWidth, H = this.c.clientHeight, LH = this.o.label || 14, IL = this.o.indLabel || 0, self = this;
    var sec = {};
    this.rows.forEach(function(r){
      if (!r.mcap) return;
      var s = sec[r.sec || "Other"] = sec[r.sec || "Other"] || {name: r.sec || "Other", v: 0, inds: {}};
      s.v += r.mcap;
      var d = s.inds[r.ind || "Other"] = s.inds[r.ind || "Other"] || {name: r.ind || "Other", v: 0, kids: []};
      d.v += r.mcap; d.kids.push({v: r.mcap, r: r});
    });
    var secs = Object.keys(sec).map(function(k){ return sec[k]; }).sort(function(a, b){ return b.v - a.v; });
    this.secs = []; this.tiles = []; this.inds = [];
    squarify(secs, 0, 0, W, H).forEach(function(S){
      var s = S.it, x = S.x + 1, y = S.y + 1, w = S.w - 2, h = S.h - 2;
      var lab = w > 30 && h > LH + 10;
      self.secs.push({name: s.name, x: x, y: y, w: w, h: h, lab: lab});
      var iy = lab ? y + LH : y, ih = lab ? h - LH : h;
      var inds = Object.keys(s.inds).map(function(k){ return s.inds[k]; }).sort(function(a, b){ return b.v - a.v; });
      squarify(inds, x, iy, w, ih).forEach(function(I){
        var d = I.it; d.kids.sort(function(a, b){ return b.v - a.v; });
        var il = IL && I.w > 40 && I.h > IL + 24;
        self.inds.push({name: d.name, x: I.x, y: I.y, w: I.w, h: I.h, kids: d.kids, lab: il});
        squarify(d.kids, I.x + .5, I.y + .5 + (il ? IL : 0), I.w - 1, I.h - 1 - (il ? IL : 0)).forEach(function(K){
          K.ind = d; K.sec = s.name; self.tiles.push(K);
        });
      });
    });
  };
  Heatmap.prototype.paint = function(){
    var c = this.c, dpr = window.devicePixelRatio || 1, W = c.clientWidth, H = c.clientHeight, LH = this.o.label || 14, IL = this.o.indLabel || 0, self = this, bg = this.o.bg || BG;
    if (c.width !== Math.round(W * dpr)){ c.width = Math.round(W * dpr); c.height = Math.round(H * dpr); }
    var g = c.getContext("2d"); g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.fillStyle = bg; g.fillRect(0, 0, W, H);
    var hot = this.hot;
    this.secs.forEach(function(s){
      g.fillStyle = self.o.secBg || "#353945"; g.fillRect(s.x, s.y, s.w, s.h);
      if (s.lab){
        g.fillStyle = "#f3f3f5"; g.font = "600 11px 'IBM Plex Sans', sans-serif"; g.textBaseline = "middle"; g.textAlign = "left";
        var t = s.name.toUpperCase();
        while (t.length > 1 && g.measureText(t).width > s.w - 6) t = t.slice(0, -1);
        g.fillText(t, s.x + 3, s.y + LH / 2 + 1);
      }
    });
    this.inds.forEach(function(d){
      g.fillStyle = bg; g.fillRect(d.x, d.y, d.w, d.h);
      if (d.lab){
        g.fillStyle = "#c3c6d0"; g.font = "500 9px 'IBM Plex Sans', sans-serif"; g.textBaseline = "middle"; g.textAlign = "left";
        var t = d.name.toUpperCase(); while (t.length > 1 && g.measureText(t).width > d.w - 6) t = t.slice(0, -1);
        g.fillText(t, d.x + 3, d.y + IL / 2 + 1);
      }
    });
    this.tiles.forEach(function(k){
      var r = k.it.r, x = k.x + .5, y = k.y + .5, w = k.w - 1, h = k.h - 1;
      if (w <= 0 || h <= 0) return;
      var v = self.val(r);
      g.fillStyle = color(v, self.scale); g.fillRect(x, y, w, h);
      if (w < 14 || h < 10) return;
      var name = FV.KO && r.ko ? r.ko : short(r.name), pc = v == null ? "" : (v > 0 ? "+" : "") + v.toFixed(2) + "%";
      var fs = Math.min(22, Math.max(7, Math.min(h * .3, w / Math.max(3, name.length) * 1.7)));
      g.textAlign = "center"; g.textBaseline = "middle"; g.fillStyle = "#fff";
      g.font = "600 " + fs + "px 'IBM Plex Sans', sans-serif";
      var t = name;
      while (t.length > 2 && g.measureText(t).width > w - 4) t = t.slice(0, -1);
      if (t !== name && t.length < 3) return;
      var two = h > fs * 2.3 && pc;
      g.fillText(t, x + w / 2, y + h / 2 - (two ? fs * .42 : 0));
      if (two){ g.font = "500 " + Math.max(7, fs * .62) + "px 'IBM Plex Sans', sans-serif"; g.fillText(pc, x + w / 2, y + h / 2 + fs * .58); }
    });
    if (hot && hot.ind){
      var d = this.inds.filter(function(i){ return i.kids === hot.ind.kids; })[0];
      if (d){ g.strokeStyle = "#ffd500"; g.lineWidth = 1.5; g.strokeRect(d.x + .75, d.y + .75, d.w - 1.5, d.h - 1.5); }
      g.strokeStyle = "#fff"; g.lineWidth = 1; g.strokeRect(hot.x + 1, hot.y + 1, hot.w - 2, hot.h - 2);
    }
  };
  Heatmap.prototype.at = function(e){
    var b = this.c.getBoundingClientRect(), x = e.clientX - b.left, y = e.clientY - b.top;
    for (var i = 0; i < this.tiles.length; i++){ var k = this.tiles[i]; if (x >= k.x && x < k.x + k.w && y >= k.y && y < k.y + k.h) return k; }
    return null;
  };
  Heatmap.prototype.hover = function(e){
    var k = this.at(e), tip = this.tip;
    if (k !== this.hot){ this.hot = k; this.paint(); }
    if (!k){ tip.style.display = "none"; this.c.style.cursor = "default"; return; }
    this.c.style.cursor = "pointer";
    var r = k.it.r, E = FV.esc, self = this;
    var rows = k.ind.kids.slice(0, 12).map(function(x){
      var q = x.r, v = self.val(q); return '<tr' + (q === r ? ' class="me"' : '') + '><td>' + E(FV.KO && q.ko ? q.ko : short(q.name)) + '</td><td class="r">' + FV.price(q.price) + '</td><td class="r ' + FV.cls(v) + '">' + FV.spct(v) + '</td></tr>';
    }).join("");
    tip.innerHTML = '<h4>' + E(k.sec.toUpperCase()) + ' - ' + E(k.ind.name.toUpperCase()) + '</h4>' +
      '<div class="big"><div>' + E(FV.KO && r.ko ? r.ko : short(r.name)) + '<small>' + r.t + ' ' + E(FV.KO ? short(r.name) : r.ko || "") + '</small></div><div class="cg" style="background:' + color(this.val(r), this.scale) + '">' + FV.spct(this.val(r)) + '</div></div>' +
      '<table>' + rows + '</table>';
    tip.style.display = "block";
    var tw = tip.offsetWidth, th = tip.offsetHeight, px = e.clientX + 16, py = e.clientY + 16;
    if (px + tw > window.innerWidth - 8) px = e.clientX - tw - 16;
    if (py + th > window.innerHeight - 8) py = Math.max(8, window.innerHeight - th - 8);
    tip.style.left = px + "px"; tip.style.top = py + "px";
  };

  window.FVMap = { Heatmap: Heatmap, color: color, short: short };
})();
