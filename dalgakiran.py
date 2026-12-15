#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DALGAKIRAN - sürat teknesi yarışı (Pygame sürümü)

Kurulum:     pip install pygame
Çalıştırma:  python dalgakiran.py

Kontroller
  Sol / Sağ ok (veya A / D)   dümen
  Boşluk                      ateş
  Shift (veya Yukarı ok / W)  nitro
  P veya Esc                  duraklat
  M                           sesi aç / kapat
  F11                         tam ekran
Menüde Yukarı / Aşağı ile parkur seç, Enter ile başla.
"""
import math
import random
import json
import os
import sys
from array import array

try:
    import pygame
    import pygame.gfxdraw as gfx
except ImportError:
    print("Bu oyun için pygame gerekli. Kurmak için:  pip install pygame")
    sys.exit(1)

TAU = math.tau
VMAX = 380.0
U2M = 0.05
FPS = 60


# ---------------------------------------------------------------- yardımcılar
def clamp(v, a, b):
    return a if v < a else b if v > b else v


def lerp(a, b, t):
    return a + (b - a) * t


def rand(a, b):
    return a + random.random() * (b - a)


def hsh(n):
    s = math.sin(n * 127.1 + 311.7) * 43758.5453
    return s - math.floor(s)


def hexc(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def mix(c1, c2, t):
    t = clamp(t, 0, 1)
    return (int(lerp(c1[0], c2[0], t)), int(lerp(c1[1], c2[1], t)), int(lerp(c1[2], c2[2], t)))


def rgba(c, a):
    return (c[0], c[1], c[2], int(clamp(a, 0, 1) * 255))


def tr_upper(s):
    return s.replace("i", "İ").replace("ı", "I").upper()


def fmt(t):
    m = int(t // 60)
    s = t - m * 60
    return "%d:%04.1f" % (m, s)


# ---------------------------------------------------------------- renkler
INK = hexc("#04141d")
ABYSS = hexc("#06202e")
FOAM = hexc("#f2fbff")
MIST = (170, 190, 200)
BUOY = hexc("#ff5a1f")
SUN = hexc("#ffd23f")
KELP = hexc("#2fd3a6")
FLARE = hexc("#ff4d4d")
SKY = hexc("#8fe3ff")
WHITE = (255, 255, 255)

COURSES = [
    dict(id="koy", name="Sakin Koy", lvl="Kolay", seed=11, length=21000,
         a1=150, f1=.0011, a2=60, f2=.0027, w0=250, w1=30, rocks=.9, mines=.4, rv=(.86, .95), aggr=.45,
         pal=dict(far=hexc("#1189ad"), near=hexc("#0a6288"), shallow=(110, 232, 218, 92),
                  sand=hexc("#f1ddb0"), grass=hexc("#74b85c"), forest=hexc("#44904d"),
                  tree=hexc("#2f7440"), tree2=hexc("#5cab5c"), rock=hexc("#6b6f73"), rock2=hexc("#9aa0a3"),
                  glint=(255, 255, 255), glow=None)),
    dict(id="bogaz", name="Dar Boğaz", lvl="Orta", seed=27, length=28000,
         a1=190, f1=.0014, a2=65, f2=.0033, w0=208, w1=34, rocks=1.2, mines=.8, rv=(.9, .985), aggr=.7,
         pal=dict(far=hexc("#0d5f96"), near=hexc("#083f6b"), shallow=(84, 180, 228, 82),
                  sand=hexc("#d2c8b4"), grass=hexc("#8c9c6c"), forest=hexc("#5a7452"),
                  tree=hexc("#3b5a40"), tree2=hexc("#6f8e60"), rock=hexc("#565a66"), rock2=hexc("#8a8fa0"),
                  glint=(220, 240, 255), glow=None)),
    dict(id="burun", name="Fırtına Burnu", lvl="Zor", seed=43, length=36000,
         a1=210, f1=.0016, a2=70, f2=.0034, w0=215, w1=45, rocks=1.3, mines=1.0, rv=(.94, 1.01), aggr=1.0,
         pal=dict(far=hexc("#6a4384"), near=hexc("#16335d"), shallow=(255, 176, 128, 62),
                  sand=hexc("#e2b48a"), grass=hexc("#84804e"), forest=hexc("#4f573a"),
                  tree=hexc("#353f2e"), tree2=hexc("#74703f"), rock=hexc("#4a4350"), rock2=hexc("#8d7f86"),
                  glint=(255, 214, 170), glow=(255, 140, 80))),
]
RIVALS = [("Poyraz", hexc("#d92d6a")), ("Lodos", hexc("#f2a900")), ("Karayel", hexc("#4a4fb5")),
          ("Meltem", hexc("#16a394")), ("İmbat", hexc("#b455c9"))]
PLACE = ["Birinci", "İkinci", "Üçüncü", "Dördüncü", "Beşinci", "Altıncı"]

BEST_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dalgakiran_rekor.json")


def load_best():
    try:
        with open(BEST_FILE, "r", encoding="utf-8") as f:
            d = json.load(f)
            return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def save_best(best):
    try:
        with open(BEST_FILE, "w", encoding="utf-8") as f:
            json.dump(best, f)
    except Exception:
        pass


# ---------------------------------------------------------------- tekne şekli
def _bez(p0, p1, p2, p3, n=7):
    out = []
    for i in range(1, n + 1):
        t = i / n
        u = 1 - t
        out.append((u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
                    u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1]))
    return out


def _quad(p0, p1, p2, n=5):
    out = []
    for i in range(1, n + 1):
        t = i / n
        u = 1 - t
        out.append((u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0], u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]))
    return out


HULL = [(0, -34)]
HULL += _bez((0, -34), (7, -26), (11, -12), (11, 2))
HULL += [(11, 26), (10, 29), (8, 30), (-8, 30), (-10, 29), (-11, 26), (-11, 2)]
HULL += _bez((-11, 2), (-11, -12), (-7, -26), (0, -34))[:-1]
HULL_SHADOW = [(4 + x * 1.06, 7 + y * 1.03) for x, y in HULL]
HULL_DECK = [(x * .74, (y + 2) * .8) for x, y in HULL]
SCREEN_GLASS = [(-7.6, -5)] + _quad((-7.6, -5), (0, -14), (7.6, -5)) + [(6.6, 0), (-6.6, 0)]


def rect_pts(x, y, w, h):
    return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]


ENGINES = [rect_pts(ex - 2.5, 28, 5, 10) for ex in (-6.2, 0, 6.2)]
COCKPIT = rect_pts(-7, 0, 14, 11)
COCKPIT_HI = rect_pts(-5, 2, 10, 3)
REAR_DECK = rect_pts(-6.5, 14, 13, 11)


# ---------------------------------------------------------------- ses
def make_sounds():
    init = pygame.mixer.get_init()
    if not init:
        return {}
    freq, size, ch = init
    if abs(size) != 16:
        return {}

    def to_sound(samples):
        a = array("h")
        for v in samples:
            iv = int(clamp(v * 1.6, -1, 1) * 30000)
            a.append(iv)
            if ch == 2:
                a.append(iv)
        return pygame.mixer.Sound(buffer=a.tobytes())

    def osc(kind, f0, f1, dur, vol):
        n = int(dur * freq)
        out = [0.0] * n
        ph = 0.0
        for i in range(n):
            t = i / freq
            f = f0 * (f1 / f0) ** (t / dur)
            ph += f / freq
            p = ph % 1
            if kind == "sine":
                v = math.sin(TAU * p)
            elif kind == "square":
                v = 1.0 if p < .5 else -1.0
            elif kind == "saw":
                v = 2 * p - 1
            else:
                v = 4 * abs(p - .5) - 1
            out[i] = v * vol * .001 ** (t / dur)
        return out

    def noise(dur, vol, ft, f0, f1):
        n = int(dur * freq)
        out = [0.0] * n
        lp = lp2 = 0.0
        for i in range(n):
            t = i / freq
            f = f0 * (f1 / f0) ** (t / dur)
            a = 1 - math.exp(-TAU * min(f, freq * .45) / freq)
            x = random.uniform(-1, 1)
            lp += a * (x - lp)
            if ft == "low":
                v = lp * 2.2
            elif ft == "high":
                v = x - lp
            else:
                a2 = 1 - math.exp(-TAU * min(f * 2, freq * .45) / freq)
                lp2 += a2 * ((x - lp) - lp2)
                v = lp2 * 1.8
            out[i] = v * vol * .001 ** (t / dur)
        return out

    def mixl(*parts):
        n = max(len(p) + off for p, off in parts)
        out = [0.0] * n
        for p, off in parts:
            for i, v in enumerate(p):
                out[i + off] += v
        return out

    d = lambda sec: int(sec * freq)
    s = {}
    s["shot"] = to_sound(mixl((noise(.09, .16, "band", 2200, 700), 0), (osc("square", 300, 80, .08, .06), 0)))
    s["hit"] = to_sound(noise(.07, .2, "high", 1800, 900))
    s["boom"] = to_sound(mixl((noise(.55, .5, "low", 700, 60), 0), (osc("sine", 110, 36, .45, .35), 0)))
    s["pick"] = to_sound(mixl((osc("sine", 660, 660, .08, .14), 0), (osc("sine", 990, 990, .12, .14), d(.08))))
    s["beep"] = to_sound(osc("square", 440, 440, .13, .1))
    s["go"] = to_sound(osc("square", 880, 880, .35, .12))
    s["nitro"] = to_sound(noise(.45, .22, "band", 500, 2600))
    s["hurt"] = to_sound(mixl((osc("saw", 170, 60, .22, .16), 0), (noise(.12, .2, "low", 900, 200), 0)))
    s["win"] = to_sound(mixl((osc("triangle", 523, 523, .14, .16), 0), (osc("triangle", 784, 784, .3, .16), d(.14))))
    return s


# ---------------------------------------------------------------- nesneler
class Boat:
    def __init__(self, name, color, player):
        self.name = name
        self.color = color
        self.player = player
        self.ai = not player
        self.x = self.y = self.a = self.v = 0.0
        self.max = 100.0 if player else 60.0
        self.hull = self.max
        self.nitro = 60.0 if player else 100.0
        self.nit_on = False
        self.boost = 0.0
        self.inv = self.shield = self.sunk = 0.0
        self.hit_cd = self.fire_cd = self.flash = 0.0
        self.fin = False
        self.fin_t = 0.0
        self.lane = 0.0
        self.lane_t = 0.0
        self.look = 260.0
        self.base = VMAX
        self.vmax = VMAX
        self.wk = 0.0
        self.ai_nit = 0.0
        self.nit_t = rand(5, 11)
        self.rank = 0
        self.label = None


class Obj:
    def __init__(self, t, x, y, r, pts=None, rot=0.0, ph=0.0):
        self.t = t
        self.x = x
        self.y = y
        self.r = r
        self.pts = pts
        self.rot = rot
        self.ph = ph
        self.dead = False


# particle: [x, y, vx, vy, life, maxlife, size, kind]
def compact(arr, dt, drag):
    d = drag ** dt if drag else 1.0
    out = []
    for p in arr:
        p[4] -= dt
        if p[4] <= 0:
            continue
        p[0] += p[2] * dt
        p[1] += p[3] * dt
        if drag:
            p[2] *= d
            p[3] *= d
        out.append(p)
    return out


# ---------------------------------------------------------------- oyun
class Game:
    def __init__(self):
        try:
            pygame.mixer.pre_init(22050, -16, 1, 512)
        except Exception:
            pass
        pygame.init()
        pygame.display.set_caption("Dalgakıran")
        self.screen = pygame.display.set_mode((1100, 720), pygame.RESIZABLE)
        self.clock = pygame.time.Clock()
        self.fullscreen = False

        self.snd = {}
        self.muted = False
        try:
            pygame.mixer.set_num_channels(16)
            self.snd = make_sounds()
        except Exception:
            self.snd = {}

        self._fonts = {}
        self.best = load_best()
        self.ci = 0
        self.state = "menu"
        self.paused = False
        self.show_res = False
        self.T = 0.0
        self.K = dict(left=False, right=False, fire=False, nitro=False)
        self.toast_txt = ""
        self.toast_t = 0.0
        self.buttons = []
        self.big = ""

        self.resize(*self.screen.get_size())
        self.build(0, True)
        for _ in range(240):
            self.step(1 / 60)

    # ---------- fonts / text
    def font(self, size, display=False):
        key = (size, display)
        if key not in self._fonts:
            names = "impact,arialblack,dejavusanscondensedbold,dejavusans,arial" if display else \
                "arialnarrow,dejavusanscondensed,liberationsansnarrow,segoeui,arial"
            self._fonts[key] = pygame.font.SysFont(names, size, bold=not display)
        return self._fonts[key]

    def text(self, s, f, col, pos, anchor="topleft", shadow=True, surf=None):
        surf = surf or self.screen
        img = f.render(s, True, col)
        r = img.get_rect(**{anchor: pos})
        if shadow:
            surf.blit(f.render(s, True, INK), r.move(1, 2))
        surf.blit(img, r)
        return r

    # ---------- layout
    def resize(self, w, h):
        self.W = max(320, w)
        self.H = max(320, h)
        self.S = clamp(min(self.W / 540, self.H / 880), .4, 1.3)
        self.ANCH = .72
        self._bg_cache = {}
        # vignette
        sw, sh = 64, 40
        v = pygame.Surface((sw, sh), pygame.SRCALPHA)
        for yy in range(sh):
            for xx in range(sw):
                dx = (xx + .5) / sw - .5
                dy = ((yy + .5) / sh - .55) * (self.H / self.W)
                d = math.hypot(dx, dy) * 2
                a = clamp((d - .5) / .9, 0, 1)
                v.set_at((xx, yy), (4, 20, 29, int(a * 110)))
        self.vignette = pygame.transform.smoothscale(v, (self.W, self.H))
        g = pygame.Surface((1, 64), pygame.SRCALPHA)
        for yy in range(64):
            g.set_at((0, yy), (255, 140, 80, int(66 * max(0, 1 - yy / 45))))
        self.glow = pygame.transform.smoothscale(g, (self.W, self.H))
        row = pygame.Surface((self.W, 1), pygame.SRCALPHA)
        narrow = self.W < 680
        for xx in range(self.W):
            if narrow:
                a = 220
            elif xx < 400:
                a = lerp(240, 209, xx / 400)
            else:
                a = lerp(209, 0, min(1, (xx - 400) / 360))
            row.set_at((xx, 0), (4, 20, 29, int(a)))
        self.menu_shade = pygame.transform.scale(row, (self.W, self.H))
        self.dim = pygame.Surface((self.W, self.H), pygame.SRCALPHA)
        self.dim.fill((4, 20, 29, 158))

    def bg(self):
        pal = self.C["pal"]
        key = self.C["id"]
        if key not in self._bg_cache:
            col = pygame.Surface((1, 64))
            for yy in range(64):
                col.set_at((0, yy), mix(pal["far"], pal["near"], yy / 63))
            self._bg_cache[key] = pygame.transform.smoothscale(col, (self.W, self.H))
        return self._bg_cache[key]

    def water_at(self, sy):
        pal = self.C["pal"]
        return mix(pal["far"], pal["near"], sy / self.H)

    # ---------- course geometry
    def ramp(self, y):
        t = clamp((y - 600) / 2200, 0, 1)
        return t * t * (3 - 2 * t)

    def cx(self, y):
        C = self.C
        return self.ramp(y) * (C["a1"] * math.sin(y * C["f1"] + self.p1) + C["a2"] * math.sin(y * C["f2"] + self.p2))

    def hw(self, y):
        return self.C["w0"] + self.C["w1"] * math.sin(y * .0019 + self.p3)

    def edge_l(self, y):
        return self.cx(y) - self.hw(y) + 9 * math.sin(y * .013 + 1.3) + 5 * math.sin(y * .031 + .4)

    def edge_r(self, y):
        return self.cx(y) + self.hw(y) + 9 * math.sin(y * .0139 + 2.1) + 5 * math.sin(y * .033 + 1.7)

    def out_l(self, y):
        return self.edge_l(y) - (230 + 70 * math.sin(y * .0041 + 2) + 35 * math.sin(y * .0113))

    def out_r(self, y):
        return self.edge_r(y) + (230 + 70 * math.sin(y * .0037 + 4) + 35 * math.sin(y * .0127 + 1))

    # ---------- setup
    def build(self, i, attract):
        self.ci = i
        C = self.C = COURSES[i]
        r = random.Random(C["seed"])
        self.p1, self.p2, self.p3 = r.random() * TAU, r.random() * TAU, r.random() * TAU
        self.objs, self.shells, self.wake, self.fx, self.pops = [], [], [], [], []
        self.kills = 0
        self.race_t = 0.0
        self.shake = 0.0
        self.go_t = 0.0
        self.big = ""
        self.show_res = False
        y = 1500.0
        while y < C["length"] - 700:
            y += 150 + r.random() * 150
            k = r.random()
            u = r.random() * 2 - 1
            hw = self.hw(y) - 58
            x = self.cx(y) + u * hw
            a = .2 * C["rocks"]
            b = a + .18 * C["mines"]
            if k < a:
                pts = [.72 + r.random() * .42 for _ in range(8)]
                self.objs.append(Obj("rock", x, y, 15 + r.random() * 13, pts=pts, rot=r.random() * TAU))
            elif k < b:
                self.objs.append(Obj("mine", x, y, 13, ph=r.random() * TAU))
            elif k < b + .1:
                self.objs.append(Obj("nitro", x, y, 15))
            elif k < b + .155:
                self.objs.append(Obj("fix", x, y, 15))
            elif k < b + .19:
                self.objs.append(Obj("shield", x, y, 15))
            elif k < b + .27:
                self.objs.append(Obj("strip", self.cx(y) + u * (hw - 30), y, 0))
        self.boats = []
        for j, (name, col) in enumerate(RIVALS):
            bt = Boat(name, col, False)
            bt.x = 62.0 if j % 2 else -62.0
            bt.y = 330.0 - (j // 2) * 95
            bt.base = VMAX * lerp(C["rv"][1], C["rv"][0], j / 4) * (.99 + r.random() * .02)
            bt.vmax = bt.base
            bt.look = 190 + r.random() * 150
            bt.lane = bt.x / 200
            bt.lane_t = 2 + r.random() * 2
            self.boats.append(bt)
        P = self.P = Boat("Sen", BUOY, True)
        P.x, P.y = 62.0, 140.0
        self.boats.append(P)
        if attract:
            P.ai = True
            P.vmax = VMAX * .93
            self.state = "menu"
        else:
            self.state = "count"
            self.count_t = 3.2
            self.last_count = 4
        self.camx, self.camy = P.x, P.y
        self.paused = False

    # ---------- audio
    def sfx(self, name, v=1.0):
        if self.muted or self.state == "menu" or v < .03 or name not in self.snd:
            return
        ch = self.snd[name].play()
        if ch:
            ch.set_volume(clamp(v, 0, 1))

    def near(self, x, y):
        return clamp(1 - math.hypot(x - self.P.x, y - self.P.y) / 700, 0, 1)

    # ---------- effects
    def explode(self, x, y, big):
        fx = self.fx
        fx.append([x, y, 0, 0, .5, .5, 90 if big else 50, "ring"])
        for _ in range(26 if big else 12):
            a, sp = rand(0, TAU), rand(40, 260 if big else 170)
            fx.append([x, y, math.sin(a) * sp, math.cos(a) * sp, rand(.3, .7), .7, rand(5, 13 if big else 8), "fire"])
        for _ in range(10 if big else 4):
            a, sp = rand(0, TAU), rand(10, 70)
            fx.append([x, y, math.sin(a) * sp, math.cos(a) * sp, rand(.8, 1.5), 1.5, rand(9, 16), "smoke"])
        for _ in range(14 if big else 6):
            a, sp = rand(0, TAU), rand(80, 280)
            fx.append([x, y, math.sin(a) * sp, math.cos(a) * sp, rand(.3, .6), .6, rand(2, 4), "splash"])

    def spark(self, x, y, n):
        for _ in range(n):
            a, sp = rand(0, TAU), rand(60, 220)
            self.fx.append([x, y, math.sin(a) * sp, math.cos(a) * sp, rand(.12, .3), .3, rand(2, 4), "fire"])

    def splash(self, x, y, n):
        for _ in range(n):
            a, sp = rand(0, TAU), rand(40, 160)
            self.fx.append([x, y, math.sin(a) * sp, math.cos(a) * sp, rand(.25, .5), .5, rand(2, 4), "splash"])

    def pop(self, x, y, txt, col):
        self.pops.append([x, y, txt, col, 1.1])

    def toast(self, txt):
        self.toast_txt = txt
        self.toast_t = 1.7

    # ---------- combat
    def damage(self, b, amt, by):
        if b.inv > 0 or b.shield > 0 or b.sunk > 0 or b.fin:
            return
        b.hull -= amt
        b.flash = .14
        if b.player and not b.ai:
            self.shake = min(1, self.shake + amt / 30)
            self.sfx("hurt")
        if b.hull <= 0:
            b.hull = 0
            b.sunk = 2.4 if b.player else 3.2
            b.nit_on = False
            self.explode(b.x, b.y, True)
            self.sfx("boom", 1 if b.player else self.near(b.x, b.y))
            if b.player and not b.ai:
                self.toast("Gövde delindi, onarılıyor")
            elif by is not None and by.player and not by.ai and self.state != "menu":
                self.kills += 1
                self.toast(b.name + " batırıldı")

    def explode_mine(self, o, by):
        o.dead = True
        self.explode(o.x, o.y, True)
        self.sfx("boom", max(.25, self.near(o.x, o.y)))
        for b in self.boats:
            d = math.hypot(b.x - o.x, b.y - o.y)
            if d < 95:
                self.damage(b, 34 * (1 - d / 130), by)

    def shoot(self, b, direction):
        me = b.player and not b.ai
        b.fire_cd = .2 if me else rand(.9, 1.5)
        sp = 860 + b.v
        sx, sy = math.sin(direction), math.cos(direction)
        self.shells.append(dict(x=b.x + sx * 36, y=b.y + sy * 36, vx=sx * sp, vy=sy * sp, l=.7, own=b, dmg=12 if me else 6))
        self.fx.append([b.x + sx * 38, b.y + sy * 38, sx * 60, sy * 60, .1, .1, 7, "fire"])
        self.sfx("shot", 1 if b.player else self.near(b.x, b.y) * .5)

    # ---------- boats
    def ai(self, b, dt):
        b.lane_t -= dt
        if b.lane_t <= 0:
            b.lane = rand(-.62, .62)
            b.lane_t = rand(1.5, 4)
        yy = b.y + 130
        tx = self.cx(yy) + b.lane * (self.hw(yy) - 45)
        best_d = 1e9
        for o in self.objs:
            if o.dead or (o.t != "rock" and o.t != "mine"):
                continue
            dy = o.y - b.y
            if dy < -10 or dy > b.look:
                continue
            dx = o.x - b.x
            cl = o.r + 34
            if abs(dx) < cl and dy < best_d:
                best_d = dy
                tx = o.x + (-1 if dx > 0 else 1) * (cl + 22)
        for o in self.boats:
            if o is b or o.sunk > 0:
                continue
            dy, dx = o.y - b.y, o.x - b.x
            if 0 < dy < 120 and abs(dx) < 34:
                tx += (-1 if dx > 0 else 1) * 46
        tx = clamp(tx, self.edge_l(yy) + 38, self.edge_r(yy) - 38)
        slope = (self.cx(b.y + 70) - self.cx(b.y - 70)) / 140
        at = clamp(math.atan(slope) + clamp((tx - b.x) * .011, -.5, .5), -.72, .72)
        b.a += (at - b.a) * min(1, 5 * dt)
        b.nit_t -= dt
        if b.nit_t <= 0:
            if b.nitro > 45:
                b.ai_nit = 1.4
            b.nit_t = rand(6, 13)
        if b.ai_nit > 0:
            b.ai_nit -= dt
        armed = (self.state == "race" and self.race_t > 3) or (self.state == "menu" and self.T > 3)
        if armed and not b.fin and b.fire_cd <= 0:
            bt, bd = None, 1e9
            for o in self.boats:
                if o is b or o.sunk > 0 or o.fin or o.inv > 0:
                    continue
                dy, dx = o.y - b.y, o.x - b.x
                if dy < 70 or dy > 500:
                    continue
                an = math.atan2(dx, dy)
                if abs(an - b.a) < .3 and dy < bd:
                    bd, bt = dy, an
            if bt is not None:
                if random.random() < self.C["aggr"]:
                    self.shoot(b, bt + rand(-.06, .06))
                else:
                    b.fire_cd = rand(.4, .9)

    def shore(self, b):
        if b.hit_cd <= 0:
            b.hit_cd = .5
            b.v *= .6
            self.splash(b.x, b.y, 6)
            if b.player and not b.ai:
                self.damage(b, 6, None)
                self.sfx("hit")

    def step_boat(self, b, dt):
        b.fire_cd -= dt
        b.hit_cd -= dt
        if b.inv > 0:
            b.inv -= dt
        if b.shield > 0:
            b.shield -= dt
        if b.flash > 0:
            b.flash -= dt
        if b.sunk > 0:
            b.sunk -= dt
            b.v *= .08 ** dt
            b.x += math.sin(b.a) * b.v * dt
            b.y += math.cos(b.a) * b.v * dt
            if random.random() < dt * 14:
                self.fx.append([b.x + rand(-8, 8), b.y + rand(-12, 12), rand(-12, 12), rand(-12, 12), 1.1, 1.1, rand(7, 12), "smoke"])
            if b.sunk <= 0:
                b.hull = b.max
                b.inv = 2
                b.v = 130
                b.a = 0
            return

        moving = self.state != "count"
        K = self.K
        if b.ai:
            if moving:
                self.ai(b, dt)
            nit = b.ai_nit > 0
        else:
            st = (1 if K["right"] else 0) - (1 if K["left"] else 0)
            if st:
                b.a += st * 2.7 * dt
            else:
                b.a -= math.copysign(min(abs(b.a), 1.9 * dt), b.a)
            b.a = clamp(b.a, -.75, .75)
            nit = K["nitro"] and moving
            if K["fire"] and moving and b.fire_cd <= 0:
                direction, bd = b.a, .17
                for o in self.boats:
                    if o is b or o.sunk > 0:
                        continue
                    dy, dx = o.y - b.y, o.x - b.x
                    if dy < 30 or dy > 650:
                        continue
                    dd = abs(math.atan2(dx, dy) - b.a)
                    if dd < bd:
                        bd = dd
                        direction = math.atan2(dx, dy)
                self.shoot(b, direction)

        if not b.player:
            if self.state == "menu":
                b.vmax = b.base
            else:
                rb = clamp((self.P.y - b.y) / 1400, -1, 1)
                b.vmax = b.base * (1 + (.1 * rb if rb > 0 else .07 * rb))
        nit = nit and b.nitro > 0 and not b.fin
        if nit and not b.nit_on and b.player and not b.ai:
            self.sfx("nitro")
        b.nit_on = nit
        if nit:
            b.nitro = max(0, b.nitro - 30 * dt)
        else:
            b.nitro = min(100, b.nitro + 3 * dt)
        mult = 1.4 if nit else 1.0
        if b.boost > 0:
            b.boost -= dt
            mult = max(mult, 1.28) + (.12 if nit else 0)
        cap = b.vmax * mult * (1 - .1 * abs(b.a) / .75)
        if b.fin:
            cap = 130
        if not moving:
            cap = 0
        if b.v < cap:
            b.v = min(cap, b.v + (380 if mult > 1 else 150) * dt)
        else:
            b.v = max(cap, b.v - 220 * dt)
        b.x += math.sin(b.a) * b.v * dt
        b.y += math.cos(b.a) * b.v * dt

        l, r = self.edge_l(b.y) + 15, self.edge_r(b.y) - 15
        if b.x < l:
            b.x = l
            b.a = max(b.a, .22)
            self.shore(b)
        elif b.x > r:
            b.x = r
            b.a = min(b.a, -.22)
            self.shore(b)

        me = b.player and not b.ai
        for o in self.objs:
            if o.dead:
                continue
            dy = o.y - b.y
            if dy > 110 or dy < -110:
                continue
            dx = o.x - b.x
            if o.t == "strip":
                if abs(dx) < 36 and abs(dy) < 78:
                    if b.boost <= 0 and me:
                        self.sfx("nitro")
                    b.boost = 1.3
                continue
            d = math.hypot(dx, dy)
            if o.t == "rock":
                if 0 < d < o.r + 15:
                    nx, ny = -dx / d, -dy / d
                    b.x = o.x + nx * (o.r + 16)
                    b.y = o.y + ny * (o.r + 16)
                    if b.hit_cd <= 0:
                        b.hit_cd = .6
                        b.v *= .4
                        self.splash(b.x, b.y, 8)
                        self.damage(b, 16 if b.player else 9, None)
                        if me:
                            self.sfx("hit")
            elif o.t == "mine":
                if d < 27:
                    self.explode_mine(o, None)
            elif d < 32:
                o.dead = True
                if o.t == "nitro":
                    b.nitro = min(100, b.nitro + 50)
                    if not b.player:
                        b.ai_nit = 1.2
                elif o.t == "fix":
                    b.hull = min(b.max, b.hull + 35)
                else:
                    b.shield = 6
                if me:
                    self.sfx("pick")
                    if o.t == "nitro":
                        self.pop(o.x, o.y, "+NİTRO", SUN)
                    elif o.t == "fix":
                        self.pop(o.x, o.y, "+ONARIM", KELP)
                    else:
                        self.pop(o.x, o.y, "KALKAN", SKY)
                self.splash(o.x, o.y, 6)

        if b.v > 40 and abs(b.y - self.camy) < 1400:
            b.wk += dt * (b.v / VMAX)
            while b.wk > .03:
                b.wk -= .03
                sx = b.x - math.sin(b.a) * 31
                sy = b.y - math.cos(b.a) * 31
                px, py = math.cos(b.a), -math.sin(b.a)
                for s in (-1, 1):
                    sp = rand(26, 54)
                    self.wake.append([sx + px * s * 7, sy + py * s * 7, px * s * sp, py * s * sp, 1.35, 1.35, rand(3, 5), "w"])
                self.wake.append([sx + rand(-4, 4), sy + rand(-4, 4), rand(-8, 8), rand(-8, 8), .9, .9, rand(5, 8), "w"])
                if b.nit_on or b.boost > 0:
                    self.fx.append([sx + rand(-6, 6), sy, -math.sin(b.a) * 120 + rand(-20, 20), -math.cos(b.a) * 120, .22, .22, rand(4, 7), "jet"])

    def rank_of(self, b):
        r = 1
        for o in self.boats:
            if o is b:
                continue
            if o.fin:
                if not b.fin or o.fin_t < b.fin_t:
                    r += 1
            elif not b.fin and o.y > b.y:
                r += 1
        return r

    # ---------- simulation
    def step(self, dt):
        self.T += dt
        if self.state == "count":
            self.count_t -= dt
            n = math.ceil(self.count_t)
            if n != self.last_count and 0 < n <= 3:
                self.last_count = n
                self.big = str(n)
                self.sfx("beep")
            if self.count_t <= 0:
                self.state = "race"
                self.go_t = .9
                self.big = "BAŞLA!"
                self.sfx("go")
        elif self.state == "race":
            self.race_t += dt
        if self.go_t > 0:
            self.go_t -= dt
            if self.go_t <= 0:
                self.big = ""
        if self.shake > 0:
            self.shake = max(0, self.shake - dt * 2.5)
        if self.toast_t > 0:
            self.toast_t -= dt

        for b in self.boats:
            self.step_boat(b, dt)
        bs = self.boats
        for i in range(len(bs)):
            for j in range(i + 1, len(bs)):
                a, b = bs[i], bs[j]
                if a.sunk > 0 or b.sunk > 0:
                    continue
                dx, dy = b.x - a.x, b.y - a.y
                d2 = dx * dx + dy * dy
                if 0 < d2 < 1156:
                    d = math.sqrt(d2)
                    ov = (34 - d) / 2
                    nx, ny = dx / d, dy / d
                    a.x -= nx * ov
                    a.y -= ny * ov
                    b.x += nx * ov
                    b.y += ny * ov
                    (a if dy > 0 else b).v *= .985

        keep = []
        for s in self.shells:
            s["l"] -= dt
            if s["l"] <= 0:
                continue
            s["x"] += s["vx"] * dt
            s["y"] += s["vy"] * dt
            gone = False
            if s["x"] < self.edge_l(s["y"]) or s["x"] > self.edge_r(s["y"]):
                self.splash(s["x"], s["y"], 4)
                gone = True
            if not gone:
                for b in self.boats:
                    if b is s["own"] or b.sunk > 0:
                        continue
                    if abs(b.x - s["x"]) < 20 and abs(b.y - s["y"]) < 30:
                        self.spark(s["x"], s["y"], 7)
                        if b.shield <= 0 and b.inv <= 0:
                            self.sfx("hit", 1 if b.player else self.near(b.x, b.y) * .6)
                        self.damage(b, s["dmg"], s["own"])
                        gone = True
                        break
            if not gone:
                for o in self.objs:
                    if o.dead or (o.t != "rock" and o.t != "mine") or abs(o.y - s["y"]) > 60:
                        continue
                    if math.hypot(o.x - s["x"], o.y - s["y"]) < o.r + 6:
                        if o.t == "mine":
                            self.explode_mine(o, s["own"])
                        else:
                            self.spark(s["x"], s["y"], 5)
                        gone = True
                        break
            if not gone:
                keep.append(s)
        self.shells = keep
        self.wake = compact(self.wake, dt, .35)
        if len(self.wake) > 1100:
            self.wake = self.wake[-1100:]
        self.fx = compact(self.fx, dt, .2)
        pk = []
        for p in self.pops:
            p[4] -= dt
            p[1] += 40 * dt
            if p[4] > 0:
                pk.append(p)
        self.pops = pk

        P = self.P
        for b in self.boats:
            if not b.fin and b.y >= self.C["length"]:
                b.fin = True
                b.fin_t = self.race_t
                if b.player and self.state == "race":
                    P.rank = self.rank_of(P)
                    self.state = "done"
                    self.done_t = 1.7
                    P.ai = True
                    self.sfx("win")
        if self.state == "done" and not self.show_res:
            self.done_t -= dt
            if self.done_t <= 0:
                self.finish()
        if self.state == "menu" and P.y > self.C["length"] - 1800:
            self.build(self.ci, True)

        wide = self.W / self.S > 760
        if wide:
            tx = P.x * .5 + self.cx(P.y + 250) * .5
        else:
            tx = P.x * .82 + self.cx(P.y + 200) * .18
        self.camx += (tx - self.camx) * min(1, 4 * dt)
        self.camy = P.y

    def finish(self):
        P, C = self.P, self.C
        r, t = P.rank, P.fin_t
        old = self.best.get(C["id"])
        rec = not old or t < old["t"]
        if rec:
            self.best[C["id"]] = dict(t=t, r=r)
        elif r < old["r"]:
            self.best[C["id"]]["r"] = r
        save_best(self.best)
        self.res = dict(rank=r, time=t, rec=rec, kills=self.kills)
        self.show_res = True

    # ---------- drawing helpers
    def w2s(self, x, y):
        return (self.ox + x * self.S, self.oy - y * self.S)

    def poly_local(self, pts, bx, by, ang):
        c, s, S = math.cos(ang), math.sin(ang), self.S
        return [(int(bx + (x * c - y * s) * S), int(by + (x * s + y * c) * S)) for x, y in pts]

    def fcircle(self, x, y, r, col):
        r = int(r)
        if r < 1:
            r = 1
        x, y = int(x), int(y)
        if -50 < x < self.W + 50 and -50 < y < self.H + 50:
            gfx.filled_circle(self.screen, x, y, r, col)

    def fpoly(self, pts, col, aa=False):
        if len(pts) < 3:
            return
        if len(col) == 4 and col[3] < 255:
            gfx.filled_polygon(self.screen, pts, col)
        else:
            pygame.draw.polygon(self.screen, col[:3], pts)
        if aa:
            gfx.aapolygon(self.screen, pts, col)

    def ring(self, x, y, r, col, w=2):
        x, y = int(x), int(y)
        for k in range(max(1, int(w))):
            rr = int(r) + k
            if rr > 0:
                gfx.aacircle(self.screen, x, y, rr, col)

    # ---------- world rendering
    def draw_boat(self, b):
        sx, sy = self.w2s(b.x, b.y)
        S = self.S
        if b.shield > 0 or b.inv > 0:
            if b.shield > 0:
                al = .55 + .25 * math.sin(self.T * 8)
                self.fcircle(sx, sy, 42 * S, (143, 227, 255, 30))
                self.ring(sx, sy, 42 * S, rgba(SKY, al), 3)
            else:
                self.ring(sx, sy, 42 * S, (242, 251, 255, 90), 2)
        ang = b.a
        if b.sunk > 0:
            ang += .35 * math.sin(self.T * 3 + b.x)
        pl = lambda pts: self.poly_local(pts, sx, sy, ang)
        self.fpoly(pl(HULL_SHADOW), (3, 22, 34, 86))
        for e in ENGINES:
            self.fpoly(pl(e), (24, 36, 44))
        hull = pl(HULL)
        self.fpoly(hull, (141, 151, 156) if b.sunk > 0 else (246, 250, 252), aa=True)
        pygame.draw.lines(self.screen, b.color, True, hull, max(1, round(2.6 * S)))
        self.fpoly(pl(HULL_DECK), (123, 133, 138) if b.sunk > 0 else (223, 232, 236))
        self.fpoly(pl(SCREEN_GLASS), (16, 34, 46), aa=True)
        self.fpoly(pl(COCKPIT), b.color)
        self.fpoly(pl(COCKPIT_HI), (255, 255, 255, 76))
        self.fpoly(pl(REAR_DECK), (201, 160, 106))
        if b.flash > 0:
            self.fpoly(hull, (255, 255, 255, 178))

    def draw_obj(self, o):
        sx, sy = self.w2s(o.x, o.y)
        S, T = self.S, self.T
        pal = self.C["pal"]
        if o.t == "rock":
            al = .4 + .15 * math.sin(T * 2 + o.x)
            self.ring(sx, sy, (o.r + 5 + 1.6 * math.sin(T * 1.7 + o.y)) * S, (255, 255, 255, int(al * 255)), 3)
            pts = []
            pts2 = []
            for j in range(8):
                a = j / 8 * TAU + o.rot
                q = o.r * o.pts[j]
                pts.append((int(sx + math.cos(a) * q * S), int(sy + math.sin(a) * q * S)))
                q2 = q * .55
                ox_, oy_ = -3 * math.cos(o.rot) + 3 * math.sin(o.rot), -3 * math.sin(o.rot) - 3 * math.cos(o.rot)
                pts2.append((int(sx + (math.cos(a) * q2 + ox_) * S), int(sy + (math.sin(a) * q2 + oy_) * S)))
            self.fpoly(pts, pal["rock"], aa=True)
            self.fpoly(pts2, pal["rock2"])
        elif o.t == "mine":
            sy += 1.5 * math.sin(T * 2.4 + o.ph) * S
            self.fcircle(sx + 3 * S, sy + 5 * S, 12 * S, (3, 22, 34, 76))
            for j in range(8):
                a = j / 8 * TAU + .2
                pygame.draw.line(self.screen, (13, 26, 33), (sx + math.cos(a) * 8 * S, sy + math.sin(a) * 8 * S),
                                 (sx + math.cos(a) * 15 * S, sy + math.sin(a) * 15 * S), max(1, round(3 * S)))
            self.fcircle(sx, sy, 10.5 * S, (29, 45, 55))
            self.fcircle(sx - 3 * S, sy - 3 * S, 4 * S, (255, 255, 255, 46))
            on = math.sin(T * 6 + o.ph) > 0
            if on:
                self.fcircle(sx, sy, 9 * S, (255, 59, 59, 64))
            self.fcircle(sx, sy, 3.4 * S, (255, 59, 59) if on else (107, 20, 20))
        elif o.t == "strip":
            for k in range(3):
                u = (T * 1.4 + k / 3) % 1
                yy = u * 150 - 75
                al = math.sin(u * math.pi) * .75
                col = mix(self.water_at(sy), KELP, al)
                w = max(2, round(7 * S))
                p1 = (sx - 26 * S, sy + (-yy + 13) * S)
                p2 = (sx, sy + (-yy - 13) * S)
                p3 = (sx + 26 * S, sy + (-yy + 13) * S)
                pygame.draw.lines(self.screen, col, False, [p1, p2, p3], w)
                for p in (p1, p2, p3):
                    pygame.draw.circle(self.screen, col, (int(p[0]), int(p[1])), w // 2)
        else:
            col = SUN if o.t == "nitro" else FOAM if o.t == "fix" else SKY
            pu = (T * 1.2 + o.x * .01) % 1
            self.ring(sx, sy, (14 + pu * 14) * S, rgba(col, .6 * (1 - pu)), 2)
            sy += 1.5 * math.sin(T * 2.2 + o.x) * S
            self.fcircle(sx + 3 * S, sy + 5 * S, 14 * S, (3, 22, 34, 76))
            self.fcircle(sx, sy, 14 * S, col)
            self.ring(sx, sy, 14 * S, INK, 2)
            s = S
            if o.t == "nitro":
                pts = [(2, -9), (-6, 1.5), (-1, 1.5), (-2.5, 9), (6, -2), (1, -2)]
                self.fpoly([(int(sx + x * s), int(sy + y * s)) for x, y in pts], INK)
            elif o.t == "fix":
                g = (22, 163, 107)
                pygame.draw.rect(self.screen, g, (sx - 2.8 * s, sy - 8 * s, 5.6 * s, 16 * s))
                pygame.draw.rect(self.screen, g, (sx - 8 * s, sy - 2.8 * s, 16 * s, 5.6 * s))
            else:
                pts = [(0, -8), (7, -5), (7, 1), (5, 5), (0, 9), (-5, 5), (-7, 1), (-7, -5)]
                self.fpoly([(int(sx + x * s), int(sy + y * s)) for x, y in pts], INK)

    def render_world(self):
        scr = self.screen
        W, H, S, T = self.W, self.H, self.S, self.T
        pal = self.C["pal"]
        an = H * self.ANCH
        scr.blit(self.bg(), (0, 0))
        shx = shy = 0.0
        if self.shake > 0:
            shx = rand(-1, 1) * self.shake * 12
            shy = rand(-1, 1) * self.shake * 12
        self.ox = W / 2 - self.camx * S + shx
        self.oy = an + self.camy * S + shy
        ox, oy = self.ox, self.oy
        y0 = self.camy - (H - an) / S - 70
        y1 = self.camy + an / S + 70
        x0 = self.camx - W / 2 / S - 70
        x1 = self.camx + W / 2 / S + 70

        st = 28
        ys = []
        y = math.floor(y0 / st) * st
        while y <= y1 + st:
            ys.append(y)
            y += st
        sides = [([self.edge_l(y) for y in ys], [self.out_l(y) for y in ys], -1),
                 ([self.edge_r(y) for y in ys], [self.out_r(y) for y in ys], 1)]

        def poly(sd, d):
            inn, out, sg = sd
            pts = [(int(ox + (inn[i] + sg * d) * S), int(oy - ys[i] * S)) for i in range(len(ys))]
            pts += [(int(ox + (out[i] - sg * d) * S), int(oy - ys[i] * S)) for i in range(len(ys) - 1, -1, -1)]
            return pts

        for sd in sides:
            gfx.filled_polygon(scr, poly(sd, -40), pal["shallow"])
            gfx.filled_polygon(scr, poly(sd, -18), pal["shallow"])

        # glints
        gs = 115
        gl = pal["glint"]
        for gx in range(math.floor(x0 / gs), math.floor(x1 / gs) + 1):
            for gy in range(math.floor(y0 / gs), math.floor(y1 / gs) + 1):
                h = hsh(gx * 7.13 + gy * 3.71)
                h2 = hsh(gx * 1.9 + gy * 9.3 + 4)
                px, py = (gx + h) * gs, (gy + h2) * gs
                al = .07 + .22 * max(0, math.sin(T * 1.5 + h * 40))
                sx, sy = ox + px * S, oy - py * S
                col = mix(self.water_at(sy), gl, al)
                pygame.draw.lines(scr, col, False, [(sx - 10 * S, sy), (sx, sy - 3 * S), (sx + 10 * S, sy)], max(1, round(2 * S)))

        # start line + finish
        sl, sr = self.w2s(self.edge_l(380), 380), self.w2s(self.edge_r(380), 380)
        gfx.box(scr, pygame.Rect(int(sl[0]), int(sl[1] - 2 * S), int(sr[0] - sl[0]), max(2, int(4 * S))), (242, 251, 255, 128))
        L = self.C["length"]
        if y0 < L < y1 + 40:
            xl, xr = self.edge_l(L), self.edge_r(L)
            x = xl
            i = 0
            while x < xr:
                for rr in range(2):
                    col = (11, 26, 34) if (i + rr) % 2 else FOAM
                    p = self.w2s(x, L + 28 - rr * 14)
                    pygame.draw.rect(scr, col, (p[0], p[1], math.ceil(min(14, xr - x) * S), math.ceil(14 * S)))
                x += 14
                i += 1
        for o in self.objs:
            if not o.dead and o.t == "strip" and y0 < o.y < y1:
                self.draw_obj(o)

        # wake
        for p in self.wake:
            if p[1] < y0 or p[1] > y1:
                continue
            u = p[4] / p[5]
            self.fcircle(ox + p[0] * S, oy - p[1] * S, p[6] * (1 + (1 - u) * 2) * S, (255, 255, 255, int(u * 128)))

        # land
        for sd in sides:
            gfx.filled_polygon(scr, poly(sd, -3 + 1.5 * math.sin(T * 1.3)), (255, 255, 255, 150))
            pygame.draw.polygon(scr, pal["sand"], poly(sd, 0))
            pygame.draw.polygon(scr, pal["grass"], poly(sd, 20))
            pygame.draw.polygon(scr, pal["forest"], poly(sd, 46))
        for k in range(math.floor(y0 / 70), math.floor(y1 / 70) + 1):
            for s in range(2):
                for j in range(3):
                    n = k * 13.37 + s * 5.1 + j * 1.7
                    y = (k + hsh(n)) * 70
                    a = self.edge_r(y) if s else self.edge_l(y)
                    bb = self.out_r(y) if s else self.out_l(y)
                    sg = 1 if s else -1
                    xa, xb = a + sg * 56, bb - sg * 56
                    if (xb - xa) * sg < 10:
                        continue
                    x = lerp(xa, xb, hsh(n + 9.2))
                    r = 9 + hsh(n + 3.3) * 9
                    sx, sy = ox + x * S, oy - y * S
                    self.fcircle(sx + 4 * S, sy + 5 * S, r * S, (3, 22, 34, 56))
                    self.fcircle(sx, sy, r * S, pal["tree"])
                    self.fcircle(sx - r * .25 * S, sy - r * .25 * S, r * .55 * S, pal["tree2"])

        # channel buoys
        for k in range(max(1, math.floor(y0 / 360)), math.floor(y1 / 360) + 1):
            y = k * 360
            bob = 1.2 * math.sin(T * 2 + k) * S
            for bx, col in ((self.edge_l(y) + 24, (226, 59, 59)), (self.edge_r(y) - 24, (34, 165, 91))):
                sx, sy = self.w2s(bx, y)
                self.fcircle(sx + 3 * S, sy + 4 * S + bob, 7.5 * S, (3, 22, 34, 76))
                self.fcircle(sx, sy + bob, 7.5 * S, col)
                self.fcircle(sx, sy + bob, 2.8 * S, FOAM)

        for o in self.objs:
            if not o.dead and o.t != "strip" and y0 < o.y < y1:
                self.draw_obj(o)

        # shells
        for s in self.shells:
            m = math.hypot(s["vx"], s["vy"]) or 1
            dx, dy = s["vx"] / m * 16, s["vy"] / m * 16
            a = self.w2s(s["x"], s["y"])
            b = self.w2s(s["x"] - dx, s["y"] - dy)
            pygame.draw.line(scr, (255, 170, 60), a, b, max(2, round(6 * S)))
            pygame.draw.line(scr, (255, 243, 196), a, b, max(1, round(3 * S)))

        for b in sorted(self.boats, key=lambda q: -q.y):
            if y0 < b.y < y1:
                self.draw_boat(b)

        # effects
        for p in self.fx:
            if p[1] < y0 or p[1] > y1:
                continue
            u = p[4] / p[5]
            sx, sy = ox + p[0] * S, oy - p[1] * S
            k = p[7]
            if k == "smoke":
                self.fcircle(sx, sy, p[6] * (1.8 - u * .8) * S, (42, 50, 56, int(u * 115)))
            elif k == "splash":
                self.fcircle(sx, sy, p[6] * S, (255, 255, 255, int(u * 230)))
            elif k == "ring":
                self.ring(sx, sy, (p[6] * (1 - u) + 8) * S, (255, 255, 255, int(u * 204)), 4 * u + 1)
            elif k == "fire":
                col = (255, 241, 176) if u > .6 else (255, 157, 46) if u > .3 else (226, 68, 27)
                self.fcircle(sx, sy, p[6] * (.5 + u * .7) * S, rgba(col, min(1, u * 1.3)))
            elif k == "jet":
                col = (255, 246, 201) if u > .5 else (255, 181, 58)
                self.fcircle(sx, sy, (p[6] * u + 1) * S, rgba(col, u * .8))

        # labels, pops
        if self.state != "menu":
            f = self.font(15)
            for b in self.boats:
                if b.player or not (y0 < b.y < y1):
                    continue
                sx, sy = self.w2s(b.x, b.y)
                sy -= 42 * S + 8
                pygame.draw.rect(scr, (4, 20, 29), (sx - 18, sy + 3, 36, 4))
                pygame.draw.rect(scr, FLARE if b.sunk > 0 else b.color, (sx - 18, sy + 3, int(36 * b.hull / b.max), 4))
                if b.label is None:
                    b.label = (f.render(b.name, True, FOAM), f.render(b.name, True, INK))
                img, sh = b.label
                r = img.get_rect(midbottom=(sx, sy + 1))
                scr.blit(sh, r.move(1, 1))
                scr.blit(img, r)
            f2 = self.font(19)
            for p in self.pops:
                sx, sy = self.w2s(p[0], p[1])
                img = f2.render(p[2], True, p[3])
                img.set_alpha(int(min(1, p[4] * 2) * 255))
                scr.blit(img, img.get_rect(center=(sx, sy)))

        if pal["glow"]:
            scr.blit(self.glow, (0, 0))
        scr.blit(self.vignette, (0, 0))
        if self.P.flash > 0 and not self.P.ai:
            fl = pygame.Surface((W, H), pygame.SRCALPHA)
            fl.fill((255, 77, 77, int(clamp(self.P.flash * 1.4, 0, 1) * 255)))
            scr.blit(fl, (0, 0))

    # ---------- UI
    def button(self, rect, label, action, primary=False, size=19):
        scr = self.screen
        rect = pygame.Rect(rect)
        hover = rect.collidepoint(pygame.mouse.get_pos())
        if primary:
            pygame.draw.rect(scr, (255, 122, 71) if hover else BUOY, rect)
            col = INK
        else:
            if hover:
                gfx.box(scr, rect, (242, 251, 255, 30))
            pygame.draw.rect(scr, (150, 165, 172), rect, 2)
            col = FOAM
        self.text(label, self.font(size), col, rect.center, "center", shadow=False)
        self.buttons.append((rect, action))
        return rect

    def skew_bar(self, x, y, w, h, frac, col):
        sk = h * .36
        pygame.draw.polygon(self.screen, (4, 20, 29), [(x + sk, y), (x + w + sk, y), (x + w, y + h), (x, y + h)])
        fw = w * clamp(frac, 0, 1)
        if fw > 1:
            pygame.draw.polygon(self.screen, col, [(x + sk, y), (x + fw + sk, y), (x + fw, y + h), (x, y + h)])

    def draw_hud(self):
        scr = self.screen
        W = self.W
        P = self.P
        pad = 16
        self.text("SIRA", self.font(14), MIST, (pad, 10))
        rank = P.rank if self.state == "done" else self.rank_of(P)
        r = self.text(str(rank), self.font(66, True), FOAM, (pad, 24))
        self.text("/6", self.font(28, True), MIST, (r.right + 2, r.bottom - 34))
        # right stats
        t = P.fin_t if self.state == "done" else self.race_t
        rt = self.text(fmt(t), self.font(36, True), FOAM, (W - pad, 10), "topright")
        self.text("%d kn" % round(P.v / 10), self.font(20), MIST, (W - pad, rt.bottom + 2), "topright")
        self.text("P duraklat · M ses" + (" kapalı" if self.muted else ""), self.font(14), MIST, (W - pad, rt.bottom + 28), "topright")
        # progress track
        tx0 = pad + 110
        tx1 = W - pad - 170
        ty = 40
        if tx1 - tx0 > 80:
            gfx.box(scr, pygame.Rect(tx0, ty - 3, tx1 - tx0, 6), (242, 251, 255, 62))
            for i in range(3):
                for j in range(2):
                    pygame.draw.rect(scr, FOAM if (i + j) % 2 == 0 else INK, (tx1 - 3 + j * 3, ty - 9 + i * 6, 3, 6))
            L = self.C["length"]
            for b in self.boats:
                x = tx0 + clamp(b.y / L, 0, 1) * (tx1 - tx0)
                if b.player:
                    continue
                pygame.draw.circle(scr, INK, (int(x), ty), 7)
                pygame.draw.circle(scr, b.color, (int(x), ty), 5)
            x = tx0 + clamp(P.y / L, 0, 1) * (tx1 - tx0)
            pygame.draw.circle(scr, FOAM, (int(x), ty), 10)
            pygame.draw.circle(scr, P.color, (int(x), ty), 7)
        # bars
        by = 102
        f = self.font(14)
        rr = self.text("GÖVDE", f, MIST, (pad, by))
        bw = clamp(W * .17, 90, 180)
        self.skew_bar(rr.right + 8, by + 3, bw, 10, P.hull / P.max, FLARE if P.hull <= 30 else KELP)
        r2 = self.text("NİTRO", f, MIST, (rr.right + bw + 34, by))
        self.skew_bar(r2.right + 8, by + 3, bw, 10, P.nitro / 100, SUN)

    def draw_big(self):
        if self.big:
            f = self.font(int(clamp(self.W * .16, 90, 170)), True)
            c = (self.W // 2, int(self.H * .36))
            img = f.render(self.big, True, FOAM)
            r = img.get_rect(center=c)
            self.screen.blit(f.render(self.big, True, INK), r.move(0, 5))
            self.screen.blit(img, r)

    def draw_toast(self):
        if self.toast_t > 0 and self.toast_txt:
            f = self.font(19)
            img = f.render(self.toast_txt, True, INK)
            r = img.get_rect(midtop=(self.W // 2, 136))
            box = r.inflate(32, 14)
            sk = 8
            pygame.draw.polygon(self.screen, FOAM, [(box.left + sk, box.top), (box.right, box.top), (box.right - sk, box.bottom), (box.left, box.bottom)])
            self.screen.blit(img, r)

    def draw_menu(self):
        scr = self.screen
        scr.blit(self.menu_shade, (0, 0))
        W, H = self.W, self.H
        x = max(16, min(52, int(W * .04)))
        cw = min(480, W - x - 16)
        tsize = int(clamp(W * .095, 46, 104))
        ft = self.font(tsize, True)
        block_h = 18 + tsize + 70 + 3 * 72 + 80 + 40
        y = max(16, (H - block_h) // 2)
        self.text("SÜRAT TEKNESİ YARIŞI", self.font(15), SUN, (x, y), shadow=False)
        y += 22
        r = self.text("DALGA", ft, FOAM, (x, y))
        self.text("KIRAN", ft, BUOY, (r.right, y))
        y = r.bottom + 10
        f = self.font(19)
        y = self.text("Beş rakip, bir kanal. Önündekini geç ya da topla batır.", f, MIST, (x, y), shadow=False).bottom + 2
        y = self.text("Kayalara ve mayınlara dikkat.", f, MIST, (x, y), shadow=False).bottom + 16
        for i, c in enumerate(COURSES):
            rect = pygame.Rect(x, y, cw, 62)
            sel = i == self.ci
            cut = 14
            pts = [rect.topleft, (rect.right - cut, rect.top), (rect.right, rect.top + cut), rect.bottomright, rect.bottomleft]
            if sel:
                pygame.draw.polygon(scr, FOAM, pts)
                c1, c2 = INK, (60, 75, 82)
            else:
                gfx.filled_polygon(scr, pts, (242, 251, 255, 14))
                pygame.draw.polygon(scr, (90, 110, 120), pts, 2)
                c1, c2 = FOAM, MIST
            self.text(tr_upper(c["name"]), self.font(27, True), c1, (x + 14, y + 7), shadow=False)
            km = ("%.2f" % (c["length"] * U2M / 1000)).replace(".", ",")
            self.text("%s km · %s" % (km, c["lvl"]), self.font(16), c2, (x + 14, y + 38), shadow=False)
            b = self.best.get(c["id"])
            if b:
                self.text(fmt(b["t"]), self.font(23, True), c1, (rect.right - 14, y + 8), "topright", shadow=False)
                self.text("en iyi · %d. sıra" % b["r"], self.font(15), c2, (rect.right - 14, y + 38), "topright", shadow=False)
            else:
                self.text("—", self.font(23, True), c1, (rect.right - 14, y + 8), "topright", shadow=False)
                self.text("henüz yarışılmadı", self.font(15), c2, (rect.right - 14, y + 38), "topright", shadow=False)
            self.buttons.append((rect, (lambda k=i: self.select_course(k))))
            y += 72
        y += 6
        go = pygame.Rect(x, y, 270, 60)
        hover = go.collidepoint(pygame.mouse.get_pos())
        pygame.draw.polygon(scr, (255, 122, 71) if hover else BUOY,
                            [go.topleft, (go.right - 26, go.top), (go.right, go.centery), (go.right - 26, go.bottom), go.bottomleft])
        self.text("YARIŞA BAŞLA", self.font(32, True), INK, (go.left + 22, go.centery), "midleft", shadow=False)
        self.buttons.append((go, lambda: self.start_race(self.ci)))
        y = go.bottom + 18
        fk = self.font(16)
        self.text("← →  dümen    Boşluk  ateş    Shift  nitro    P  duraklat", fk, MIST, (x, y), shadow=False)
        self.text("↑ ↓  parkur seç    Enter  başla    F11  tam ekran", fk, MIST, (x, y + 24), shadow=False)

    def card(self, w, h):
        r = pygame.Rect(0, 0, min(w, self.W - 32), h)
        r.center = (self.W // 2, self.H // 2)
        gfx.box(self.screen, r, (4, 20, 29, 240))
        pygame.draw.rect(self.screen, (80, 100, 110), r, 2)
        return r

    def draw_pause(self):
        self.screen.blit(self.dim, (0, 0))
        r = self.card(420, 170)
        self.text("DURAKLATILDI", self.font(42, True), FOAM, (r.left + 24, r.top + 18), shadow=False)
        bx, by = r.left + 24, r.top + 100
        b1 = self.button((bx, by, 120, 44), "Devam et", lambda: self.set_pause(False), True)
        b2 = self.button((b1.right + 8, by, 130, 44), "Baştan başla", lambda: self.start_race(self.ci))
        self.button((b2.right + 8, by, 90, 44), "Menü", self.to_menu)

    def draw_result(self):
        self.screen.blit(self.dim, (0, 0))
        R = self.res
        r = self.card(440, 330)
        x, y = r.left + 24, r.top + 18
        rk = self.text(str(R["rank"]), self.font(130, True), BUOY, (x, y), shadow=False)
        self.text(PLACE[R["rank"] - 1], self.font(34, True), FOAM, (rk.right + 14, rk.bottom - 70), shadow=False)
        note = "Dalgaların hâkimi sensin." if R["rank"] == 1 else "Podyumdasın." if R["rank"] <= 3 else "Bir tur daha dene."
        self.text(note, self.font(17), MIST, (rk.right + 14, rk.bottom - 30), shadow=False)
        y = rk.bottom + 8
        bt = self.best[self.C["id"]]["t"]
        rows = [("Parkur", self.C["name"]), ("Süre", fmt(R["time"])),
                ("En iyi süre", fmt(bt) + (" · yeni rekor" if R["rec"] else "")), ("Batırılan rakip", str(R["kills"]))]
        for k, v in rows:
            self.text(k, self.font(18), MIST, (x, y), shadow=False)
            self.text(v, self.font(22, True), FOAM, (r.right - 24, y - 2), "topright", shadow=False)
            y += 30
        y += 8
        bx = x
        if self.ci < len(COURSES) - 1:
            b = self.button((bx, y, 160, 44), "Sıradaki parkur", lambda: self.start_race(self.ci + 1), True)
            bx = b.right + 8
            b = self.button((bx, y, 120, 44), "Tekrar yarış", lambda: self.start_race(self.ci))
        else:
            b = self.button((bx, y, 140, 44), "Tekrar yarış", lambda: self.start_race(self.ci), True)
        self.button((b.right + 8, y, 80, 44), "Menü", self.to_menu)

    # ---------- flow
    def select_course(self, i):
        if i != self.ci:
            self.build(i, True)

    def start_race(self, i):
        self.build(i, False)
        for b in self.boats:
            b.label = None

    def to_menu(self):
        self.build(self.ci, True)

    def set_pause(self, v):
        if self.state in ("count", "race"):
            self.paused = v

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        try:
            if self.fullscreen:
                self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
            else:
                self.screen = pygame.display.set_mode((1100, 720), pygame.RESIZABLE)
            self.resize(*self.screen.get_size())
        except Exception:
            self.fullscreen = False

    def handle_key(self, k):
        if k == pygame.K_F11:
            self.toggle_fullscreen()
            return
        if k == pygame.K_m:
            self.muted = not self.muted
            if self.muted:
                pygame.mixer.stop() if pygame.mixer.get_init() else None
            return
        if self.state == "menu":
            if k in (pygame.K_UP, pygame.K_w):
                self.select_course((self.ci - 1) % len(COURSES))
            elif k in (pygame.K_DOWN, pygame.K_s):
                self.select_course((self.ci + 1) % len(COURSES))
            elif k in (pygame.K_1, pygame.K_2, pygame.K_3):
                self.select_course(k - pygame.K_1)
            elif k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self.start_race(self.ci)
            elif k == pygame.K_ESCAPE:
                self.running = False
        elif self.show_res:
            if k in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.start_race(min(self.ci + 1, len(COURSES) - 1) if self.ci < len(COURSES) - 1 else self.ci)
            elif k == pygame.K_r:
                self.start_race(self.ci)
            elif k in (pygame.K_ESCAPE, pygame.K_q):
                self.to_menu()
        elif self.paused:
            if k in (pygame.K_p, pygame.K_ESCAPE, pygame.K_RETURN):
                self.set_pause(False)
            elif k == pygame.K_r:
                self.start_race(self.ci)
            elif k == pygame.K_q:
                self.to_menu()
        elif self.state in ("count", "race"):
            if k in (pygame.K_p, pygame.K_ESCAPE):
                self.set_pause(True)

    def read_keys(self):
        K = self.K
        if self.state in ("count", "race") and not self.paused:
            p = pygame.key.get_pressed()
            K["left"] = bool(p[pygame.K_LEFT] or p[pygame.K_a])
            K["right"] = bool(p[pygame.K_RIGHT] or p[pygame.K_d])
            K["fire"] = bool(p[pygame.K_SPACE])
            K["nitro"] = bool(p[pygame.K_LSHIFT] or p[pygame.K_RSHIFT] or p[pygame.K_UP] or p[pygame.K_w])
        else:
            K["left"] = K["right"] = K["fire"] = K["nitro"] = False

    def run(self):
        self.running = True
        focus_lost = getattr(pygame, "WINDOWFOCUSLOST", None)
        while self.running:
            dt = min(.034, self.clock.tick(FPS) / 1000)
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    self.running = False
                elif e.type == pygame.VIDEORESIZE and not self.fullscreen:
                    self.screen = pygame.display.get_surface()
                    self.resize(e.w, e.h)
                elif e.type == pygame.KEYDOWN:
                    self.handle_key(e.key)
                elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                    for rect, action in list(self.buttons):
                        if rect.collidepoint(e.pos):
                            action()
                            break
                elif focus_lost is not None and e.type == focus_lost:
                    self.set_pause(True)
            self.read_keys()
            if not self.paused:
                self.step(dt)
            self.buttons = []
            self.render_world()
            if self.state != "menu":
                self.draw_hud()
                self.draw_big()
                self.draw_toast()
            else:
                self.draw_menu()
            if self.paused:
                self.draw_pause()
            if self.show_res:
                self.draw_result()
            pygame.display.flip()
        pygame.quit()


if __name__ == "__main__":
    Game().run()
