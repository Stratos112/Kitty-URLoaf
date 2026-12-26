#!/usr/bin/env python3
"""Pre-build CSS templates for userChrome-navbar.css and userChrome-sidebar.css.
Images are referenced as PANTS_URI:<relative-to-assets/pants/> placeholder tokens.
The extension's generate() function in popup.js resolves these to data URIs at
download time, so the shipped CSS templates stay small.

Three-layer design (shared across locations):
  element background-image  → REST layer (cushion/body/paws/tail)
  element::before            → HEAD layer (head/eyes — awake/asleep with transitions)
  element::after             → EAR layer (pseudo-random L/R twitches)

Animation cycle (shared):
  Head loop (LOOP_CYCLE = 23s): awake → falling → asleep → waking → repeat
  Ear loop (RANDOM_CYCLE = 90s): pseudo-random L/R twitches, seeded for reproducibility

Outputs:
  src/templates/userChrome-navbar.css  — nav-bar location (NW corner)
  src/templates/userChrome-sidebar.css — sidebar location
"""

import math
import random
from datetime import date
from pathlib import Path

ROOT  = Path(__file__).resolve().parent.parent
PANTS = ROOT / "assets" / "pants"
ANIM  = PANTS / "Anim"
LIMBS = PANTS / "Limbs"
BODY  = PANTS / "Body"
ACC   = PANTS / "Accessories"

OUT_NAV     = ROOT / "src" / "templates" / "userChrome-navbar.css"
OUT_SIDEBAR = ROOT / "src" / "templates" / "userChrome-sidebar.css"
OUT_DELUXE  = ROOT / "src" / "templates" / "userChrome-deluxe.css"

# ---------------------------------------------------------------------------
# Shared animation constants
# ---------------------------------------------------------------------------

HOLD_SECONDS      = 20
PRELOAD_OFFSET    = 300   # px — warmup renders this far below the real cat
APPEAR_SECONDS    = 1.0   # delay before animation loops start
WARMUP_HEAD_START_S = 17.0
TRANS_SECONDS     = 1.5
SLEEP_DROP        = 25        # px head/ear drops during sleep (applied via CSS transform)
C_H               = 166       # cat canvas height
PT_H              = 34        # PersonalToolbar height (nav-bar only)
W, H              = "364px", "266px"
SIDEBAR_W         = "254px"

LOOP_CYCLE = HOLD_SECONDS * 2 + TRANS_SECONDS * 2  # 23s
t_falling  = float(HOLD_SECONDS)
t_asleep   = t_falling + TRANS_SECONDS
t_waking   = t_asleep  + HOLD_SECONDS

RANDOM_CYCLE = 90.0
RANDOM_SEED  = 10
MIN_GAP      = 10.0
MAX_GAP      = 28.0

# ---------------------------------------------------------------------------
# Nav-bar layout
# ---------------------------------------------------------------------------

NAV_EL           = "#nav-bar"
NAV_Y_SHIFT      = 30              # px cat overflows above nav-bar top edge
NAV_POS          = "left 31px top 0px"
NAV_REST_POS     = f"left 31px top -{NAV_Y_SHIFT}px"
NAV_PT_REST_POS  = f"left 31px top -{NAV_Y_SHIFT + C_H}px"
NAV_PRELOAD_POS  = f"left 31px top {PRELOAD_OFFSET}px"

# ---------------------------------------------------------------------------
# Sidebar layout
# ---------------------------------------------------------------------------

SIDEBAR_EL          = ":is(#sidebar-container, html|sidebar-main)"
SIDEBAR_TOP         = "10px"           # top offset within sidebar element — adjust to taste
SIDEBAR_REST_POS    = "left -60px top 10px"    # REST layer on element, matches SIDEBAR_TOP
SIDEBAR_POS         = "left -60px top 0px"     # HEAD/EAR layers on pseudo-elements (already offset)
SIDEBAR_PRELOAD_POS = f"left -60px top {PRELOAD_OFFSET}px"

# ---------------------------------------------------------------------------
# Asset paths
# ---------------------------------------------------------------------------

REST_PATHS = [
    ANIM  / "tail-flick.apng",
    ANIM  / "breath-rpaw.apng",
    LIMBS / "right_back_paw.png",
    ANIM  / "breath.apng",
    BODY  / "body_basic.png",
    LIMBS / "left_front_paw.png",
    LIMBS / "left_back_paw.png",
    ACC   / "cushion_base.png",
]
AWAKE_HEAD_PATHS = [
    ANIM / "blink-overlay.apng",
    ANIM / "breath-eyes.apng",
    ANIM / "breath-head.apng",
]
SLEEP_HEAD_PATHS = [
    ANIM / "breath-eyes-sleep.apng",
    ANIM / "breath-head-sleep.apng",
]
AWAKE_EAR_PATHS   = [ANIM / "breath-ear-L.apng", ANIM / "breath-ear-R.apng"]
_EYES             = PANTS / "Head" / "Eyes"
_BLINK            = _EYES  / "Blink"
EYE_STAGE_PATHS   = [
    _EYES  / "eyes_open.png",
    _BLINK / "eyes_blink_1.png",
    _BLINK / "eyes_blink_2.png",
    _BLINK / "eyes_blink_3.png",
    _BLINK / "eyes_blink_4.png",
    _EYES  / "eyes_closed.png",
]
EAR_FLICK_DIR     = ANIM / "EarFlick"
EAR_FLICK_SEQ     = ["01", "02", "03", "02", "01"]
EAR_FLICK_L       = [EAR_FLICK_DIR / f"L_{n}.png" for n in EAR_FLICK_SEQ]
EAR_FLICK_R       = [EAR_FLICK_DIR / f"R_{n}.png" for n in EAR_FLICK_SEQ]

FRAME_COUNT = len(EAR_FLICK_SEQ)
FLICK_SECS  = 0.275
FRAME_SECS  = FLICK_SECS / FRAME_COUNT

def url(p):   return f'url("PANTS_URI:{p.relative_to(PANTS).as_posix()}")'
def imgs(ps): return ", ".join(url(p) for p in ps)
def lp(t):    return t / LOOP_CYCLE * 100
def px(n):    return f"{n:.2f}px"

rest_imgs        = imgs(REST_PATHS)
awake_head_imgs  = imgs(AWAKE_HEAD_PATHS)
sleep_head_imgs  = imgs(SLEEP_HEAD_PATHS)
awake_ear_imgs   = imgs(AWAKE_EAR_PATHS)
eye_stage_urls   = [url(p) for p in EYE_STAGE_PATHS]

# inverse of ease-in-out-cubic: maps eased progress → real-time fraction
def _inv_ease(e):
    return (e / 4) ** (1/3) if e < 0.5 else 1 - (2 * (1 - e)) ** (1/3) / 2

N_STAGES      = len(EYE_STAGE_PATHS)          # 6
# real-time offsets (within TRANS_SECONDS) for stage boundaries 1→4
STAGE_OFFSETS = [_inv_ease((i + 1) / (N_STAGES - 1)) * TRANS_SECONDS
                 for i in range(N_STAGES - 2)]

SIZE        = f"{W} {H}"
RPT         = "no-repeat"
loop_spec   = f"{LOOP_CYCLE}s steps(1) infinite {APPEAR_SECONDS}s"
loop_smooth = f"{LOOP_CYCLE}s linear infinite {APPEAR_SECONDS}s"
ear_spec    = f"{RANDOM_CYCLE}s steps(1) infinite {APPEAR_SECONDS}s"


# ---------------------------------------------------------------------------
# Shared keyframe generators  (parameterized by pos)
# ---------------------------------------------------------------------------



def head_loop_keyframes(pos):
    awake  = f"background-image: {awake_head_imgs}; background-position: {pos};"
    asleep = f"background-image: {sleep_head_imgs}; background-position: {pos};"
    head   = url(ANIM / "breath-head.apng")

    def stage_img(i):
        return f"none, {eye_stage_urls[i]}, {head}"

    def eye_pts(t_start, reverse=False):
        return [
            (f"{lp(t_start + STAGE_OFFSETS[i]):.4f}",
             f"background-image: {stage_img(N_STAGES - 2 - i if reverse else i + 1)}; background-position: {pos};")
            for i in range(N_STAGES - 2)
        ]

    pts = (
        [("0.0000", awake),
         (f"{lp(t_falling):.4f}", f"background-image: {stage_img(0)}; background-position: {pos};")]
        + eye_pts(t_falling)
        + [(f"{lp(t_asleep):.4f}", asleep),
           (f"{lp(t_waking):.4f}", f"background-image: {stage_img(N_STAGES - 1)}; background-position: {pos};")]
        + eye_pts(t_waking, reverse=True)
        + [("100.0000", awake)]
    )
    return "\n".join(["@keyframes pants-head-loop {",
                      *[f"  {p}% {{ {d} }}" for p, d in pts],
                      "}"])


def ear_random_keyframes(pos):
    awake  = f"background-image: {awake_ear_imgs}; background-position: {pos};"
    R_rest = url(EAR_FLICK_R[0])
    L_rest = url(EAR_FLICK_L[0])
    rng    = random.Random(RANDOM_SEED)
    pts    = [("0.0000", awake)]
    t = rng.uniform(MIN_GAP, MAX_GAP)
    while t + FLICK_SECS < RANDOM_CYCLE - MIN_GAP:
        side = rng.choice(('L', 'R'))
        for i in range(FRAME_COUNT):
            fp    = EAR_FLICK_L[i] if side == 'L' else EAR_FLICK_R[i]
            imgs2 = f"{url(fp)}, {R_rest}" if side == 'L' else f"{L_rest}, {url(fp)}"
            pts.append((f"{(t + i * FRAME_SECS) / RANDOM_CYCLE * 100:.4f}",
                        f"background-image: {imgs2}; background-position: {pos};"))
        pts.append((f"{(t + FLICK_SECS) / RANDOM_CYCLE * 100:.4f}", awake))
        t += rng.uniform(MIN_GAP, MAX_GAP)
    pts.append(("100.0000", awake))
    return "\n".join(["@keyframes pants-ear-random {",
                      *[f"  {p}% {{ {d} }}" for p, d in pts],
                      "}"])


def ear_y_loop_keyframes():
    ease = "animation-timing-function: cubic-bezier(0.37, 0, 0.63, 1);"
    sy   = f"{SLEEP_DROP}px"
    pts  = {
        "0.0000":               "--ear-y: 0px;",
        f"{lp(t_falling):.4f}": f"--ear-y: 0px; {ease}",
        f"{lp(t_asleep):.4f}":  f"--ear-y: {sy};",
        f"{lp(t_waking):.4f}":  f"--ear-y: {sy}; {ease}",
        "100.0000":             "--ear-y: 0px;",
    }
    return "\n".join(["@keyframes pants-ear-y-loop {",
                      *[f"  {p}% {{ {d} }}" for p, d in sorted(pts.items(), key=lambda x: float(x[0]))],
                      "}"])


def head_y_loop_keyframes():
    ease = "animation-timing-function: cubic-bezier(0.37, 0, 0.63, 1);"
    sy   = f"{SLEEP_DROP}px"
    pts  = {
        "0.0000":               "--head-y: 0px;",
        f"{lp(t_falling):.4f}": f"--head-y: 0px; {ease}",
        f"{lp(t_asleep):.4f}":  f"--head-y: {sy};",
        f"{lp(t_waking):.4f}":  f"--head-y: {sy}; {ease}",
        "100.0000":             "--head-y: 0px;",
    }
    return "\n".join(["@keyframes pants-head-y-loop {",
                      *[f"  {p}% {{ {d} }}" for p, d in sorted(pts.items(), key=lambda x: float(x[0]))],
                      "}"])


def ear_flick_keyframes(pos):
    lines = ["@keyframes ear-flick {"]
    for i, (l, r) in enumerate(zip(EAR_FLICK_L, EAR_FLICK_R)):
        lines.append(f"  {i*20}%   {{ background-image: {url(l)}, {url(r)}; animation-timing-function: step-end; }}")
    lines.append(f"  100% {{ background-image: {awake_ear_imgs}; }}")
    lines.append("}")
    return "\n".join(lines)


def head_warmup_keyframes(preload_pos, pos):
    awake_pos = ", ".join([pos]        * len(AWAKE_HEAD_PATHS))
    sleep_pos = ", ".join([preload_pos] * len(SLEEP_HEAD_PATHS))
    blink_pos = ", ".join([preload_pos] * N_STAGES)
    blink_imgs_str = ", ".join(eye_stage_urls)
    state = (f"background-image: {sleep_head_imgs}, {blink_imgs_str}, {awake_head_imgs}; "
             f"background-position: {sleep_pos}, {blink_pos}, {awake_pos};")
    return "\n".join(["@keyframes pants-head-warmup {",
                      f"  0%    {{ {state} }}",
                      f"  100%  {{ {state} }}",
                      "}"])


# ---------------------------------------------------------------------------
# Shared CSS fragment builders
# ---------------------------------------------------------------------------

def css_header():
    return "\n".join([
        "/**",
        " * Pants The Cat. Kitty-URLoaf CSS.",
        " * Sky Vercauteren. All Rights Reserved.",
        " * Authored August 2026",
        f" * Generated {date.today().isoformat()}",
        " */",
        "",
        "/* Kitty URLoaf ~ userChrome.css */",
        "/* toolkit.legacyUserProfileCustomizations.stylesheets must be true in about:config */",
        "",
        '@namespace url("http://www.mozilla.org/keymaster/gatekeeper/there.is.only.xul");',
        '@namespace html url("http://www.w3.org/1999/xhtml");',
    ])


def pseudo_base_rules(el, top):
    return "\n".join([
        f"/* ::before = cushion-appear then head; ::after = ear layer */",
        f"{el}::before,",
        f"{el}::after {{",
        f"  content:           '';",
        f"  position:          absolute;",
        f"  top:               {top};",
        f"  left:              0;",
        f"  right:             0;",
        f"  bottom:            0;",
        f"  overflow:          visible;",
        f"  pointer-events:    none;",
        f"  background-size:   {SIZE};",
        f"  background-repeat: {RPT};",
              f"}}",
        f"/* ::before inherits --head-y; ::after inherits --ear-y */",
        f"{el}::before {{",
        f"  transform: translateY(var(--head-y, 0px));",
        f"}}",
        f"{el}::after {{",
        f"  transform: translateY(var(--ear-y, 0px));",
        f"}}",
    ])


def ear_animation_rules(el, pos, before_extra=""):
    before_anim = f"pants-head-loop {loop_spec}"
    if before_extra:
        before_anim += f", {before_extra}"
    ear_anim = f"pants-ear-random {ear_spec}"
    return "\n".join([
        f"{el}::before             {{ background-image: {awake_head_imgs}; background-position: {pos}; animation: {before_anim}; }}",
        f"{el}::after              {{ background-image: {awake_ear_imgs};  background-position: {pos}; animation: {ear_anim}; }}",
        f"{el}:hover::after        {{ animation: {ear_anim}, ear-flick 275ms 200ms linear 1 forwards; background-position: {pos}; }}",
        f"{el}:has(:active)::after {{ animation: {ear_anim}, ear-flick 275ms linear 1 forwards; background-position: {pos}; }}",
    ])


# ---------------------------------------------------------------------------
# Location: nav-bar
# ---------------------------------------------------------------------------

def generate_nav_bar():
    print("Building nav-bar keyframes…")
    warmup_spec = f"pants-head-warmup {TRANS_SECONDS}s steps(1) 1 {WARMUP_HEAD_START_S}s"
    kfs = "\n\n".join([
        head_loop_keyframes(NAV_POS),
        ear_random_keyframes(NAV_POS),
        ear_y_loop_keyframes(),
        head_y_loop_keyframes(),
        ear_flick_keyframes(NAV_POS),
        head_warmup_keyframes(NAV_PRELOAD_POS, NAV_POS),
    ])

    top = f"-{NAV_Y_SHIFT}px"
    el  = NAV_EL

    css = "\n".join([
        css_header(), "",
        "@property --ear-y {",
        "  syntax: '<length>';",
        "  initial-value: 0px;",
        "  inherits: true;",
        "}", "",
        "@property --head-y {",
        "  syntax: '<length>';",
        "  initial-value: 0px;",
        "  inherits: true;",
        "}", "",
        f"/* Pants on nav-bar — {LOOP_CYCLE}s head loop, {RANDOM_CYCLE}s ear cycle */", "",
        kfs, "",
        "/* stacking: toolbox above browser; nav-bar above tab bar */",
        "#navigator-toolbox { position: relative !important; z-index: 9999 !important; overflow: visible !important; }",
        "#TabsToolbar       { position: relative !important; z-index: 1    !important; }", "",
        "/* titlebar-spacer swallows mousedown — release so #nav-bar:active fires */",
        "#nav-bar .titlebar-spacer, #vertical-spacer { -moz-window-dragging: no-drag !important; }", "",
        f"#nav-bar {{",
        f"  position:          relative;",
        f"  overflow:          visible !important;",
        f"  z-index:           2 !important;",
        f"  background-image:  {rest_imgs};",
        f"  background-position: {NAV_REST_POS};",
        f"  background-size:   {SIZE};",
        f"  background-repeat: {RPT};",
        f"  animation:         pants-ear-y-loop {loop_smooth}, pants-head-y-loop {loop_smooth};",
        f"  min-height:        {px(C_H + PT_H)} !important;",
        f"  align-items:       flex-end !important;",
        f"  transition:        min-height 0.3s ease, padding-bottom 0.3s ease;",
        f"}}",
        "#taskbar-tabs-favicon { position: absolute !important; inset: 0 !important; }",
        "#nav-bar-customization-target { position: relative !important; z-index: 1 !important; }", "",
        pseudo_base_rules(el, top), "",
        ear_animation_rules(el, NAV_POS, before_extra=warmup_spec), "",
        "#browser { overflow: visible !important; }",
        f"#PersonalToolbar {{",
        f"  position:          relative;",
        f"  background-image:  {rest_imgs};",
        f"  background-position: {NAV_PT_REST_POS};",
        f"  background-size:   {SIZE};",
        f"  background-repeat: {RPT};",
        f"}}",
        f"#navigator-toolbox:has(#PersonalToolbar:not([collapsed])) #nav-bar {{ min-height: {px(C_H)} !important; }}",
        "",
    ])

    OUT_NAV.write_text(css)
    kb = OUT_NAV.stat().st_size // 1024
    print(f"  {OUT_NAV.relative_to(ROOT)}  ({kb:,} KB  /  {kb // 1024} MB)")


# ---------------------------------------------------------------------------
# Location: sidebar
# ---------------------------------------------------------------------------

def generate_sidebar():
    print("Building sidebar keyframes…")
    warmup_spec = f"pants-head-warmup {TRANS_SECONDS}s steps(1) 1 {WARMUP_HEAD_START_S}s"
    kfs = "\n\n".join([
        head_loop_keyframes(SIDEBAR_POS),
        ear_random_keyframes(SIDEBAR_POS),
        ear_y_loop_keyframes(),
        head_y_loop_keyframes(),
        ear_flick_keyframes(SIDEBAR_POS),
        head_warmup_keyframes(SIDEBAR_PRELOAD_POS, SIDEBAR_POS),
    ])

    el = SIDEBAR_EL

    css = "\n".join([
        css_header(), "",
        "@property --ear-y {",
        "  syntax: '<length>';",
        "  initial-value: 0px;",
        "  inherits: true;",
        "}", "",
        "@property --head-y {",
        "  syntax: '<length>';",
        "  initial-value: 0px;",
        "  inherits: true;",
        "}", "",
        f"/* Pants in sidebar — {LOOP_CYCLE}s head loop, {RANDOM_CYCLE}s ear cycle */", "",
        kfs, "",
        f"{el} {{",
        f"  position:          relative !important;",
        f"  overflow:          visible !important;",
        f"  min-width:         {SIDEBAR_W} !important;",
        f"  background-image:  {rest_imgs};",
        f"  background-position: {SIDEBAR_REST_POS};",
        f"  background-size:   {SIZE};",
        f"  background-repeat: {RPT};",
        f"  animation:         pants-ear-y-loop {loop_smooth}, pants-head-y-loop {loop_smooth};",
        f"}}", "",
        pseudo_base_rules(el, SIDEBAR_TOP), "",
        f"{el}::before {{ height: {H}; }}", "",
        ear_animation_rules(el, SIDEBAR_POS, before_extra=warmup_spec), "",
    ])

    OUT_SIDEBAR.write_text(css)
    kb = OUT_SIDEBAR.stat().st_size // 1024
    print(f"  {OUT_SIDEBAR.relative_to(ROOT)}  ({kb:,} KB  /  {kb // 1024} MB)")


# ---------------------------------------------------------------------------
# Location: deluxe (structural only — no image tokens, works with userChrome.js)
# JS sets data-pants-loc="nav"|"sidebar" on :root; CSS expands the right area.
# ---------------------------------------------------------------------------

def generate_deluxe():
    print("Building deluxe CSS…")
    nav_h    = px(C_H + PT_H)
    nav_h_pt = px(C_H)
    easing   = "0.5s cubic-bezier(0.22, 1, 0.36, 1)"
    el_sb    = ":is(#sidebar-container, html|sidebar-main)"
    css = "\n".join([
        css_header(), "",
        "/* works alongside userChrome.js — JS sets data-pants-loc on :root */", "",
        "/* ── always-on: stacking + overflow ──────────────────────────────── */",
        "#navigator-toolbox { position: relative !important; z-index: 9999 !important; overflow: visible !important; }",
        "#TabsToolbar        { position: relative !important; z-index: 1    !important; }",
        "#browser            { overflow: visible !important; }",
        "#nav-bar .titlebar-spacer, #vertical-spacer { -moz-window-dragging: no-drag !important; }",
        f"#nav-bar {{ position: relative !important; overflow: visible !important; z-index: 2 !important; transition: min-height {easing}; }}",
        f"{el_sb}  {{ position: relative !important; overflow: visible !important; transition: min-width {easing}; }}", "",
        "/* ── nav-bar: expand when cat is present ─────────────────────────── */",
        f':root[data-pants-loc="nav"] #nav-bar {{ min-height: {nav_h} !important; align-items: flex-end !important; }}',
        f':root[data-pants-loc="nav"]:has(#PersonalToolbar:not([collapsed])) #nav-bar {{ min-height: {nav_h_pt} !important; }}', "",
        "/* ── sidebar: expand when cat is present ─────────────────────────── */",
        f':root[data-pants-loc="sidebar"] {el_sb} {{ min-width: {SIDEBAR_W} !important; }}',
        "",
    ])
    OUT_DELUXE.write_text(css)
    print(f"  {OUT_DELUXE.relative_to(ROOT)}")


# ---------------------------------------------------------------------------

generate_nav_bar()
generate_sidebar()
generate_deluxe()
print("\ndone.")
