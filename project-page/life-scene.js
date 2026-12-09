/* Illustrated bee and Varroa life loop (createLifeScene), v3. Draft harness: drafts/life_v2.html. */
/*
 * createLifeScene(svg, T[, opts]) -> { update(p, brood) }
 *   p in [0,1): phase of one worker-bee life loop. brood: true = brood season, false = winter.
 *   opts.figure = true: one static, print-ready composition (viewBox 0 0 640 300); update() is a no-op.
 * T keys: devSpan, devSub, egg, larva, capped, adultSpan, dies, slip, breed, out, dose, harm, winter.
 * A T object without devSpan (the v1 key set) is treated as legacy: the built-in text of its language is used.
 *
 * Line styles (they also separate the paths in black-and-white print):
 *   bee's life  solid, filled arrowheads      mite's path  dashed, filled arrowheads
 *   dose        dotted, ends in a bar at the lid    harm   dash-dot, open arrowhead
 */
function createLifeScene(svg, T, opts){
  opts = opts || {};
  var FIG = !!opts.figure;
  var DEF = {
    en: {devSpan: 'Develops inside a cell, about 21 days', devSub: 'egg 3 d, larva 6 d, capped about 12 d',
         egg: 'Egg', larva: 'Larva', capped: 'Capped',
         adultSpan: 'Adult bee: works in the hive, then forages', dies: 'dies',
         slip: 'mite slips in before capping', breed: 'breeds inside',
         out: 'leaves with the new bee: 1 in, about 1.4 out', dose: 'a dose only reaches mites on bees',
         harm: 'shorter life', winter: 'Winter: no brood, every mite is on a bee'},
    zh: {devSpan: '在巢房里发育，约 21 天', devSub: '卵 3 天，幼虫 6 天，封盖约 12 天',
         egg: '卵', larva: '幼虫', capped: '封盖',
         adultSpan: '成蜂：先做内勤，再外出采集', dies: '死亡',
         slip: '螨在封盖前钻进去', breed: '在里面繁殖',
         out: '随新蜂出来：进 1 只，出约 1.4 只', dose: '药只打得到蜂身上的螨',
         harm: '寿命缩短', winter: '冬天：没有幼虫，螨全在蜂身上'}
  };
  T = T || {};
  var zh = false, k0, nT = 0;
  for (k0 in T){ nT++; if (/[㐀-鿿]/.test(String(T[k0]))) zh = true; }
  if (!nT && /^zh/i.test(document.documentElement.lang || '')) zh = true;
  var base = DEF[zh ? 'zh' : 'en'], legacy = T.devSpan == null, TX = {};
  for (k0 in base) TX[k0] = (!legacy && T[k0] != null) ? String(T[k0]) : base[k0];
  function L(k){ return TX[k] || ''; }

  var NS = 'http://www.w3.org/2000/svg';
  while (svg.firstChild) svg.removeChild(svg.firstChild);
  svg.setAttribute('viewBox', FIG ? '0 0 640 300' : '0 0 640 260');
  svg.setAttribute('role', 'img');
  var uid = 'ls' + Math.random().toString(36).slice(2, 8), nClip = 0;

  function E(tag, a, parent){
    var n = document.createElementNS(NS, tag);
    if (a) for (var k in a){
      var v = a[k]; if (v == null) continue;
      if (k === 'fill' || k === 'stroke') n.style[k] = v; else n.setAttribute(k, v);
    }
    (parent || root).appendChild(n);
    return n;
  }
  function A(n, k, v){ n.setAttribute(k, v); }

  /* ---------- math ---------- */
  function clamp(x, a, b){ a = a == null ? 0 : a; b = b == null ? 1 : b; return x < a ? a : x > b ? b : x; }
  function sm(a, b, x){ var t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); }
  function ease(t){ t = clamp(t); return t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; }
  function lerp(a, b, t){ return a + (b - a) * t; }
  function lp(P, Q, t){ return {x: lerp(P.x, Q.x, t), y: lerp(P.y, Q.y, t)}; }
  function bump(a, b, c, x){ return sm(a, b, x) * (1 - sm(b, c, x)); }
  function f(n){ return (+n).toFixed(2); }
  function hex(x, y, r){ var d = '';
    for (var k = 0; k < 6; k++){ var a = (-90 + 60 * k) * Math.PI / 180;
      d += (k ? 'L' : 'M') + f(x + r * Math.cos(a)) + ',' + f(y + r * Math.sin(a)); }
    return d + 'Z'; }
  function arcC(cx, cy, r, a0, a1){
    var p0 = a0 * Math.PI / 180, p1 = a1 * Math.PI / 180, big = Math.abs(a1 - a0) > 180 ? 1 : 0;
    return 'M' + f(cx + r * Math.cos(p0)) + ',' + f(cy + r * Math.sin(p0)) +
           'A' + r + ',' + r + ' 0 ' + big + ' 1 ' + f(cx + r * Math.cos(p1)) + ',' + f(cy + r * Math.sin(p1)); }
  function deg(a, b){ return Math.atan2(b.y - a.y, b.x - a.x) * 180 / Math.PI; }
  function withD(st, d, extra){ var o = {}, k; for (k in st) o[k] = st[k]; for (k in (extra || {})) o[k] = extra[k]; o.d = d; return o; }

  /* ---------- accessible name ---------- */
  var titleEl = document.createElementNS(NS, 'title'); titleEl.id = uid + 't'; svg.appendChild(titleEl);
  var descEl = document.createElementNS(NS, 'desc'); descEl.id = uid + 'd'; svg.appendChild(descEl);
  svg.setAttribute('aria-labelledby', uid + 't ' + uid + 'd');
  titleEl.textContent = L('devSpan') + ' (' + [L('egg'), L('larva'), L('capped')].join(' → ') + '). ' + L('adultSpan') + ', ' + L('dies') + '.';
  var descSummer = L('slip') + '; ' + L('breed') + '; ' + L('out') + '. ' + L('dose') + '. ' + L('harm') + '.';
  var descWinter = L('winter') + '. ' + L('dose') + '.';
  descEl.textContent = descSummer;
  var defs = document.createElementNS(NS, 'defs'); svg.appendChild(defs);
  var root = document.createElementNS(NS, 'g'); svg.appendChild(root);
  if (FIG) A(root, 'transform', 'translate(0,20)');

  /* ---------- geometry ----------
     Life ring: a stadium run clockwise, starting at the queen on the left bend. Top run y=88:
     the comb (four cells, one per stage), then the adult part; right bend: forager, then the bee dies.
     There is no return track: the dead bee does not become anything.
     Inside: a magnified cut-away of the capped cell (BC) and one hive bee (HB) that carries mites. */
  var XL = 100, XR = 540, RT = 88, RB = 226, CY = 157, RR = 69;
  var S1 = Math.PI / 2 * RR, TOP = XR - XL;
  function ringAt(s){
    var a;
    if (s < S1){ a = Math.PI + s / RR; return {x: XL + RR * Math.cos(a), y: CY + RR * Math.sin(a), d: a * 180 / Math.PI + 90}; }
    s -= S1; if (s < TOP) return {x: XL + s, y: RT, d: 0};
    s -= TOP; a = -Math.PI / 2 + s / RR; return {x: XR + RR * Math.cos(a), y: CY + RR * Math.sin(a), d: a * 180 / Math.PI + 90};
  }
  function sTop(x){ return S1 + (x - XL); }
  function sRight(degFromTop){ return S1 + TOP + RR * degFromTop * Math.PI / 180; }
  function ringD(s0, s1){ var d = '', n = Math.max(2, Math.ceil((s1 - s0) / 2));
    for (var i = 0; i <= n; i++){ var q = ringAt(s0 + (s1 - s0) * i / n); d += (i ? 'L' : 'M') + f(q.x) + ',' + f(q.y); }
    return d; }

  var HR = 14, CX = [128, 190, 252, 314];          // egg, larva, capped, emerging
  var cEgg = {x: CX[0], y: RT}, cLarva = {x: CX[1], y: RT}, cCap = {x: CX[2], y: RT}, cEm = {x: CX[3], y: RT};
  var sQ0 = 24, sEnd = sRight(150);
  var ST = [sQ0, sTop(CX[0]), sTop(CX[1]), sTop(CX[2]), sTop(CX[3]), sTop(440), sRight(88), sEnd];
  var MS = FIG ? 1.45 : 1;                           // mite scale
  /* cut-away cell, drawn in lens units (radius 30) and scaled by K about BC */
  var BC = {x: 252, y: 150}, K = 1.2, BR0 = 30, BR = BR0 * K, LIDX = BC.x + 16, LIDS = BC.x + 16 * K;
  function lens(q){ return {x: BC.x + (q.x - BC.x) * K, y: BC.y + (q.y - BC.y) * K}; }

  /* ---------- layers ---------- */
  var gPlate = E('g'), gBand = E('g'), gTrack = E('g'), gComb = E('g'), gCool = E('g', {opacity: 0}), gStage = E('g'),
      gConn = E('g'), gBubble = E('g'), gLanes = E('g'), gHarm = E('g'), gWave = E('g'), gStop = E('g'), gRingBees = E('g'),
      gHive = E('g'), gMites = E('g'), gCursor = E('g'), gBrDev = E('g'), gBrAd = E('g'), gLabels = E('g');

  /* hive interior plate */
  var dStadium = 'M' + (XL - RR) + ',' + CY + 'A' + RR + ',' + RR + ' 0 0 1 ' + XL + ',' + RT + 'L' + XR + ',' + RT +
                 'A' + RR + ',' + RR + ' 0 0 1 ' + XR + ',' + RB + 'L' + XL + ',' + RB +
                 'A' + RR + ',' + RR + ' 0 0 1 ' + (XL - RR) + ',' + CY + 'Z';
  E('path', {d: dStadium, fill: 'var(--paper-2)'}, gPlate);
  var plateCool = E('path', {d: dStadium, fill: 'var(--winter)', opacity: 0}, gPlate);

  /* ---------- comb: a wax band with four cells, one per stage; nothing else ---------- */
  E('rect', {x: CX[0], y: 79, width: CX[3] - CX[0], height: 18, fill: 'var(--wax)'}, gBand);
  E('path', {d: 'M' + CX[0] + ',79H' + CX[3] + 'M' + CX[0] + ',97H' + CX[3], fill: 'none', stroke: 'var(--wax-edge)', 'stroke-width': .9}, gBand);
  /* the boundary between the two phases: the new bee chews out of cell 4 here */
  var divider = E('path', {d: 'M' + cEm.x + ',40V108', fill: 'none', stroke: 'var(--ink-2)', 'stroke-width': 1.4}, gBand);

  /* ---------- track: the bee's life, solid with filled arrowheads ---------- */
  var trackCol = 'var(--ink-2)';
  var trackSt = {fill: 'none', stroke: trackCol, 'stroke-width': FIG ? 1.4 : 1.3, 'stroke-linejoin': 'round', opacity: FIG ? 1 : .55};
  E('path', withD(trackSt, ringD(sQ0, sEnd)), gTrack);
  function head(parent, x, y, dg, col, op){
    return E('path', {d: 'M-3.6,-3.4 L2.8,0 L-3.6,3.4 Z', fill: col, opacity: op,
                      transform: 'translate(' + f(x) + ',' + f(y) + ') rotate(' + f(dg) + ')'}, parent);
  }
  var hOp = FIG ? 1 : .7;
  [S1 * .62, sTop(159), sTop(221), sTop(283), sTop(384), sTop(494), sRight(42), sRight(126)]
    .forEach(function(s){ var r = ringAt(s); head(gTrack, r.x, r.y, r.d, trackCol, hOp); });
  (function(){ var e = ringAt(sEnd);   /* the track ends: a small cross */
    E('path', {d: 'M-4,-4L4,4M-4,4L4,-4', fill: 'none', stroke: trackCol, 'stroke-width': 1.6, 'stroke-linecap': 'round', opacity: hOp,
               transform: 'translate(' + f(e.x) + ',' + f(e.y) + ') rotate(' + f(e.d) + ')'}, gTrack); })();

  /* cells */
  function grub(parent, cx, cy, r, w, a0, a1){
    var g = E('g', {}, parent), d = arcC(cx, cy, r, a0, a1);
    E('path', {d: d, fill: 'none', stroke: 'var(--grub-edge)', 'stroke-width': w + 1.2, 'stroke-linecap': 'round'}, g);
    E('path', {d: d, fill: 'none', stroke: 'var(--grub)', 'stroke-width': w, 'stroke-linecap': 'round'}, g);
    var ticks = '';
    for (var i = 1; i < 6; i++){ var a = (a0 + (a1 - a0) * i / 6) * Math.PI / 180, c = Math.cos(a), s = Math.sin(a);
      ticks += 'M' + f(cx + (r - w * .42) * c) + ',' + f(cy + (r - w * .42) * s) + 'L' + f(cx + (r + w * .42) * c) + ',' + f(cy + (r + w * .42) * s); }
    E('path', {d: ticks, fill: 'none', stroke: 'var(--grub-edge)', 'stroke-width': .45, 'stroke-opacity': .7}, g);
    return g;
  }
  function lid(parent, x, y){
    E('path', {d: hex(x, y, HR - 2.4), fill: 'var(--lid)', stroke: 'var(--lid-edge)', 'stroke-width': .6}, parent);
    E('path', {d: hex(x - .9, y - 1.3, 5.6), fill: 'var(--paper)', 'fill-opacity': .32}, parent);
  }
  CX.forEach(function(x){
    E('path', {d: hex(x, RT, HR - .15), fill: 'var(--wax)', stroke: 'var(--wax-edge)', 'stroke-width': .9}, gComb);
    E('path', {d: hex(x, RT, HR - 2.4), fill: 'var(--cell-in)'}, gComb);
    E('path', {d: hex(x + .7, RT + 1.1, HR - 6), fill: 'var(--cell-deep)', 'fill-opacity': .6}, gComb);
    E('path', {d: hex(x, RT, HR - 2.4), fill: 'var(--cell-cool)'}, gCool);
  });
  E('ellipse', {cx: cEgg.x, cy: cEgg.y, rx: 1.9, ry: 4, transform: 'rotate(18 ' + f(cEgg.x) + ' ' + f(cEgg.y) + ')',
                fill: 'var(--grub)', stroke: 'var(--grub-edge)', 'stroke-width': .6}, gStage);
  var larvaStage = E('g', {}, gStage);
  grub(larvaStage, cLarva.x, cLarva.y, 5.1, 4.2, 35, 325);
  lid(gStage, cCap.x, cCap.y);
  /* cell 4: the lid is chewed open and the new bee climbs out, head and thorax above the rim */
  var emStage = E('g', {}, gStage);
  var holeD = '';
  for (var i = 0; i < 14; i++){ var ah = i / 14 * Math.PI * 2, rh = 8.6 + ((i % 2) ? .9 : -.5);
    holeD += (i ? 'L' : 'M') + f(cEm.x + rh * Math.cos(ah)) + ',' + f(cEm.y + rh * Math.sin(ah)); }
  E('path', {d: hex(cEm.x, cEm.y, HR - 2.4), fill: 'var(--lid)', stroke: 'var(--lid-edge)', 'stroke-width': .6}, emStage);
  E('path', {d: holeD + 'Z', fill: 'var(--cell-deep)', stroke: 'var(--lid-edge)', 'stroke-width': .5}, emStage);
  [[-10, 7], [10.5, 5]].forEach(function(q){
    E('path', {d: hex(cEm.x + q[0], cEm.y + q[1], 1.3), fill: 'var(--lid)', stroke: 'var(--lid-edge)', 'stroke-width': .3}, emStage); });

  /* ---------- bees ---------- */
  function makeBee(parent, o){
    o = o || {};
    var g = E('g', {}, parent), q = !!o.queen;
    var aCx = q ? -15 : -11, aRx = q ? 15.5 : 10.5, aRy = q ? 6 : 7, aRot = q ? 3 : 8;
    E('path', {d: 'M-2.2,4 L-5.2,8.8 L-7.6,11.4 M.8,4.6 L1.1,10 L0,12.6 M3.4,3.8 L6.4,8.6 L9,10.4', fill: 'none',
               stroke: 'var(--bee-dark)', 'stroke-width': 1.1, 'stroke-linecap': 'round', 'stroke-linejoin': 'round'}, g);
    if (o.pollen) [[-3, 11.5], [5.6, 10.6]].forEach(function(c){
      E('circle', {cx: c[0], cy: c[1], r: 2.8, fill: 'var(--honey)', stroke: 'var(--bee-line)', 'stroke-width': .6}, g); });
    var ab = E('g', {transform: 'rotate(' + aRot + ' ' + aCx + ' 1.5)'}, g);
    E('ellipse', {cx: aCx, cy: 1.5, rx: aRx, ry: aRy, fill: 'var(--honey)'}, ab);
    var cid = uid + 'b' + (nClip++);
    var cp = E('clipPath', {id: cid}, defs); E('ellipse', {cx: aCx, cy: 1.5, rx: aRx, ry: aRy}, cp);
    var sg = E('g', {'clip-path': 'url(#' + cid + ')'}, ab);
    for (var i = 0; i < 3; i++){ var sx = aCx + aRx * (0.42 - i * 0.4);
      E('path', {d: 'M' + f(sx) + ',-7 q-2.2,8.5 0,17', fill: 'none', stroke: 'var(--bee-dark)', 'stroke-width': q ? 2.8 : 2.5}, sg); }
    E('ellipse', {cx: aCx - aRx + 1.2, cy: 1.8, rx: 3.4, ry: 7, fill: 'var(--bee-dark)'}, sg);
    E('ellipse', {cx: aCx + 1.5, cy: -2.7, rx: aRx * .5, ry: 1.3, fill: 'var(--paper)', 'fill-opacity': .4}, sg);
    E('ellipse', {cx: aCx, cy: 1.5, rx: aRx, ry: aRy, fill: 'none', stroke: 'var(--bee-line)', 'stroke-width': .7}, ab);
    E('path', {d: 'M' + f(aCx - aRx + .6) + ',2.4 l-2.6,.9 l2.4,1z', fill: 'var(--bee-dark)'}, ab);
    E('ellipse', {cx: 1, cy: -.6, rx: 6, ry: 5.4, fill: 'var(--thorax)', stroke: 'var(--fuzz)', 'stroke-width': 1.7,
                  'stroke-dasharray': '0.4 1.1', 'stroke-linecap': 'round'}, g);
    E('ellipse', {cx: 1, cy: -.6, rx: 5.1, ry: 4.6, fill: 'none', stroke: 'var(--bee-line)', 'stroke-width': .5, 'stroke-opacity': .6}, g);
    E('ellipse', {cx: 8.8, cy: .9, rx: 3.8, ry: 4.4, fill: 'var(--bee-dark)'}, g);
    E('ellipse', {cx: 8.7, cy: -.1, rx: 1.7, ry: 2.9, fill: 'var(--eye)', stroke: 'var(--fuzz)', 'stroke-width': .3, 'stroke-opacity': .6}, g);
    E('circle', {cx: 8.2, cy: -1.3, r: .6, fill: 'var(--paper)', 'fill-opacity': .85}, g);
    var ant = E('g', {}, g);
    E('path', {d: 'M10.2,-2.6 Q11.4,-7 13.2,-8.6 L16.2,-7.8', fill: 'none', stroke: 'var(--bee-dark)', 'stroke-width': .9,
               'stroke-linecap': 'round', 'stroke-linejoin': 'round'}, ant);
    E('path', {d: 'M9.4,-3.2 Q9.6,-7.8 11.2,-9.6 L13.8,-10.2', fill: 'none', stroke: 'var(--bee-dark)', 'stroke-width': .8,
               'stroke-opacity': .6, 'stroke-linecap': 'round', 'stroke-linejoin': 'round'}, ant);
    var wg = E('g', {}, g);
    if (o.blur) [[-14, .22], [-24, .14]].forEach(function(b){   /* motion blur: fanned ghost wings */
      E('ellipse', {cx: -7.5, cy: -7, rx: 10, ry: 3.3, transform: 'rotate(' + b[0] + ' -1 -5)', fill: 'var(--wing)', 'fill-opacity': b[1] + .2,
                    stroke: 'var(--bee-line)', 'stroke-width': .4, 'stroke-opacity': b[1]}, wg); });
    E('ellipse', {cx: -7.5, cy: -7, rx: q ? 8.6 : 10, ry: 3.3, transform: 'rotate(-14 -7.5 -7)', fill: 'var(--wing)', 'fill-opacity': .62,
                  stroke: 'var(--bee-line)', 'stroke-width': .55, 'stroke-opacity': .75}, wg);
    E('path', {d: 'M-.5,-5.6 Q-7,-8.2 -14.5,-9.2 M-4,-6.4 L-8,-4.6', fill: 'none', stroke: 'var(--bee-line)', 'stroke-width': .4,
               'stroke-opacity': .45}, wg);
    E('ellipse', {cx: -5.6, cy: -3.6, rx: 6.4, ry: 2.3, transform: 'rotate(-5 -5.6 -3.6)', fill: 'var(--wing)', 'fill-opacity': .5,
                  stroke: 'var(--bee-line)', 'stroke-width': .45, 'stroke-opacity': .6}, wg);
    if (q) E('path', {d: 'M13,-5.2 L13.6,-10 L15.6,-7.4 L17.4,-11 L18.6,-7 L21,-9.2 L20.6,-4.4 Z', fill: 'var(--honey)',
                      stroke: 'var(--bee-line)', 'stroke-width': .7, 'stroke-linejoin': 'round', transform: 'rotate(90 17 -7)'}, g);
    return {g: g, wg: wg, ant: ant};
  }
  function beeTf(b){ return 'translate(' + f(b.x) + ',' + f(b.y) + ') rotate(' + f(b.r) + ') scale(' + f(b.sc * b.fl) + ',' + f(b.sc) + ')'; }
  function mapPt(b, lx, ly){ var X = lx * b.sc * b.fl, Y = ly * b.sc, a = b.r * Math.PI / 180;
    return {x: b.x + X * Math.cos(a) - Y * Math.sin(a), y: b.y + X * Math.sin(a) + Y * Math.cos(a)}; }

  /* the new bee in cell 4 (head up), clipped so its abdomen stays in the cell */
  var cpEm = E('clipPath', {id: uid + 'em'}, defs);
  E('rect', {x: cEm.x - 30, y: 20, width: 60, height: cEm.y - 20}, cpEm);   /* below the hole's centre the bee is still in the cell */
  var emWrap = E('g', {'clip-path': 'url(#' + uid + 'em)'}, emStage);
  var emB = makeBee(emWrap);
  var EM_UP = 70, EM_REST = 76;
  function emPose(yb){ return {x: cEm.x, y: yb, r: -90, sc: .88, fl: 1}; }

  /* ---------- cut-away of the capped cell: lying on its side, wax lid to the right ---------- */
  A(gBubble, 'transform', 'translate(' + BC.x + ',' + BC.y + ') scale(' + K + ') translate(' + (-BC.x) + ',' + (-BC.y) + ')');
  var connL = E('path', {d: '', fill: 'none', stroke: 'var(--rule-2)', 'stroke-width': .9}, gConn);
  function tangent(Pt, side){ var d = Math.hypot(Pt.x - BC.x, Pt.y - BC.y), b = Math.atan2(Pt.y - BC.y, Pt.x - BC.x),
      a = b + side * Math.acos(Math.min(1, BR / d)); return {x: BC.x + BR * Math.cos(a), y: BC.y + BR * Math.sin(a)}; }
  function setConn(ax){
    var cL = {x: ax - HR * Math.cos(Math.PI / 6), y: RT + HR / 2}, cR = {x: ax + HR * Math.cos(Math.PI / 6), y: RT + HR / 2};
    var tL = tangent(cL, 1), tR = tangent(cR, -1);
    if (tL.x > BC.x) tL = tangent(cL, -1); if (tR.x < BC.x) tR = tangent(cR, 1);
    A(connL, 'd', 'M' + f(cL.x) + ',' + f(cL.y) + 'L' + f(tL.x) + ',' + f(tL.y) + 'M' + f(cR.x) + ',' + f(cR.y) + 'L' + f(tR.x) + ',' + f(tR.y));
  }
  setConn(cCap.x);
  var cpB = E('clipPath', {id: uid + 'bc'}, defs); E('circle', {cx: BC.x, cy: BC.y, r: BR0 - .5}, cpB);
  var gB = E('g', {'clip-path': 'url(#' + uid + 'bc)'}, gBubble);
  E('circle', {cx: BC.x, cy: BC.y, r: BR0, fill: 'var(--paper)'}, gB);
  E('rect', {x: BC.x - BR0, y: BC.y - BR0, width: LIDX - (BC.x - BR0), height: 2 * BR0, fill: 'var(--wax)'}, gB);
  var dCell = 'M' + LIDX + ',' + (BC.y - 10) + ' L' + (BC.x - 20) + ',' + (BC.y - 10) + ' A10,10 0 0 0 ' + (BC.x - 20) + ',' + (BC.y + 10) +
              ' L' + LIDX + ',' + (BC.y + 10) + ' Z';
  E('path', {d: dCell, fill: 'var(--cell-in)', stroke: 'var(--wax-edge)', 'stroke-width': .8}, gB);
  E('path', {d: 'M' + LIDX + ',' + (BC.y - BR0) + ' L' + LIDX + ',' + (BC.y - 10) + ' M' + LIDX + ',' + (BC.y + 10) + ' L' + LIDX + ',' + (BC.y + BR0),
             fill: 'none', stroke: 'var(--wax-edge)', 'stroke-width': .9}, gB);
  var bCool = E('path', {d: dCell, fill: 'var(--cell-cool)', opacity: 0}, gB);
  var bJelly = E('ellipse', {cx: BC.x - 23, cy: BC.y, rx: 2.4, ry: 6.5, fill: 'var(--jelly)', stroke: 'var(--grub-edge)', 'stroke-width': .4, opacity: 0}, gB);
  var bEgg = E('ellipse', {cx: BC.x - 25, cy: BC.y, rx: 3.3, ry: 1.6, fill: 'var(--grub)', stroke: 'var(--grub-edge)', 'stroke-width': .55}, gB);
  var LV = {x: BC.x - 14, y: BC.y};
  var bLarva = E('g', {}, gB); grub(bLarva, LV.x, LV.y, 5.6, 4.6, 30, 330);
  function makePupa(parent){
    var g = E('g', {}, parent);
    E('ellipse', {cx: -9.5, cy: .5, rx: 10, ry: 5.8, fill: 'var(--grub)', stroke: 'var(--grub-edge)', 'stroke-width': .6}, g);
    var seg = ''; [-4.5, -8.5, -12.5, -16].forEach(function(sx){ seg += 'M' + sx + ',-4.6 q-1.6,5 0,10.2'; });
    E('path', {d: seg, fill: 'none', stroke: 'var(--grub-edge)', 'stroke-width': .45, 'stroke-opacity': .75}, g);
    E('ellipse', {cx: 1.6, cy: -.2, rx: 5, ry: 5, fill: 'var(--grub)', stroke: 'var(--grub-edge)', 'stroke-width': .6}, g);
    E('ellipse', {cx: 8.6, cy: .6, rx: 3.8, ry: 4.3, fill: 'var(--grub)', stroke: 'var(--grub-edge)', 'stroke-width': .6}, g);
    var eP = E('ellipse', {cx: 8.6, cy: -.3, rx: 1.7, ry: 2.8, fill: 'var(--eye-pink)', opacity: 0}, g);
    var eD = E('ellipse', {cx: 8.6, cy: -.3, rx: 1.7, ry: 2.8, fill: 'var(--eye)', opacity: 0}, g);
    E('path', {d: 'M-.5,4.2 Q4.5,6.6 9.6,4.6 M.8,5 Q4.2,8 8.2,6.8', fill: 'none', stroke: 'var(--grub-edge)', 'stroke-width': .5}, g);
    return {g: g, eP: eP, eD: eD};
  }
  var pupa = makePupa(gB);
  A(pupa.g, 'transform', 'translate(' + (BC.x + 1) + ',' + BC.y + ') scale(.9)');
  var bAdult = makeBee(gB); A(bAdult.g, 'opacity', 0);
  var bLid = E('ellipse', {cx: LIDX, cy: BC.y, rx: 2.5, ry: 9.8, fill: 'var(--lid)', stroke: 'var(--lid-edge)', 'stroke-width': .6}, gB);
  var bCrumbs = E('g', {opacity: 0}, gB);
  [[3, -6], [5, 4], [2.5, 8]].forEach(function(q){ E('path', {d: hex(LIDX + q[0], BC.y + q[1], 1.1), fill: 'var(--lid)', stroke: 'var(--lid-edge)', 'stroke-width': .3}, bCrumbs); });
  var EGG_P = [{x: BC.x - 23, y: BC.y - 4.4}, {x: BC.x - 23, y: BC.y + 3.4}, {x: BC.x - 9, y: BC.y + 7.6}];
  var mEggs = EGG_P.map(function(q){
    return E('ellipse', {cx: q.x, cy: q.y, rx: 1.7, ry: 1.15, fill: 'var(--grub)', stroke: 'var(--mite-dark)', 'stroke-width': .4, opacity: 0}, gB); });
  var bRim = E('circle', {cx: BC.x, cy: BC.y, r: BR0, fill: 'none', stroke: 'var(--rule-2)', 'stroke-width': 1.1}, gBubble);
  var M_IN = lens({x: BC.x - 6, y: BC.y - 6.8}), D_BORN = lens(EGG_P[2]);

  /* the dose stops here: a bar on the outside of the wax lid */
  var stopBar = E('path', {d: 'M' + f(LIDS + 4.5) + ',' + (BC.y - 13) + 'V' + (BC.y + 13), fill: 'none', stroke: 'var(--accent)',
                           'stroke-width': 2.6, 'stroke-linecap': 'butt'}, gStop);

  /* ring bees: queen (crown, long abdomen; no label), forager (pollen, blurred wings), dead bee */
  var queen = makeBee(gRingBees, {queen: true});
  var queenS = {x: XL - RR, y: CY + 8, r: -90, sc: .92, fl: 1};
  var fp = ringAt(ST[6]);
  var forager = makeBee(gRingBees, {pollen: true, blur: true});
  var foragerS = {x: fp.x + 1, y: fp.y - 2, r: -34, sc: .86, fl: 1};
  var dp0 = ringAt(sRight(165));
  var deadG = E('g', {opacity: .62}, gRingBees);
  var dead = makeBee(deadG);
  A(dead.g, 'transform', 'translate(' + f(dp0.x - 10) + ',' + f(dp0.y + 2) + ') rotate(8) scale(.8,-.8)');

  /* one hive bee inside the ring: it carries the mites */
  var HB = {x: 440, y: 172, r: 0, sc: .95, fl: 1};
  var hive = makeBee(gHive), hiveCur = {x: HB.x, y: HB.y, r: HB.r, sc: HB.sc, fl: HB.fl};
  A(hive.g, 'transform', beeTf(HB));
  function spot(b, k){ var P = [[-13, -4.4], [-4.5, -6.2], [-19.5, -.5]][k], q = mapPt(b, P[0], P[1]);
    q.rot = b.r + [96, 80, 112][k]; return q; }

  /* ---------- mite lanes (dashed): in at the open larva cell, out from the emerging cell ---------- */
  var laneSt = {fill: 'none', stroke: 'var(--mite)', 'stroke-width': FIG ? 1.35 : 1.15, 'stroke-dasharray': '4 2.6'};
  var IN_D = 'M422,190 C396,222 320,222 252,220 C178,218 172,160 186,106';
  var OUT_D = 'M326,84 C366,92 410,112 425,153';
  var laneIn = E('path', withD(laneSt, IN_D), gLanes), laneOut = E('path', withD(laneSt, OUT_D), gLanes);
  var lenIn = 0, lenOut = 0;
  function onPath(pth, len, t){
    if (!len) return {x: 0, y: 0, rot: 0};
    var l = clamp(t) * len, P = pth.getPointAtLength(l),
        a = pth.getPointAtLength(Math.min(l, len - 1.5)), b = pth.getPointAtLength(Math.min(l, len - 1.5) + 1.5);
    return {x: P.x, y: P.y, rot: deg(a, b) + 90};
  }
  try { lenIn = laneIn.getTotalLength(); lenOut = laneOut.getTotalLength(); } catch (e){}
  [[laneIn, lenIn, [.38, 1]], [laneOut, lenOut, [1]]].forEach(function(q){
    q[2].forEach(function(t){ var P = onPath(q[0], q[1], t); head(gLanes, P.x, P.y, P.rot - 90, 'var(--mite)', 1); });
  });

  /* harm: riding mites shorten the forager's life (dash-dot, open arrowhead) */
  var H0 = {x: 462, y: 182}, H1 = {x: 534, y: 196}, H2 = {x: foragerS.x - 20, y: foragerS.y + 18};
  E('path', {d: 'M' + f(H0.x) + ',' + f(H0.y) + 'Q' + f(H1.x) + ',' + f(H1.y) + ' ' + f(H2.x) + ',' + f(H2.y), fill: 'none',
             stroke: 'var(--muted)', 'stroke-width': 1.1, 'stroke-dasharray': '5 2 1.2 2', 'stroke-linecap': 'butt'}, gHarm);
  E('path', {d: 'M-5,-3.6 L1.4,0 L-5,3.6 Z', fill: 'var(--paper-2)', stroke: 'var(--muted)', 'stroke-width': 1.1, 'stroke-linejoin': 'round',
             transform: 'translate(' + f(H2.x) + ',' + f(H2.y) + ') rotate(' + f(deg(H1, H2)) + ')'}, gHarm);

  /* dose: a wave from the riding mites, masked so it never enters the comb or the sealed cell; it ends at the lid */
  var WC = spot(HB, 0), WMAX = Math.hypot(WC.x - LIDS, WC.y - BC.y);
  var mk = E('mask', {id: uid + 'm', maskUnits: 'userSpaceOnUse', x: 0, y: 0, width: 640, height: 260}, defs);
  E('path', {d: dStadium, fill: '#fff'}, mk);
  E('rect', {x: 0, y: 0, width: LIDS, height: 260, fill: '#000'}, mk);
  E('rect', {x: CX[0] - 16, y: 66, width: CX[3] - CX[0] + 32, height: 42, fill: '#000'}, mk);
  E('circle', {cx: BC.x, cy: BC.y, r: BR + 1.5, fill: '#000'}, mk);
  A(gWave, 'mask', 'url(#' + uid + 'm)');

  /* mites */
  function makeMite(parent){
    var g = E('g', {}, parent);
    var halo = E('circle', {r: 6.8 * MS, fill: 'none', stroke: 'var(--accent)', 'stroke-width': 1.4, opacity: 0}, g);
    var body = E('g', {}, g);
    var d = '';
    [1, -1].forEach(function(s){ [-12, -34, -58, -80].forEach(function(a){
      var t = a * Math.PI / 180, bx = s * 3 * Math.cos(t), by = 2.1 * Math.sin(t);
      var t2 = (a - 18) * Math.PI / 180, ex = bx + s * 2.5 * Math.cos(t2), ey = by + 2.5 * Math.sin(t2);
      d += 'M' + f(bx) + ',' + f(by) + 'L' + f(ex) + ',' + f(ey); }); });
    E('path', {d: d, fill: 'none', stroke: 'var(--mite-dark)', 'stroke-width': .85, 'stroke-linecap': 'round'}, body);
    var shell = E('ellipse', {rx: 3.3, ry: 2.35, fill: 'var(--mite)', stroke: 'var(--mite-dark)', 'stroke-width': .5}, body);
    E('ellipse', {cx: 0, cy: -.55, rx: 2.1, ry: 1.05, fill: 'var(--mite-soft)', 'fill-opacity': .5}, body);
    var pale = E('ellipse', {rx: 3.4, ry: 2.45, fill: 'var(--mite-soft)', opacity: 0}, body);
    return {g: g, body: body, halo: halo, pale: pale, shell: shell};
  }
  function setMite(m, x, y, rot, sc, dead, op, hl, pale){
    A(m.g, 'transform', 'translate(' + f(x) + ',' + f(y + 5 * dead) + ')');
    A(m.body, 'transform', 'rotate(' + f(rot + 150 * dead) + ') scale(' + f(sc * MS) + ')');
    A(m.g, 'opacity', f(clamp(op)));
    A(m.halo, 'opacity', f(clamp(hl)));
    A(m.pale, 'opacity', f(clamp(Math.max(pale, dead * .8))));
  }

  /* ---------- brackets: the two phases of a worker's life ---------- */
  var brSt = {fill: 'none', stroke: 'var(--ink-2)', 'stroke-width': 1.2, 'stroke-linecap': 'round', 'stroke-linejoin': 'round'};
  E('path', withD(brSt, 'M' + (CX[0] - 14) + ',56 V48 H' + (cEm.x - 4)), gBrDev);
  E('path', withD(brSt, 'M' + (cEm.x + 4) + ',48 H572 Q608,48 608,84'), gBrAd);

  /* ---------- labels ---------- */
  var FS = 12, LH = FS + 2;
  function measure(t){ try { return t.getComputedTextLength(); } catch (e){ return 0; } }
  function splitBest(t, txt){
    var cands = [], i;
    if (/\s/.test(txt.trim()) && !/[㐀-鿿]/.test(txt)){ var ws = txt.trim().split(/\s+/);
      for (i = 1; i < ws.length; i++) cands.push([ws.slice(0, i).join(' '), ws.slice(i).join(' ')]); }
    else { var ch = Array.from(txt); for (i = 1; i < ch.length; i++) cands.push([ch.slice(0, i).join(''), ch.slice(i).join('')]); }
    var best = null, bs = 1e9;
    cands.forEach(function(c){ c[1] = c[1].replace(/^\s+/, '');
      t.textContent = c[0]; var a = measure(t); t.textContent = c[1]; var b = measure(t);
      var s = Math.max(a, b) - (/[，,：:、；;]$/.test(c[0]) ? 30 : 0); if (s < bs){ bs = s; best = c; } });
    return best || [txt];
  }
  /* vpos: 'down' first line at y, 'up' last line at y, 'mid' centred on y */
  function label(txt, x, y, anchor, style, maxW, vpos){
    var t = E('text', {x: f(x), y: f(y), 'text-anchor': anchor}, gLabels);
    t.style.fontSize = FS + 'px'; t.style.fill = 'var(--ink)'; t.style.fontWeight = '600';
    t.style.stroke = 'var(--paper-2)'; t.style.strokeWidth = '3px'; t.style.strokeLinejoin = 'round'; t.style.paintOrder = 'stroke';
    for (var k in (style || {})) t.style[k] = style[k];
    t.textContent = txt;
    if (maxW && measure(t) > maxW){
      var lines = splitBest(t, txt);
      t.textContent = '';
      var y0 = vpos === 'up' ? y - LH * (lines.length - 1) : vpos === 'mid' ? y - LH * (lines.length - 1) / 2 : y;
      A(t, 'y', f(y0));
      lines.forEach(function(ln, i){ var s = E('tspan', {x: f(x), dy: i ? LH : 0}, t); s.textContent = ln; });
    }
    return t;
  }
  function nLines(t){ return Math.max(1, t.getElementsByTagName('tspan').length); }
  var stMite = {fill: 'var(--mite-ink)', fontWeight: '600'};
  var lb = {};
  var NOH = {stroke: 'none'}, STG = {fontWeight: '500', stroke: 'none'};   /* labels outside the plate need no halo */
  lb.devSub = label(L('devSub'), cEm.x - 8, 40, 'end', {fill: 'var(--muted)', fontWeight: '400', stroke: 'none'}, 290, 'up');
  var ySpan = 40 - LH * (nLines(lb.devSub) - 1) - (FS + 6);
  lb.devSpan = label(L('devSpan'), cEm.x - 8, ySpan, 'end', NOH, 290, 'up');
  lb.adultSpan = label(L('adultSpan'), 364, ySpan, 'start', NOH, 268, 'up');
  lb.egg = label(L('egg'), cEgg.x, 67, 'middle', STG);
  lb.larva = label(L('larva'), cLarva.x, 67, 'middle', STG);
  lb.capped = label(L('capped'), cCap.x, 67, 'middle', STG);
  lb.dies = label(L('dies'), dp0.x - 10, 250, 'middle', {fill: 'var(--muted)', fontWeight: '500', stroke: 'none'});
  lb.breed = label(L('breed'), BC.x, BC.y + BR + FS + 3, 'middle', stMite, 140, 'down');
  lb.slip = label(L('slip'), 168, 150, 'end', stMite, 118, 'mid');
  lb.out = label(L('out'), 432, 116, 'start', stMite, 160, 'down');
  lb.dose = label(L('dose'), LIDS + 10, BC.y - 4, 'start', {fill: 'var(--accent)', fontWeight: '600'}, 124, 'up');
  lb.harm = label(L('harm'), 530, 176, 'middle', {fill: 'var(--muted)', fontWeight: '500'});
  lb.winter = label(L('winter'), 232, 214, 'middle', {fill: 'var(--ink-2)', fontWeight: '600'}, 300, 'up');
  A(lb.winter, 'opacity', 0);

  /* ---------- figure mode: one static composition ---------- */
  if (FIG){
    A(lb.winter, 'display', 'none');
    A(bEgg, 'opacity', 0); A(bLarva, 'opacity', 0);
    A(pupa.eD, 'opacity', 1);                                   // dark-eyed pupa: close to emergence
    A(mEggs[0], 'opacity', 1); A(mEggs[1], 'opacity', 1);
    A(emB.g, 'transform', beeTf(emPose(EM_UP)));
    A(queen.g, 'transform', beeTf(queenS)); A(forager.g, 'transform', beeTf(foragerS));
    A(deadG, 'opacity', .7);
    /* dose: a short burst around the riding mite, a dotted line to the lid, and the stop bar */
    var doseSt = {fill: 'none', stroke: 'var(--accent)', 'stroke-width': 1.5, 'stroke-dasharray': '0.1 3', 'stroke-linecap': 'round'};
    [14, 18.5, 23].forEach(function(r){ E('path', withD(doseSt, arcC(WC.x, WC.y, r, 145, 250)), gWave); });
    E('path', withD(doseSt, 'M' + f(WC.x - 25) + ',' + f(WC.y + 1) + 'Q' + f((WC.x + LIDS) / 2) + ',' + f(BC.y + 6) + ' ' + f(LIDS + 9) + ',' + (BC.y + 2)), gStop);
    gWave.removeAttribute('mask');
    /* mites at their key places */
    var rid = spot(HB, 0);
    setMite(makeMite(gMites), rid.x, rid.y, rid.rot, 1, 0, 1, 1, 0);                       // on a bee, reached by the dose
    var pin = onPath(laneIn, lenIn, .8);
    setMite(makeMite(gMites), pin.x, pin.y, pin.rot, 1, 0, 1, 0, 0);                     // slipping in before capping
    setMite(makeMite(gMites), M_IN.x, M_IN.y, -10, .84, 0, 1, 0, 0);                     // mother inside
    setMite(makeMite(gMites), D_BORN.x, D_BORN.y, -10, .72, 0, 1, 0, .35);               // daughter inside
    var eb = emPose(EM_UP), mo = mapPt(eb, -6, 8.5), dau = onPath(laneOut, lenOut, .26);
    setMite(makeMite(gMites), mo.x, mo.y, 10, .85, 0, 1, 0, 0);                            // leaving on the new bee: mother
    var dm = makeMite(gMites); setMite(dm, dau.x, dau.y, dau.rot, 1, 0, .5, 0, 0);       // ... and, on average, 0.4 of a daughter
    A(dm.shell, 'stroke-dasharray', '1.2 .8'); A(dm.shell, 'stroke-width', .7);
    return { update: function(){} };
  }

  /* ---------- animated mode ---------- */
  var waves = [0, 1].map(function(i){ return E('circle', {cx: WC.x, cy: WC.y, r: 1, fill: 'none', stroke: 'var(--accent)',
    'stroke-width': i ? 1 : 1.7, opacity: 0}, gWave); });
  A(stopBar, 'opacity', 0);
  var mM = makeMite(gMites), mR = makeMite(gMites), mD = makeMite(gMites);
  var cHalo = E('circle', {r: 8, fill: 'none', stroke: 'var(--ink-2)', 'stroke-width': 1, 'stroke-opacity': .45}, gCursor);
  var bead = E('circle', {r: 3.3, fill: 'var(--ink-2)', stroke: 'var(--paper)', 'stroke-width': 1.2}, gCursor);
  var STOPP = [0, .07, .17, .30, .55, .64, .76, .88];
  function cursorS(p){
    if (p >= STOPP[7]) return ST[7];
    for (var j = 0; j < 7; j++) if (p < STOPP[j + 1]){
      var u = (p - STOPP[j]) / (STOPP[j + 1] - STOPP[j]);
      return lerp(ST[j], ST[j + 1], ease((u - .5) / .5));
    }
    return ST[7];
  }
  var stageLabels = [[lb.egg, 1], [lb.larva, 2], [lb.capped, 3]];
  var LENS_KF = [[0, CX[0]], [.09, CX[0]], [.12, CX[1]], [.285, CX[1]], [.315, CX[2]], [.54, CX[2]], [.575, CX[3]], [.88, CX[3]], [.95, CX[0]], [1.01, CX[0]]];
  var small = [lb.devSub, lb.breed, lb.out], isSmall = null, lastCheck = -1e9;

  var w = null, lastT = null, lastTarget = null;
  function now(){ return (window.performance && performance.now) ? performance.now() : Date.now(); }
  function arrival(q){ return .38 + .12 * clamp((Math.hypot(q.x - WC.x, q.y - WC.y) - 6) / (WMAX - 6)); }
  var arrLid = arrival({x: LIDS, y: BC.y});
  function lensAdult(p){ return {x: BC.x - 3 + 46 * ease((p - .575) / .09), y: BC.y, r: 0, sc: .78, fl: 1}; }
  function lensPt(b, lx, ly){ return lens(mapPt(b, lx, ly)); }
  function fadeLensEdge(q){ return 1 - sm(BC.x + 22, BC.x + 33, q.x); }

  function update(p, brood){
    p = +p || 0; p = ((p % 1) + 1) % 1;
    var t = now(), target = brood === false ? 1 : 0;
    if (w === null || lastT === null || t - lastT > 500) w = target;
    else { var kk = 1 - Math.exp(-(t - lastT) / 380); w += (target - w) * kk; if (Math.abs(w - target) < .002) w = target; }
    lastT = t;
    if (target !== lastTarget){ descEl.textContent = target ? descWinter : descSummer; lastTarget = target; }
    var S = 1 - w, sOut = 1 - sm(0, .5, w), wIn = sm(.5, 1, w);

    /* small render (page header): drop the secondary labels */
    if (t - lastCheck > 400){ lastCheck = t;
      var wd = 0; try { wd = svg.getBoundingClientRect().width; } catch (e){}
      var sm2 = wd > 0 && wd < 480;
      if (sm2 !== isSmall){ isSmall = sm2; small.forEach(function(n){ n.style.display = sm2 ? 'none' : ''; }); }
    }

    /* season */
    A(plateCool, 'opacity', f(w * .6));
    A(gCool, 'opacity', f(w * .75));
    A(bCool, 'opacity', f(w * .75));
    A(gStage, 'opacity', f(S));
    A(gLanes, 'opacity', f(.9 * sOut));
    A(lb.slip, 'opacity', f(sOut)); A(lb.out, 'opacity', f(sOut)); A(lb.breed, 'opacity', f(sOut));
    A(lb.winter, 'opacity', f(wIn));
    A(gBubble, 'opacity', f(1 - .8 * w));
    A(gBrDev, 'opacity', f(1 - .6 * w)); A(lb.devSpan, 'opacity', f(1 - .6 * w));
    A(divider, 'opacity', f(1 - .6 * w));

    /* cursor along the life ring */
    var s = cursorS(p), cp = ringAt(s), acts = [], amax = 0;
    for (var a = 0; a < 8; a++){ acts[a] = clamp(1 - Math.abs(s - ST[a]) / 36); amax = Math.max(amax, acts[a]); }
    A(bead, 'cx', f(cp.x)); A(bead, 'cy', f(cp.y)); A(cHalo, 'cx', f(cp.x)); A(cHalo, 'cy', f(cp.y));
    A(cHalo, 'r', f(5 + 11 * ease(amax)));
    A(gCursor, 'opacity', f(S * sm(0, .03, p) * (1 - sm(.9, .96, p))));
    stageLabels.forEach(function(q){ A(q[0], 'opacity', f((.55 + .45 * acts[q[1]]) * (1 - .55 * w))); });
    A(lb.devSub, 'opacity', f(1 - .6 * w));

    /* the lens is tied to the cell that matches what it shows: egg, larva, capped, then cell 4 once
       the bee has chewed out; it slides back to the egg cell for the next egg */
    var ax = CX[0], kf = LENS_KF, ki;
    for (ki = 0; ki < kf.length - 1; ki++) if (p < kf[ki + 1][0]){
      ax = lerp(kf[ki][1], kf[ki + 1][1], ease((p - kf[ki][0]) / (kf[ki + 1][0] - kf[ki][0]))); break; }
    setConn(ax);
    var moving = 0; for (ki = 0; ki < kf.length - 1; ki++) if (kf[ki][1] !== kf[ki + 1][1]) moving = Math.max(moving, bump(kf[ki][0], (kf[ki][0] + kf[ki + 1][0]) / 2, kf[ki + 1][0], p));
    A(gConn, 'opacity', f((1 - .8 * w) * (1 - .6 * moving)));

    /* comb */
    var br = 1 + .05 * Math.sin(t / 520);
    A(larvaStage, 'transform', 'translate(' + f(cLarva.x) + ',' + f(cLarva.y) + ') scale(' + f(br) + ') translate(' + f(-cLarva.x) + ',' + f(-cLarva.y) + ')');
    var push = ease(acts[4]);
    A(emB.g, 'transform', beeTf(emPose(lerp(EM_REST, EM_UP, push))));
    A(emB.ant, 'transform', 'rotate(' + f(6 * Math.sin(t / 260) * (.3 + acts[4])) + ' 10 -3)');

    /* cut-away cell timeline */
    A(bEgg, 'opacity', f(Math.max(1 - sm(.08, .11, p), sm(.93, .99, p)) * S));
    A(bJelly, 'opacity', f(.95 * sm(.10, .14, p) * (1 - sm(.27, .31, p)) * S));
    var lOp = sm(.09, .12, p) * (1 - sm(.32, .38, p)), lSc = .35 + .65 * sm(.10, .27, p);
    A(bLarva, 'opacity', f(lOp * S));
    A(bLarva, 'transform', 'translate(' + LV.x + ',' + LV.y + ') scale(' + f(lSc * (1 + .03 * Math.sin(t / 480))) + ') translate(' + (-LV.x) + ',' + (-LV.y) + ')');
    var lidS = sm(.285, .32, p), lidO = 1 - sm(.55, .585, p);
    A(bLid, 'transform', 'translate(' + LIDX + ',' + BC.y + ') scale(1,' + f(Math.max(lidS, .001)) + ') translate(' + (-LIDX) + ',' + (-BC.y) + ')');
    A(bLid, 'opacity', f(lidS > .01 ? lidO * S : 0));
    A(bCrumbs, 'opacity', f(bump(.55, .585, .66, p) * S));
    A(pupa.g, 'opacity', f(sm(.33, .39, p) * (1 - sm(.50, .56, p)) * S));
    A(pupa.eP, 'opacity', f(sm(.40, .45, p))); A(pupa.eD, 'opacity', f(sm(.45, .50, p)));
    var ad = lensAdult(p), adOp = sm(.50, .56, p) * (1 - sm(.63, .67, p));
    A(bAdult.g, 'opacity', f(adOp * S));
    A(bAdult.g, 'transform', 'translate(' + f(ad.x) + ',' + BC.y + ') scale(.78)');
    A(bAdult.ant, 'transform', 'rotate(' + f(5 * Math.sin(t / 200)) + ' 10 -3)');
    A(mEggs[0], 'opacity', f(sm(.36, .38, p) * (1 - sm(.50, .55, p)) * S));
    A(mEggs[1], 'opacity', f(sm(.39, .41, p) * (1 - sm(.50, .55, p)) * S));
    A(mEggs[2], 'opacity', f(sm(.42, .44, p) * (1 - sm(.445, .47, p)) * S));

    /* ring bees */
    var qa = acts[0];
    A(queen.g, 'transform', beeTf({x: queenS.x + qa * Math.sin(t / 300), y: queenS.y - 3 * ease(qa), r: queenS.r + 3 * Math.sin(t / 900), sc: queenS.sc, fl: 1}));
    A(queen.g, 'opacity', f(1 - .3 * w));
    A(queen.ant, 'transform', 'rotate(' + f(5 * Math.sin(t / 640)) + ' 10 -3)');
    var fa = acts[6], fly = S;
    A(forager.g, 'transform', beeTf({x: foragerS.x + fly * (2 + 2 * fa) * Math.sin(t / 900), y: foragerS.y + fly * (2.5 + 3 * fa) * Math.sin(t / 450),
                                     r: foragerS.r + 5 * fly * Math.sin(t / 900 + 1), sc: foragerS.sc, fl: 1}));
    A(forager.g, 'opacity', f(1 - .5 * w));
    var flap = .3 + .7 * Math.abs(Math.sin(t / 34));
    A(forager.wg, 'transform', 'translate(0,-4) scale(1,' + f(lerp(1, flap, fly)) + ') translate(0,4)');
    A(deadG, 'opacity', f(.5 + .3 * acts[7]));

    /* the hive bee */
    var ha = acts[5];
    hiveCur.x = HB.x + (.6 + ha) * Math.sin(t / 900); hiveCur.y = HB.y + .5 * Math.sin(t / 650);
    A(hive.g, 'transform', beeTf(hiveCur));
    A(hive.ant, 'transform', 'rotate(' + f(7 * Math.sin(t / 380)) + ' 10 -3)');
    A(hive.wg, 'transform', 'rotate(' + f(1.5 * Math.sin(t / 300)) + ' 0 -4)');
    var sp0 = spot(hiveCur, 0), sp1 = spot(hiveCur, 1), sp2 = spot(hiveCur, 2);

    /* dose wave: from the riding mites out to the lid, where it stops (bar flashes) */
    var e1 = clamp((p - .38) / .12), e2 = clamp((p - .40) / .12);
    A(waves[0], 'r', f(6 + (WMAX - 6) * e1)); A(waves[0], 'opacity', f(e1 > 0 && e1 < 1 ? .85 * (1 - .6 * e1) : 0));
    A(waves[1], 'r', f(6 + (WMAX - 6) * e2)); A(waves[1], 'opacity', f(e2 > 0 && e2 < 1 ? .55 * (1 - .6 * e2) : 0));
    A(stopBar, 'opacity', f(bump(arrLid - .012, arrLid + .004, arrLid + .05, p) * S));

    /* mother: rides the hive bee, slips into the open larva cell, breeds in the sealed cell,
       leaves on the new bee (cell 4) and walks back to the hive bee */
    var eb = emPose(lerp(EM_REST, EM_UP, push)), onEmM = mapPt(eb, -6, 8.5), onEmD = mapPt(eb, -14, 8.5);
    var mp, mrot = sp1.rot, msc = 1, mop = 1;
    if (p < .18){ mp = sp1; }
    else if (p < .19){ var s0 = onPath(laneIn, lenIn, 0); mp = lp(sp1, s0, ease((p - .18) / .01)); mrot = s0.rot; }
    else if (p < .27){ mp = onPath(laneIn, lenIn, ease((p - .19) / .08)); mrot = mp.rot; }
    else if (p < .295){ var u1 = (p - .27) / .025; mp = onPath(laneIn, lenIn, 1); mp = {x: mp.x, y: mp.y - 3 * u1}; mrot = 0; msc = 1 - .6 * u1; mop = 1 - u1; }
    else if (p < .555){ var wig = (p > .36 && p < .44) ? .5 * Math.sin(t / 120) : 0; mp = {x: M_IN.x + wig, y: M_IN.y}; mrot = -10; msc = .84; mop = sm(.295, .31, p); }
    else if (p < .575){ mp = lp(M_IN, lensPt(lensAdult(.575), -3, -6.5), ease((p - .555) / .02)); mrot = -10; msc = .84; }
    else if (p < .62){ mp = lensPt(ad, -3, -6.5); mrot = -10; msc = .84; mop = fadeLensEdge(mp); }
    else if (p < .64){ mp = onEmM; mrot = 10; mop = sm(.62, .635, p); }
    else if (p < .74){ mp = onPath(laneOut, lenOut, ease((p - .64) / .1)); mrot = mp.rot; }
    else if (p < .76){ var e0 = onPath(laneOut, lenOut, 1); mp = lp(e0, sp1, ease((p - .74) / .02)); mrot = sp1.rot; }
    else mp = sp1;
    var arrH = arrival(sp1);
    var dMw = sm(arrH + .01, arrH + .09, p) * (1 - sm(.86, .97, p)), hMw = bump(arrH - .006, arrH + .008, arrH + .05, p);
    setMite(mM, lerp(mp.x, sp1.x, w), lerp(mp.y, sp1.y, w), lerp(mrot, sp1.rot, w), lerp(msc, 1, w), w * dMw,
            lerp(mop, 1 - .85 * dMw, w), w * hMw, 0);

    /* rider: reached by the dose (its place is taken by the daughter at the end of the loop) */
    var arrR = arrival(sp0);
    var dRs = sm(arrR + .01, arrR + .09, p), opRs = (p < .6) ? 1 - sm(arrR + .03, arrR + .12, p) : 0;
    var dRw = sm(arrR + .01, arrR + .09, p) * (1 - sm(.86, .97, p)), opRw = 1 - .85 * dRw;
    var hR = bump(arrR - .006, arrR + .008, arrR + .05, p);
    setMite(mR, sp0.x, sp0.y, sp0.rot, 1, lerp(dRs, dRw, w), lerp(opRs, opRw, w), hR, 0);

    /* daughter: born in the sealed cell, leaves on the new bee (faint: on average 0.4 of a daughter), takes the rider's place */
    var dp, drot = -10, dsc = .72, dop = 1, dpale = 0;
    if (p < .44){ dp = D_BORN; dop = 0; }
    else if (p < .52){ var g1 = (p - .44) / .08; dp = D_BORN; dsc = .72 * (.5 + .5 * ease(g1)); dpale = 1 - ease(g1); dop = sm(.44, .46, p); }
    else if (p < .555){ dp = D_BORN; }
    else if (p < .575){ dp = lp(D_BORN, lensPt(lensAdult(.575), -11, -6), ease((p - .555) / .02)); }
    else if (p < .625){ dp = lensPt(ad, -11, -6); dop = fadeLensEdge(dp); }
    else if (p < .65){ dp = onEmD; drot = 10; dsc = 1; dop = sm(.625, .64, p); }
    else if (p < .75){ dp = onPath(laneOut, lenOut, ease((p - .65) / .1)); drot = dp.rot; dsc = 1; }
    else if (p < .77){ var e3 = onPath(laneOut, lenOut, 1); dp = lp(e3, sp0, ease((p - .75) / .02)); drot = sp0.rot; dsc = 1; }
    else { dp = sp0; drot = sp0.rot; dsc = 1; }
    if (p >= .555) dop *= lerp(.5, 1, sm(.8, .9, p));
    /* winter: the daughter is just another mite riding the hive bee, reached by the dose */
    var arrD = arrival(sp2);
    var dDw = sm(arrD + .01, arrD + .09, p) * (1 - sm(.86, .97, p)), hDw = bump(arrD - .006, arrD + .008, arrD + .05, p);
    setMite(mD, lerp(dp.x, sp2.x, w), lerp(dp.y, sp2.y, w), lerp(drot, sp2.rot, w), lerp(dsc, 1, w), w * dDw,
            lerp(dop, 1 - .85 * dDw, w), w * hDw, dpale * S);
  }

  update(0, true);
  return { update: update };
}
