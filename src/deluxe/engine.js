var Pants = (function () {
'use strict';

var CSS =
  '.pants-host{position:relative;aspect-ratio:1/1}' +
  '.pl{position:absolute;inset:0;pointer-events:none}' +
  '.pl img{position:absolute;inset:0;width:100%;height:100%;visibility:hidden}' +
  '.pants-full .pc{display:none}' +
  '.pl .fx,.pl .sc{position:absolute;inset:0}' +
  '.pc,.pl .sc{transform:scale(1.15);transform-origin:61.5% 73.8%}';

var CAT_S = 1.15, PX = 400, DOOR_CLIP = 60, CANVAS = 650;
var sx = function (x) { return PX + CAT_S * (x - PX); };
var START_X = PX + (DOOR_CLIP - 4 - PX) / CAT_S - 563;
var PAW_X = PX + (210 - PX) / CAT_S - 520;
var SLOW = 0.86;
var PRESS_T = 1 - PAW_X / START_X + 0.2;
var WALK_MS = 5500, WALK_FRAME_MS = 90;
var SETS = { walk: 'Walk/Loop', stop: 'Transition/Stop', sit: 'Transition/Sit', lay: 'Transition/Lay_Down' };

var ORDER = ['cushion','press','door','rl','fl','body','rr','fr','tail','head','face','eyeL','eyeR','lids','earL','earR','full'];
var CHILL = ['rl','rr','body','fl','fr','tail','head','face','eyeL','eyeR','lids','earL','earR'];
var EYE = ['iris','pupil','shine','lash'];

var wait = function (ms) { return new Promise(function (r) { setTimeout(r, ms * SLOW); }); };
var paint = function () {
  return new Promise(function (r) {
    var d = false, f = function () { if (!d) { d = true; r(); } };
    requestAnimationFrame(function () { requestAnimationFrame(f); });
    setTimeout(f, 120);
  });
};
var rnd  = function (a, b) { return a + Math.random() * (b - a); };

return function (host, M, U) {
  var L = {}, alive = true, pending = [];

  if (!document.getElementById('pants-css')) {
    var st = document.createElement('style');
    st.id = 'pants-css';
    st.textContent = CSS;
    (document.head || document.documentElement).appendChild(st);
  }
  host.classList.add('pants-host');

  function find(dir, name) {
    return (M[dir] || []).filter(function (p) { return p.indexOf(name) > -1; })[0];
  }

  function imgs(el, paths) {
    return paths.map(function (p) {
      var i = new Image();
      i.decoding = 'sync';
      i.src = U(p);
      pending.push(i.decode().catch(function () {}));
      el.appendChild(i);
      return i;
    });
  }

  function make(name, paths) {
    var el = document.createElement('div');
    el.className = 'pl' + (CHILL.indexOf(name) > -1 ? ' pc' : '');
    el.style.zIndex = ORDER.indexOf(name) + 1;
    host.appendChild(el);
    return (L[name] = { el: el, imgs: imgs(el, paths), cur: -1 });
  }

  function show(l, n) {
    if (l.imgs[l.cur]) l.imgs[l.cur].style.visibility = 'hidden';
    l.cur = n;
    if (l.imgs[n]) l.imgs[n].style.visibility = 'visible';
  }

  function showAll(l) {
    l.imgs.forEach(function (i) { i.style.visibility = 'visible'; });
  }

  function fade(l, n, ms) {
    var prev = l.imgs[l.cur], nx = l.imgs[n];
    if (!nx) return show(l, n);
    if (n === l.cur) return;
    if (prev) prev.style.zIndex = 1;
    nx.style.transition = 'none';
    nx.style.opacity = 0;
    nx.style.zIndex = 2;
    nx.style.visibility = 'visible';
    void nx.offsetWidth;
    nx.style.transition = 'opacity ' + ms + 'ms linear';
    nx.style.opacity = 1;
    l.cur = n;
    if (prev && prev !== nx) setTimeout(function () {
      if (l.imgs[l.cur] !== prev) prev.style.visibility = 'hidden';
    }, ms);
  }

  function play(l, seq, ms, o) {
    o = o || {};
    var d = o.raw ? ms : ms * SLOW;
    return seq.reduce(function (p, n) {
      return p.then(function () {
        if (!alive) return;
        o.fade ? fade(l, n, d) : show(l, n);
        return paint().then(function () { return new Promise(function (r) { setTimeout(r, d); }); });
      });
    }, Promise.resolve());
  }

  function range(a, b) {
    var r = [], s = a <= b ? 1 : -1;
    for (var i = a; s > 0 ? i <= b : i >= b; i += s) r.push(i);
    return r;
  }

  function there(l) { return range(0, l.imgs.length - 1); }
  function andBack(l) { return range(0, l.imgs.length - 1).concat(range(l.imgs.length - 2, 0)); }

  function eyes(side) {
    var d = 'Chill/Head/Eyes/' + side + '_Eye';
    return EYE.map(function (k) { return find(d, '_' + k); });
  }

  function build() {
    var P = {
      cushion: M['Accessories/Cushion_Appear'],
      press:   M['Accessories/Cushion_Depress'],
      door:    M['Accessories/Doorway'],
      rl:      [find('Chill', 'Rear_Left')],
      rr:      [find('Chill', 'Rear_Right')],
      body:    M['Chill/Breathe'],
      fl:      [find('Chill', 'Front_Left')],
      fr:      [find('Chill', 'Front_Right')],
      tail:    M['Chill/Tail'],
      head:    [find('Chill/Head', 'Head.png')],
      face:    [find('Chill/Head', 'Face.png')],
      eyeL:    eyes('Left'),
      eyeR:    eyes('Right'),
      lids:    M['Chill/Head/Eyes/Blink'],
      earL:    M['Chill/Head/Ears/Left_Ear'],
      earR:    M['Chill/Head/Ears/Right_Ear'],
      full:    []
    };
    ORDER.forEach(function (n) { make(n, P[n]); });
    buildFull();
    host.classList.add('pants-full');
    ['rl','rr','fl','fr','head','face','eyeL','eyeR'].forEach(function (n) { showAll(L[n]); });
    ['earL','earR','tail','body'].forEach(function (n) { show(L[n], 0); });
  }

  function buildFull() {
    var f = L.full;
    var sc = document.createElement('div');
    sc.className = 'sc';
    f.fx = document.createElement('div');
    f.fx.className = 'fx';
    sc.appendChild(f.fx);
    f.el.appendChild(sc);
    f.sets = {};
    Object.keys(SETS).forEach(function (k) {
      f.sets[k] = { imgs: imgs(f.fx, M[SETS[k]]), cur: -1 };
    });
    setX(0);
  }

  function useFull(name) {
    var f = L.full;
    Object.keys(f.sets).forEach(function (k) { show(f.sets[k], -1); });
    host.classList.toggle('pants-full', !!name);
    return name ? f.sets[name] : null;
  }

  function setX(px) {
    L.full.fx.style.transform = 'translateX(' + px / CANVAS * 100 + '%)';
    L.full.el.style.clipPath = sx(62 + px) < DOOR_CLIP
      ? 'inset(0 0 0 ' + DOOR_CLIP / CANVAS * 100 + '%)' : 'none';
  }

  function tween(ms, fn) {
    ms *= SLOW;
    return new Promise(function (res) {
      var t0 = performance.now();
      (function step(now) {
        if (!alive) return res();
        var e = now - t0;
        fn(Math.min(e / ms, 1), e);
        e < ms ? requestAnimationFrame(step) : res();
      }(t0));
    });
  }

  function loop(fn, a, b) {
    (function next() {
      if (!alive) return;
      setTimeout(function () { Promise.resolve(fn()).then(next); }, rnd(a, b));
    }());
  }

  function idle() {
    var n = L.body.imgs.length, seq = range(0, n - 1).concat(range(n - 2, 1));
    (function breathe(i) {
      if (!alive) return;
      var d = 380 * SLOW;
      fade(L.body, seq[i % seq.length], d);
      setTimeout(function () { breathe(i + 1); }, d);
    }(0));

    loop(function () {
      return play(L.tail, andBack(L.tail), 110).then(function () { show(L.tail, 0); });
    }, 4000, 12000);

    function eyesOn(on) {
      ['eyeL', 'eyeR'].forEach(function (k) { L[k].el.style.display = on ? '' : 'none'; });
    }
    loop(function () {
      eyesOn(false);
      return play(L.lids, andBack(L.lids), 80).then(function () { show(L.lids, -1); eyesOn(true); });
    }, 3000, 7000);

    loop(function () {
      var l = Math.random() < 0.5 ? L.earL : L.earR;
      return play(l, andBack(l), 130);
    }, 8000, 20000);
  }

  function enter() {
    var door = L.door, cush = L.cushion, press = L.press;
    var pressed = false;
    return Promise.all(pending).then(function () {
      return play(door, there(door), 40).then(function () {
      return play(cush, there(cush), 60);
    }).then(function () {
      var w = useFull('walk');
      setX(START_X);
      return tween(WALK_MS, function (t, e) {
        var x = START_X * (1 - t);
        setX(x);
        show(w, Math.floor(e / (WALK_FRAME_MS * SLOW)) % w.imgs.length);
        if (!pressed && t >= PRESS_T) { pressed = true; play(press, there(press), 220, { raw: true, fade: true }); }
      });
    }).then(function () {
      var st = useFull('stop');
      return play(st, there(st), 130, { fade: true });
    }).then(function () {
      var si = useFull('sit');
      return play(si, there(si), 130, { fade: true });
    }).then(function () {
      var ly = useFull('lay');
      return play(ly, there(ly), 130, { fade: true });
    }).then(function () {
      useFull(null);
      idle();
      return play(door, there(door).reverse(), 40);
    }).then(function () {
      show(door, -1);
    });
    });
  }

  build();

  return { layers: L, enter: enter, idle: idle, stop: function () { alive = false; } };
};
}());
