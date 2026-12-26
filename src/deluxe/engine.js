var Pants = (function () {
'use strict';

var CSS =
  '.pants-host{position:relative;aspect-ratio:1/1}' +
  '.pl{position:absolute;inset:0;pointer-events:none}' +
  '.pl img{position:absolute;inset:0;width:100%;height:100%;visibility:hidden}' +
  '.pants-full .pc{display:none}' +
  '.pl .fx{position:absolute;inset:0}';

var START_X = -510, PAW_X = -310, DOOR_CLIP = 60, CANVAS = 650;
var WALK_MS = 3200, WALK_FRAME_MS = 60;
var SETS = { walk: 'Walk/Loop', stop: 'Transition/Stop', sit: 'Transition/Sit', lay: 'Transition/Lay_Down' };

var ORDER = ['cushion','press','door','rl','rr','body','fl','fr','tail','head','face','eyeL','eyeR','lids','earL','earR','full'];
var CHILL = ['rl','rr','body','fl','fr','tail','head','face','eyeL','eyeR','lids','earL','earR'];
var EYE = ['iris','pupil','shine','lash'];

var wait = function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };
var rnd  = function (a, b) { return a + Math.random() * (b - a); };

return function (host, M, U) {
  var L = {}, alive = true;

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
      i.src = U(p);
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

  function play(l, seq, ms) {
    return seq.reduce(function (p, n) {
      return p.then(function () { if (!alive) return; show(l, n); return wait(ms); });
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
      lids:    [find('Chill/Head/Eyes', 'Lids')].concat(M['Chill/Head/Eyes/Blink']),
      earL:    M['Chill/Head/Ears/Left_Ear'],
      earR:    M['Chill/Head/Ears/Right_Ear'],
      full:    []
    };
    ORDER.forEach(function (n) { make(n, P[n]); });
    buildFull();
    host.classList.add('pants-full');
    ['rl','rr','fl','fr','head','face','eyeL','eyeR'].forEach(function (n) { showAll(L[n]); });
    ['lids','earL','earR','tail','body'].forEach(function (n) { show(L[n], 0); });
  }

  function buildFull() {
    var f = L.full;
    f.fx = document.createElement('div');
    f.fx.className = 'fx';
    f.el.appendChild(f.fx);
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
    L.full.el.style.clipPath = 62 + px < DOOR_CLIP
      ? 'inset(0 0 0 ' + DOOR_CLIP / CANVAS * 100 + '%)' : 'none';
  }

  function tween(ms, fn) {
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
      show(L.body, seq[i % seq.length]);
      setTimeout(function () { breathe(i + 1); }, 520);
    }(0));

    loop(function () {
      return play(L.tail, there(L.tail), 70).then(function () { show(L.tail, 0); });
    }, 4000, 12000);

    loop(function () { return play(L.lids, andBack(L.lids).slice(1), 45); }, 3000, 7000);

    loop(function () {
      var l = Math.random() < 0.5 ? L.earL : L.earR;
      return play(l, andBack(l), 90);
    }, 8000, 20000);
  }

  function enter() {
    var door = L.door, cush = L.cushion, press = L.press;
    var pressed = false;
    return play(door, there(door), 35).then(function () {
      return play(cush, there(cush), 60);
    }).then(function () {
      var w = useFull('walk');
      setX(START_X);
      return tween(WALK_MS, function (t, e) {
        var x = START_X * (1 - t);
        setX(x);
        show(w, Math.floor(e / WALK_FRAME_MS) % w.imgs.length);
        if (!pressed && x >= PAW_X) { pressed = true; play(press, there(press), 100); }
      });
    }).then(function () {
      var st = useFull('stop');
      return play(st, there(st), 90);
    }).then(function () {
      var si = useFull('sit');
      return play(si, there(si), 90);
    }).then(function () {
      var ly = useFull('lay');
      return play(ly, there(ly), 80);
    }).then(function () {
      useFull(null);
      idle();
      return play(door, there(door).reverse(), 35);
    }).then(function () {
      show(door, -1);
    });
  }

  build();

  return { layers: L, enter: enter, idle: idle, stop: function () { alive = false; } };
};
}());
