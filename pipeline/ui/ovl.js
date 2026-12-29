/* ============================================================ on-video text layer
   Captions / cards / brand are drawn as DOM on top of the video, exactly where the
   renderer puts them (boxes come from /api/layout).  That makes playback a normal
   30 fps <video> with sound, and every text edit is instantly visible + directly
   editable / draggable on the picture itself.                                    */
const OV = {
  on: true, sel: null, cache: [], drag: null, pick: null, movie: null,
  movieState: "idle", prog: 0, url: null, fontsDone: false, hover: -1
};
const OV_ANIMS = ["pop", "fade", "slide", "none"];

function ovScale(){ const r = ovRect(); return r.w / (P?.w || 1080); }
function ovRect(){
  const v = $("#player"), im = $("#frame"), st = $("#stage");
  const el = (v && v.style.display !== "none") ? v : im;
  const sr = st.getBoundingClientRect(), r = el.getBoundingClientRect();
  const ar = (P?.w || 1080) / (P?.h || 1920);
  let w = r.width, h = w / ar;
  if(!w || !h){ w = sr.width; h = sr.height; }
  if(h > r.height){ h = r.height; w = h * ar; }
  return {x: r.left - sr.left + (r.width - w) / 2, y: r.top - sr.top + (r.height - h) / 2, w, h};
}
function ovLayoutBox(){
  const lay = $("#ovl"), inner = $("#ovltext"), r = ovRect();
  if(!lay || !inner) return 1;
  lay.style.left = r.x + "px"; lay.style.top = r.y + "px";
  lay.style.width = r.w + "px"; lay.style.height = r.h + "px";
  const k = r.w / (P?.w || 1080);
  inner.style.transform = `scale(${k})`;
  return k;
}
function ovFonts(){
  if(OV.fontsDone) return; OV.fontsDone = true;
  const f = P?.fonts || {};
  const face = (fam, file) => file ?
    `@font-face{font-family:'${fam}';src:url('/fonts/${file}');font-display:block}` : "";
  const css = face("ovDisplay", f.display || "Anton-Regular.ttf")
            + face("ovCond", f.cond || "BebasNeue-Regular.ttf")
            + face("ovScript", f.script || "Caveat-VF.ttf")
            + face("ovMono", f.mono || "SpaceMono-Regular.ttf");
  const s = document.createElement("style"); s.id = "ovfonts"; s.textContent = css;
  document.head.appendChild(s);
}
const ovFam = kind => kind === "script" ? "ovScript, cursive"
                     : kind === "mono" ? "ovMono, monospace" : "ovDisplay, Impact, sans-serif";
const rgb2css = c => `rgb(${c[0]},${c[1]},${c[2]})`;

/* ---- layout: one request per caption/card, cached by time range ---- */
async function ovLayout(t){
  for(const L of OV.cache){
    const a = L.screen, c = L.card;
    if(c && t >= c.t0 && t < c.t1) return L;
    if(a && t >= a.t0 && t < a.t1) return L;
    if(c && Math.abs(t - (c.t0 + c.t1) / 2) < 0.2) return L;
  }
  const L = await jpost("/api/layout", {t});
  const key = L.card ? "c" + L.card.idx : (L.screen ? "s" + L.screen.idx : "e" + Math.round(t));
  L._key = key;
  OV.cache = OV.cache.filter(x => x._key !== key && x.key !== key).slice(-40);
  OV.cache.push(L);
  return L;
}
function ovInvalidate(){
  // keep the rendered layout on screen (no flicker); refetch the current one in the background
  OV.stale = true;
}
async function ovRefetch(t){
  try{
    const L = await jpost("/api/layout", {t});
    L._key = L.card ? "c" + L.card.idx : (L.screen ? "s" + L.screen.idx : "e" + Math.round(t));
    OV.cache = OV.cache.filter(x => x._key !== L._key);
    OV.cache.push(L);
    if(OV.cache.length > 40) OV.cache = OV.cache.slice(-40);
    if(Math.abs(CUR - t) < 0.6) ovDraw(CUR);
  }catch(e){}
}

/* ---- draw ---- */
function ovDraw(t){
  const lay = $("#ovl"), inner = $("#ovltext");
  if(!lay || !inner) return;
  if(!OV.on){ lay.style.display = "none"; return; }
  lay.style.display = "";
  const k = ovLayoutBox();
  // cached layout first (keeps playback at 30 fps without network chatter)
  let L = OV.cache.find(x => (x.card && t >= x.card.t0 && t < x.card.t1) ||
                             (x.screen && t >= x.screen.t0 && t < x.screen.t1));
  if(!L){ ovLayout(t).then(() => ovDraw(CUR)); }
  else if(OV.stale){ OV.stale = false; ovRefetch(t); }
  const frag = [];
  if(L && L.screen) frag.push(ovCaptionHtml(L.screen, t));
  if(L && L.card) frag.push(ovCardHtml(L.card, t));
  if(L && L.brand && P?.brand?.handle) frag.push(ovBrandHtml(L.brand));
  OV.L = L || OV.L;
  const html = frag.join("");
  if(inner._html !== html && !OV.editing){ inner.innerHTML = html; inner._html = html; ovFit(); }
  ovAnimate(t);
  ovSelBox();
  ovGfx(t);
}

/* graphics (charts / arrows / ticker) are raster-only: show them while paused */
let OV_GFX_TIMER = null, OV_GFX_LAST = -1;
function ovGfxShow(on){
  const im = $("#ovlgfx");
  if(im) im.style.display = on ? "block" : "none";
}
function ovGfx(t){
  const im = $("#ovlgfx");
  if(!im || !OV.on) return;
  const playing = (typeof PLAY !== "undefined" && PLAY.on) || ovVideoOn();
  const hasG = !!(OV.L && OV.L.graphics && OV.L.graphics.some(g => g.on));
  if(playing || !hasG || Math.abs(t - OV_GFX_LAST) < 0.25){ if(playing) ovGfxShow(false); return; }
  clearTimeout(OV_GFX_TIMER);
  OV_GFX_TIMER = setTimeout(async () => {
    OV_GFX_LAST = t;
    try{
      const r = await fetch("/api/frame", {method:"POST", headers:{"Content-Type":"application/json"},
        body: JSON.stringify({t, width: Math.round(ovRect().w * (window.devicePixelRatio || 2)), graphics_only: true})});
      if(!r.ok) return;
      const blob = await r.blob();
      const old = im.src;
      im.src = URL.createObjectURL(blob);
      if(old && old.startsWith("blob:")) setTimeout(() => URL.revokeObjectURL(old), 1200);
      im.style.display = "block";
    }catch(e){}
  }, 120);
}
function ovBrandHtml(b){
  const pos = b.position || "tr";
  const x = pos.includes("r") ? "right:40px" : "left:40px";
  const y = pos.includes("t") ? "top:46px" : "bottom:46px";
  return `<div class="ovbrand" style="${x};${y};opacity:${b.opacity ?? .75}">${escapeHtml(b.text || "")}</div>`;
}
function ovCaptionHtml(sc, t){
  const liveSc = (P.screens || [])[sc.idx] || {};
  const anchor = liveSc.anchor || (sc.cfg && sc.cfg.anchor) || "center";
  const yy = {top: 12, upper: 24, center: 47, lower: 68, bottom: 86}[anchor] ?? 47;
  const animName = liveSc.anim || (sc.cfg && sc.cfg.anim) || "pop";
  let out = `<div class="ovblock" data-kind="screen" data-i="${sc.idx}" data-anim="${animName}">`
          + `<div class="ovscrim" style="background:radial-gradient(ellipse 78% 26% at 50% ${yy}%,` +
            `rgba(0,0,0,.62), rgba(0,0,0,.28) 55%, transparent 78%)"></div>`;
  for(const w of sc.words){
    const size = w.size, track = w.tracking;
    const cx = (w.x + w.adv / 2) * 1080, cy = w.y * 1920;
    out += `<span class="ow ${w.kind}" data-i="${w.i}" data-line="${w.line}"
        style="left:${cx.toFixed(1)}px;top:${cy.toFixed(1)}px;font-size:${size}px;` +
      `letter-spacing:${track.toFixed(2)}px;color:${rgb2css(w.color)};font-family:${ovFam(w.kind)};` +
      `--appear:${w.appear}" data-target="${(w.w * 1080).toFixed(1)}">${escapeHtml(w.text)}<i>${escapeHtml(w.suffix || "")}</i></span>`;
  }
  return out + `</div>`;
}
function ovCardHtml(card, t){
  const cd = card.cfg, lines = cd.lines || [];
  const scriptSet = new Set(cd.script || []);
  const emph = new Set(cd.emph || []);
  const kind = cd.kind || "red";
  const size = (lines.length <= 2 ? 250 : 210);
  let body = "";
  lines.forEach((ln, li) => {
    let row = "";
    ln.forEach(word => {
      const isS = scriptSet.has(word) || (" " + ln.join(" ")).includes(word) && scriptSet.has(ln.join(" ")) ||
                  (kind === "end" && li > 0);
      const txt = isS ? word.toLowerCase() : word;
      const cls = isS ? "cs" : (emph.has(word.toUpperCase()) || emph.has(word) ? "ce" : "cw");
      row += `<span class="${cls}" data-word="${escapeHtml(word)}" data-line="${li}">${escapeHtml(txt)}</span>`;
    });
    const bx = card.boxes && card.boxes[li] ? card.boxes[li].w * 1080 : 0;
    body += `<div class="cline" data-line="${li}" data-target="${bx.toFixed(1)}">${row}</div>`;
  });
  return `<div class="ovblock ovcard k-${kind}" data-kind="card" data-i="${card.idx}"
      style="--s:${size}px" data-t0="${card.t0}" data-t1="${card.t1}">
      ${cd.kick ? `<div class="ckick">${escapeHtml(cd.kick)}</div>` : ""}
      <div class="clines">${body}</div>
      ${cd.footer ? `<div class="cfoot">${escapeHtml(cd.footer)}</div>` : ""}
      ${kind === "end" && P?.brand?.cta ? `<div class="ccta">${escapeHtml(P.brand.cta)}</div>` : ""}
      <div class="cframe"></div></div>`;
}
/* make the DOM glyphs exactly as wide as the renderer measured them, so word
   positions / spacing / line breaks match the frame 1:1 */
function ovFit(){
  const inner = $("#ovltext");
  if(!inner) return;
  inner.querySelectorAll(".ow").forEach(el => {
    const track = parseFloat(getComputedStyle(el).letterSpacing) || 0;
    const target = parseFloat(el.dataset.target || "0");
    const w = el.offsetWidth - track;           // offsetWidth includes one trailing spacing
    el.dataset.sx = (target > 0 && w > 1) ? Math.max(0.35, Math.min(2.2, target / w)) : "1";
  });
  inner.querySelectorAll(".cline").forEach(el => {
    const target = parseFloat(el.dataset.target || "0");
    const w = el.offsetWidth;
    el.dataset.sx = (target > 0 && w > 1) ? Math.max(0.35, Math.min(2.2, target / w)) : "1";
  });
}

const easeOutBack = x => { const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); };
const easeOutCubic = x => 1 - Math.pow(1 - x, 3);

function ovAnimate(t){
  const inner = $("#ovltext");
  if(!inner) return;
  inner.querySelectorAll(".ow").forEach(el => {
    if(el.isContentEditable) return;
    const app = parseFloat(el.style.getPropertyValue("--appear")) || 0;
    const age = t - app;
    const blk = el.closest(".ovblock");
    let s = 1, al, dy = 0;
    if(age < -0.001){ el.style.opacity = 0; el.style.transform = "translate(-50%,-50%)"; return; }
    const A = (blk && blk.dataset.anim) || "pop";
    if(A === "pop"){ s = 0.86 + 0.14 * easeOutBack(Math.min(1, age / 0.17)); dy = -8 * Math.min(1, age / 0.9); }
    else if(A === "slide"){ s = 1; dy = 34 * (1 - easeOutCubic(Math.min(1, age / 0.28))); }
    else if(A === "fade"){ s = 1; }
    al = Math.min(1, age / (A === "fade" ? 0.22 : 0.07));
    el.style.opacity = Math.max(0, Math.min(1, al)).toFixed(3);
    const sx = parseFloat(el.dataset.sx || "1");
    el.style.transform = `translate(-50%,-50%) translateY(${dy.toFixed(2)}px) scale(${(sx * s).toFixed(3)},${s.toFixed(3)})`;
  });
  inner.querySelectorAll(".ovcard").forEach(el => {
    const t0 = parseFloat(el.dataset.t0), t1 = parseFloat(el.dataset.t1);
    const dur = Math.max(0.1, t1 - t0), prog = Math.min(1, Math.max(0, (t - t0) / dur));
    let a = prog < .10 ? prog / .10 : (prog > .92 ? (1 - prog) / .08 : 1);
    a = easeOutCubic(Math.max(0, Math.min(1, a)));
    el.style.opacity = a.toFixed(3);
    el.style.transform = `translateY(${(-40 * (1 - easeOutCubic(Math.min(1, prog / .18)))).toFixed(1)}px)`;
    el.querySelectorAll(".cline").forEach((ln, li) => {
      const lp = Math.min(1, Math.max(0, (prog - .04 - li * .07) / .12));
      ln.style.opacity = (0.25 + 0.75 * easeOutCubic(lp)).toFixed(3);
      const sx2 = parseFloat(ln.dataset.sx || "1");
      ln.style.transform = `translateY(${((1 - easeOutCubic(lp)) * 34).toFixed(1)}px) scaleX(${sx2.toFixed(3)})`;
    });
  });
}

/* ---- selection / on-video toolbar ---- */
function ovSelBox(){
  const box = $("#ovsel"), tb = $("#ovtool");
  if(!box) return;
  if(!OV.sel){ box.style.display = "none"; if(tb) tb.style.display = "none"; ovGfxShow(false); return; }
  const inner = $("#ovltext"), k = ovScale();
  let target = null;
  if(OV.sel.kind === "screen"){
    target = inner.querySelector(`.ovblock[data-kind="screen"][data-i="${OV.sel.i}"]`);
  } else {
    target = inner.querySelector(`.ovblock[data-kind="card"][data-i="${OV.sel.i}"]`);
  }
  if(!target){
    // the selected caption is not on screen right now (playhead moved): keep the toolbar,
    // docked at the top of the picture, so you can keep working on it
    box.style.display = "none";
    if(tb){
      ovToolBuild(tb);
      tb.style.display = "flex";
      tb.style.left = "8px"; tb.style.top = "8px";
    }
    return;
  }
  const st = $("#stage").getBoundingClientRect();
  // a screen block only has absolutely-positioned children -> union their boxes
  const kids = [...target.querySelectorAll(".ow")].map(e => e.getBoundingClientRect())
    .filter(r => r.width > 1 && r.height > 1);
  let br;
  if(kids.length){
    const L = Math.min(...kids.map(r => r.left)), T = Math.min(...kids.map(r => r.top));
    const R = Math.max(...kids.map(r => r.right)), B = Math.max(...kids.map(r => r.bottom));
    br = {left: L, top: T, width: R - L, height: B - T};
  } else br = target.getBoundingClientRect();
  const x = br.left - st.left - 8, y = br.top - st.top - 8;
  box.style.display = "block"; box.style.left = x + "px"; box.style.top = y + "px";
  box.style.width = (br.width + 16) + "px"; box.style.height = (br.height + 16) + "px";
  if(tb){
    ovToolBuild(tb);
    tb.style.display = "flex";
    const tw = tb.offsetWidth || 320;
    const rr = ovRect();
    const stw = $("#stage").getBoundingClientRect().width;
    const ty = Math.max(4, y - (tb.offsetHeight || 34) - 6);
    const cx = x + (box.offsetWidth || 0) / 2 - tw / 2;
    tb.style.left = Math.max(4, Math.min(stw - tw - 4, cx)) + "px";
    tb.style.top = ty + "px";
  }
}
/* rebuild the floating toolbar only when its content actually changed — otherwise the buttons
   would be recreated on every animation frame and clicks would never land */
function ovToolBuild(tb){
  const s = OV.sel; if(!s) return;
  let sig;
  if(s.kind === "screen"){
    const sc = (P.screens || [])[s.i] || {};
    sig = `s|${s.i}|${s.word}|${sc.anim || "pop"}|${!!sc.scale}`;
  } else sig = `c|${s.i}`;
  if(tb.dataset.sig === sig && tb.innerHTML) return;
  tb.dataset.sig = sig;
  tb.innerHTML = ovToolHtml();
  tb.querySelectorAll("[data-act]").forEach(b => b.onclick = e => {
    e.stopPropagation(); e.preventDefault(); ovAct(b.dataset.act);
  });
}
function ovToolHtml(){
  if(!OV.sel) return "";
  const s = OV.sel;
  if(s.kind === "screen"){
    const sc = P.screens[s.i] || {};
    const anim = sc.anim || "pop";
    return `
      <button data-act="text" title="Text badlo">text</button>
      <button data-act="smaller" title="Chhota">A-</button>
      <button data-act="bigger" title="Bada">A+</button>
      <button data-act="red" title="Lal highlight">red</button>
      <button data-act="script" title="Handwriting font">abc</button>
      <button data-act="up" title="Upar">↑</button>
      <button data-act="down" title="Neeche">↓</button>
      <button data-act="anim" title="Animation">anim:${anim}</button>
      <button data-act="earlier" title="0.1s pehle">-0.1s</button>
      <button data-act="later" title="0.1s baad">+0.1s</button>
      <button data-act="dupe" title="Copy">copy</button>
      <button data-act="del" class="warn" title="Delete">del</button>`;
  }
  return `
    <button data-act="text" title="Card text">text</button>
    <button data-act="kick" title="Kicker">kick</button>
    <button data-act="foot" title="Footer">foot</button>
    <button data-act="del" class="warn" title="Delete card">del</button>`;
}
function ovCommit(opt){
  ovInvalidate();
  touch(opt);
  render();
  ovDraw(CUR);
}
function ovAct(act){
  const s = OV.sel; if(!s) return;
  if(s.kind === "card"){
    const cd = P.cards[s.i];
    if(act === "del"){ pushUndo(); P.cards.splice(s.i, 1); OV.sel = null; ovCommit(); return; }
    if(act === "text"){
      const cur = (cd.lines || []).map(l => l.join(" ")).join("|");
      const v = prompt("Card lines (| se line break):", cur);
      if(v == null) return; pushUndo();
      cd.lines = v.split("|").map(l => l.toUpperCase().split(/\s+/).filter(Boolean));
      ovCommit(); return;
    }
    if(act === "kick" || act === "foot"){
      const key = act === "kick" ? "kick" : "footer";
      const v = prompt(key + " text:", cd[key] || "");
      if(v == null) return; pushUndo(); cd[key] = v.toUpperCase(); ovCommit(); return;
    }
    return;
  }
  if(act === "pickword" || act === "pickrow") return;
  const sc = P.screens[s.i]; if(!sc) return;
  const word = s.word;
  pushUndo();
  if(act === "text"){
    if(sc.w && P.words){
      const [a, b] = sc.w;
      const cur = P.words.slice(a, b + 1).map(w => w.text).join(" ");
      const v = prompt("Caption text (Har naya word word-timing pe pop karega):", cur);
      if(v == null){ UNDO.pop(); return; }
      const parts = v.trim().split(/\s+/).filter(Boolean);
      const n = b - a + 1;
      if(parts.length === n){ parts.forEach((p, i) => { P.words[a + i].text = p; }); }
      else {   // re-fit: spread the words over the same slot timing
        const t0 = P.words[a].s, t1 = P.words[b].e;
        const step = (t1 - t0) / Math.max(1, parts.length);
        const neu = parts.map((p, i) => ({ text: p, s: +(t0 + i * step).toFixed(3), e: +(t0 + (i + 1) * step - 0.01).toFixed(3) }));
        P.words.splice(a, n, ...neu);
        P.screens.forEach(o => {
          if(o === sc || !o.w) return;
          if(o.w[0] > b){ o.w = [o.w[0] + neu.length - n, o.w[1] + neu.length - n]; }
        });
        P.segments.forEach(sg => {});
        sc.w = [a, a + neu.length - 1];
        sc.lines = undefined; sc.emph = []; sc.script = []; sc.big = [];
      }
      ovCommit(); return;
    }
    const v = prompt("Caption text:", sc.text || "");
    if(v == null){ UNDO.pop(); return; }
    sc.text = v; sc.lines = undefined; ovCommit(); return;
  }
  const base = P.style?.caption_size || 196;
  if(act === "bigger" || act === "smaller"){
    const f = act === "bigger" ? 1.12 : 1 / 1.12;
    sc.scale = Math.max(0.4, Math.min(2.4, (sc.scale || 1) * f));
    if(!sc.w && !sc.text) sc.scale = 1;
    ovCommit(); return;
  }
  if(act === "red" && word != null){
    const arr = sc.emph || (sc.emph = []);
    const k = arr.indexOf(word);
    if(k >= 0) arr.splice(k, 1); else { arr.push(word); const o = sc.script || []; const j = o.indexOf(word); if(j >= 0) o.splice(j, 1); }
    ovCommit(); return;
  }
  if(act === "script" && word != null){
    const arr = sc.script || (sc.script = []);
    const k = arr.indexOf(word);
    if(k >= 0) arr.splice(k, 1); else { arr.push(word); const o = sc.emph || []; const j = o.indexOf(word); if(j >= 0) o.splice(j, 1); }
    ovCommit(); return;
  }
  if(act === "up" || act === "down"){
    const order = ["bottom", "lower", "center", "upper", "top"];
    let i = Math.max(0, order.indexOf(sc.anchor || "center"));
    i = act === "up" ? Math.min(order.length - 1, i + 1) : Math.max(0, i - 1);
    sc.anchor = order[i];
    sc.off = [0, 0];
    ovCommit(); return;
  }
  if(act === "anim"){
    const i = OV_ANIMS.indexOf(sc.anim || "pop");
    sc.anim = OV_ANIMS[(i + 1) % OV_ANIMS.length];
    ovCommit(); toast("animation: " + sc.anim); return;
  }
  if(act === "earlier" || act === "later"){
    sc.shift = +(((sc.shift || 0) + (act === "earlier" ? -0.1 : 0.1)).toFixed(3));
    ovCommit(); return;
  }
  if(act === "dupe"){
    const cp = JSON.parse(JSON.stringify(sc));
    cp.t0 = (cp.t0 || 0) + 0.6; cp.t1 = (cp.t1 || 2) + 0.6;
    P.screens.splice(s.i + 1, 0, cp);
    OV.sel = {kind: "screen", i: s.i + 1};
    ovCommit(); return;
  }
  if(act === "del"){
    P.screens.splice(s.i, 1); OV.sel = null; ovCommit(); return;
  }
}

/* ---- pointer interaction on the picture: select / drag / inline edit ---- */
function ovBindStage(){
  const lay = $("#ovl");
  if(!lay) return;
  lay.style.pointerEvents = "auto";
  lay.addEventListener("pointerdown", e => {
    const word = e.target.closest(".ow");
    const blk = e.target.closest(".ovblock");
    if(!blk || (blk.dataset.kind === "card" && !e.target.closest(".ovcard"))){ OV.sel = null; ovSelBox(); return; }
    // preventDefault() below kills the synthetic dblclick, so detect the second tap ourselves
    const now = performance.now();
    if(word){
      const wi = word.dataset.i;
      if(OV.lastWord === wi && now - (OV.lastWordT || 0) < 400){
        OV.lastWord = null; OV.lastWordT = 0;
        ovInlineEdit(word);
        e.preventDefault();
        return;
      }
      OV.lastWord = wi; OV.lastWordT = now;
    }
    const k = ovScale();
    const box = $("#ovsel");
    if(blk.dataset.kind === "screen"){
      const i = +blk.dataset.i;
      OV.sel = {kind: "screen", i, word: word ? +word.dataset.i : null, line: word ? +word.dataset.line : null};
      OV.drag = {kind: "screen", i, x0: e.clientX, y0: e.clientY, el: blk, k, moved: false,
                 off0: ((P.screens[i] || {}).off || [0, 0]).slice(),
                 bx: parseFloat(box.style.left) || 0, by: parseFloat(box.style.top) || 0};
    } else {
      const i = +blk.dataset.i;
      OV.sel = {kind: "card", i};
      OV.drag = {kind: "card", i, x0: e.clientX, y0: e.clientY, el: blk, k, moved: false,
                 off0: [0, 0], bx: 0, by: 0};
    }
    try{ lay.setPointerCapture(e.pointerId); }catch(_){}
    ovSelBox();
    e.preventDefault();
  });
  lay.addEventListener("pointermove", e => {
    const d = OV.drag;
    if(!d) return;
    const dx = e.clientX - d.x0, dy = e.clientY - d.y0;
    if(!d.moved && Math.abs(dx) + Math.abs(dy) < 4) return;
    d.moved = true; d.dx = dx; d.dy = dy;
    d.el.style.transform = `translate(${dx}px,${dy}px)`;
    const box = $("#ovsel"), tb = $("#ovtool");
    if(box){ box.style.left = (d.bx + dx) + "px"; box.style.top = (d.by + dy) + "px"; }
    if(tb){ tb.style.left = (parseFloat(tb.style.left) + (dx - (d._pdx || 0))) + "px";
            d._pdx = dx; }
  });
  lay.addEventListener("pointerup", e => {
    const d = OV.drag; OV.drag = null;
    try{ lay.releasePointerCapture(e.pointerId); }catch(_){}
    if(!d) return;
    if(!d.moved){ return; }
    if(d.kind === "screen"){
      const sc = P.screens[d.i];
      sc.off = [Math.round(d.off0[0] + (d.dx || 0) / d.k), Math.round(d.off0[1] + (d.dy || 0) / d.k)];
      ovCommit();
    } else { ovDraw(CUR); }
  });
}
function ovInlineEdit(el){
  if(!el || el.isContentEditable || OV.editing) return;      // one editor at a time
  const wi = +el.dataset.i;
  const cur = el.textContent.replace(/\s+$/, "");
  OV.editing = true;
  el.setAttribute("contenteditable", "true");
  el.style.pointerEvents = "auto";
  el.style.opacity = "1";
  el.focus();
  const rng = document.createRange(); rng.selectNodeContents(el);
  const sel = window.getSelection(); sel.removeAllRanges(); sel.addRange(rng);
  let finished = false;
  const done = ok => {
    if(finished) return;
    finished = true;
    OV.editing = false;
    el.removeAttribute("contenteditable");
    const val = el.textContent.trim();
    if(!ok || !val || val === cur){ el.textContent = cur; return; }
    pushUndo();
    const wi2 = P.words ? P.words.findIndex(w => Math.abs(w.s) >= 0 && w.i === wi) : -1;
    if(P.words && P.words[wi]) P.words[wi].text = val;
    ovCommit();
    toast("text updated");
  };
  el.addEventListener("blur", () => done(true), {once: true});
  el.addEventListener("keydown", ev => {
    if(ev.key === "Enter"){ ev.preventDefault(); el.blur(); }
    if(ev.key === "Escape"){ ev.preventDefault(); el.textContent = cur; el.blur(); }
  });
}

/* ---- smooth playback: cached movie + DOM text ---- */
async function ovMovie(){
  try{
    const st = await api("/api/play/movie");
    OV.movieState = st.state; OV.prog = st.progress || 0;
    if(st.state === "ready" && st.url){ OV.url = st.url; OV.dirty = false; }
    if(OV.dirty && st.state === "ready" && !ovVideoOn()) ovEnsureMovie();
    ovMovieBadge();
    return st;
  }catch(e){ return {state: "error", message: String(e.message)}; }
}

/* the picture changed -> the cached smooth copy is out of date; rebuild it quietly */
let OV_REBUILD = null;
function ovMarkDirty(){
  OV.dirty = true;
  clearTimeout(OV_REBUILD);
  OV_REBUILD = setTimeout(() => { ovEnsureMovie(); }, 2500);
}
function ovMovieBadge(){
  const b = $("#movbadge");
  if(!b) return;
  if(OV.movieState === "ready" && OV.url){
    b.style.display = "none";
  } else if(OV.movieState === "rendering" || OV.movieState === "queued"){
    b.style.display = "";
    b.textContent = `smooth + sound ban raha hai · ${Math.round((OV.prog || 0) * 100)}%`;
  } else if(OV.movieState === "error" && !ovVideoOn() && !(typeof PLAY !== "undefined" && PLAY.on)){
    b.style.display = "";
    b.textContent = "smooth preview fail — live chalu hai";
  } else b.style.display = "none";
}
async function playMovie(t){
  const v = $("#player");
  stopPlay();
  v.src = OV.url;
  v.style.display = "";
  $("#frame").style.display = "";
  $("#frame").style.opacity = "0";
  try{ v.currentTime = Math.max(0, Math.min(t, totalDur() - 0.05)); }catch(e){}
  v.muted = false; v.volume = 1;
  try{ await v.play(); }catch(e){}
  $("#playbtn").textContent = "❚❚";
  $("#playbtn").classList.add("on");
  $("#playbadge").style.display = "";
  $("#playbadge").textContent = "● playing · sound on";
  const lb = $("#liveback"); if(lb) lb.style.display = "";
  const tick = () => {
    if(v.style.display === "none") return;
    CUR = v.currentTime || 0;
    const sEl = $("#scrub"); if(sEl) sEl.value = CUR;
    $("#tcur").textContent = f2(CUR);
    const ph = $("#ph"); if(ph) ph.style.left = (pps() * CUR) + "px";
    ovDraw(CUR);
    if(!v.paused && !v.ended) requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
  v.onended = () => { $("#playbtn").textContent = "▶"; };
  v.onplay = () => { $("#playbtn").textContent = "❚❚"; requestAnimationFrame(tick); };
  v.onpause = () => {
    $("#playbtn").textContent = "▶";
    if(OV.pendingMovie){ OV.url = OV.pendingMovie; OV.pendingMovie = null; toast("naya version ready — agli play par dikhega"); }
  };
}
function ovVideoOn(){ const v = $("#player"); return v && v.style.display !== "none" && !!v.src; }
function ovStopVideo(){
  const v = $("#player");
  try{ v.pause && v.pause(); }catch(e){}
  v.style.display = "none";
  try{ v.removeAttribute("src"); v.load && v.load(); }catch(e){}
  $("#frame").style.opacity = "1";
  const lb = $("#liveback"); if(lb) lb.style.display = "none";
  $("#playbadge").style.display = "none";
  $("#playbtn").textContent = "▶";
  $("#playbtn").classList.remove("on");
}
async function ovPlayPause(){
  const v = $("#player");
  if(ovVideoOn() && v.src){
    v.paused ? v.play().catch(() => {}) : v.pause();
    return true;
  }
  return false;
}
function ovToggleMode(){
  OV.on = !OV.on;
  const b = $("#modebtn");
  if(b){ b.textContent = OV.on ? "⚡ text" : "👁 exact"; b.classList.toggle("on", OV.on); }
  $("#ovl").style.display = OV.on ? "" : "none";
  toast(OV.on ? "text layer ON — video par seedha edit karo" : "exact render look");
  refreshFrame();
}
async function ovEnsureMovie(){
  try{
    const st = await jpost("/api/play/movie", {width: 540});
    OV.movieState = st.state; OV.prog = st.progress || 0;
    if(st.state === "ready" && st.url){
      if(ovVideoOn()){ if(st.url !== OV.url) OV.pendingMovie = st.url; }
      else OV.url = st.url;
      OV.dirty = false;
    }
  }catch(e){}
  ovMovieBadge();
  if(OV.movieState !== "ready") setTimeout(ovPoll, 2500);
}
function ovPoll(){
  if(OV._polling) return;
  OV._polling = true;
  const again = async () => {
    const st = await ovMovie();
    if(st.state === "ready" || st.state === "error"){ OV._polling = false; return; }
    setTimeout(again, 2200);
  };
  setTimeout(again, 2200);
}
