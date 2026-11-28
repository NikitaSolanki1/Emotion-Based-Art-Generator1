import pygame
import sys
import random
import math
import os
from pygame import mixer, gfxdraw

pygame.init()
mixer.init()

WIDTH, HEIGHT = 1100, 720

# Atmosphere — dark atelier, not purple/cream defaults
BG_DEEP = (12, 14, 18)
BG_MID = (22, 26, 34)
SIDEBAR_BG = (16, 18, 24)
SIDEBAR_EDGE = (40, 46, 58)
PANEL = (28, 32, 42)
PANEL_HOVER = (38, 44, 58)
TEXT_PRIMARY = (236, 232, 224)
TEXT_MUTED = (140, 148, 162)
ACCENT_LINE = (90, 98, 112)

EMOTION_META = {
    "Happy": {
        "palette": [(255, 196, 61), (255, 140, 66), (255, 226, 150), (255, 168, 88), (252, 211, 77)],
        "bg": [(60, 42, 18), (120, 78, 28)],
        "accent": (255, 186, 72),
        "label": "Joy",
        "hint": "Warm light & soft blooms",
    },
    "Sad": {
        "palette": [(110, 160, 220), (70, 100, 150), (160, 190, 220), (90, 120, 160), (130, 165, 200)],
        "bg": [(22, 32, 52), (40, 58, 88)],
        "accent": (110, 152, 198),
        "label": "Melancholy",
        "hint": "Rain, mist & quiet blues",
    },
    "Angry": {
        "palette": [(255, 70, 45), (255, 120, 50), (200, 40, 30), (255, 160, 80), (160, 30, 25)],
        "bg": [(48, 14, 12), (90, 24, 18)],
        "accent": (255, 80, 50),
        "label": "Rage",
        "hint": "Embers, sparks & fractures",
    },
    "Calm": {
        "palette": [(120, 220, 210), (80, 180, 190), (170, 230, 220), (100, 190, 210), (150, 220, 200)],
        "bg": [(18, 42, 48), (32, 72, 78)],
        "accent": (100, 210, 200),
        "label": "Serenity",
        "hint": "Breathing rings & aurora",
    },
    "Excited": {
        "palette": [(255, 70, 120), (255, 170, 60), (80, 200, 255), (200, 90, 255), (255, 230, 120)],
        "bg": [(42, 18, 58), (78, 28, 90)],
        "accent": (255, 90, 140),
        "label": "Energy",
        "hint": "Sparks, trails & fireworks",
    },
}

MUSIC_FILES = {
    "Happy": "happy-kids-background-music-364459.mp3",
    "Sad": "sad-dramatic-piano-sad-alone-drama-262415.mp3",
    "Angry": "intense-battle-scene-115478.mp3",
    "Calm": "calm-soft-background-music-357212.mp3",
    "Excited": "exciting-upbeat-background-music-300654.mp3",
}


def load_fonts():
    candidates = [
        "Avenir Next", "Avenir", "Futura", "Gill Sans",
        "Helvetica Neue", "SF Pro Display", "Segoe UI", "Arial",
    ]
    title = body = small = None
    for name in candidates:
        try:
            title = pygame.font.SysFont(name, 34, bold=True)
            body = pygame.font.SysFont(name, 20)
            small = pygame.font.SysFont(name, 14)
            if title and body:
                break
        except Exception:
            continue
    if not title:
        title = pygame.font.SysFont(None, 36)
        body = pygame.font.SysFont(None, 22)
        small = pygame.font.SysFont(None, 16)
    brand = pygame.font.SysFont(candidates[0] if title else None, 28, bold=True)
    return brand, title, body, small


BRAND_FONT, TITLE_FONT, BODY_FONT, SMALL_FONT = load_fonts()


def lerp(a, b, t):
    return a + (b - a) * t


def lerp_color(c1, c2, t):
    return tuple(int(lerp(c1[i], c2[i], t)) for i in range(3))


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def soft_circle(surface, x, y, radius, color, alpha=255):
    """Soft filled circle that always shows a solid core."""
    r = max(1, int(radius))
    ix, iy = int(x), int(y)
    # Solid core — guaranteed visible on any surface format
    core = max(1, int(r * 0.72))
    pygame.draw.circle(surface, color[:3], (ix, iy), core)
    # Soft halo via alpha surface
    size = r * 2 + 8
    temp = pygame.Surface((size, size), pygame.SRCALPHA)
    cx = cy = size // 2
    layers = max(4, min(14, r // 2))
    for i in range(layers, 0, -1):
        rr = max(1, int(r * i / layers))
        a = int(alpha * (i / layers) ** 1.8 * 0.55)
        pygame.draw.circle(temp, (*color[:3], a), (cx, cy), rr)
    surface.blit(temp, (ix - cx, iy - cy))


def glow_circle(surface, x, y, radius, color, strength=0.55):
    r = max(1, radius)
    soft_circle(surface, x, y, r * 1.8, color, int(90 * strength))
    soft_circle(surface, x, y, r, color, int(240 * strength))


def draw_radial_bg(surface, top, bottom, accent=None, pulse=0.0):
    w, h = surface.get_size()
    for y in range(h):
        t = y / max(1, h - 1)
        color = lerp_color(top, bottom, t)
        pygame.draw.line(surface, color, (0, y), (w, y))
    if accent:
        cx, cy = int(w * 0.52), int(h * 0.42)
        rad = int(min(w, h) * (0.32 + 0.04 * math.sin(pulse)))
        glow_circle(surface, cx, cy, rad, accent, 0.55)


def draw_vignette(surface, strength=80):
    w, h = surface.get_size()
    vig = pygame.Surface((w, h), pygame.SRCALPHA)
    for i in range(28):
        a = int(strength * (i / 28) ** 2)
        pygame.draw.rect(vig, (0, 0, 0, a), (i * 2, i * 2, w - i * 4, h - i * 4), 3)
    surface.blit(vig, (0, 0))


class AmbientDust:
    def __init__(self, count=40):
        self.particles = []
        for _ in range(count):
            self.particles.append({
                "x": random.uniform(0, 1),
                "y": random.uniform(0, 1),
                "r": random.uniform(1.2, 3.5),
                "sp": random.uniform(0.00015, 0.00055),
                "phase": random.uniform(0, math.tau),
                "a": random.randint(40, 110),
            })

    def draw(self, surface, color, t):
        w, h = surface.get_size()
        for p in self.particles:
            x = (p["x"] + math.sin(t * 0.15 + p["phase"]) * 0.02) % 1.0
            y = (p["y"] + t * p["sp"]) % 1.0
            soft_circle(surface, x * w, y * h, p["r"], color, p["a"])


class EmotionArtGenerator:
    def __init__(self):
        self.current_emotion = None
        self.elements = []
        self.music_enabled = False
        self.save_count = 0
        self.reveal = 1.0
        self.time = 0.0
        self.canvas_w = WIDTH
        self.canvas_h = HEIGHT
        self.dust = AmbientDust(48)

    def set_canvas_size(self, w, h):
        self.canvas_w = max(200, w)
        self.canvas_h = max(200, h)

    def generate_art(self, emotion):
        self.current_emotion = emotion
        self.elements = []
        self.reveal = 0.0
        w, h = self.canvas_w, self.canvas_h
        if emotion == "Happy":
            self._happy(w, h)
        elif emotion == "Sad":
            self._sad(w, h)
        elif emotion == "Angry":
            self._angry(w, h)
        elif emotion == "Calm":
            self._calm(w, h)
        elif emotion == "Excited":
            self._excited(w, h)

    def _happy(self, w, h):
        # Soft sun disc
        self.elements.append({
            "type": "sun",
            "x": w * random.uniform(0.55, 0.78),
            "y": h * random.uniform(0.18, 0.38),
            "r": min(w, h) * random.uniform(0.14, 0.22),
            "color": EMOTION_META["Happy"]["palette"][0],
            "pulse": random.uniform(0, math.tau),
        })
        for _ in range(18):
            self.elements.append({
                "type": "orb",
                "x": random.uniform(0.08, 0.92) * w,
                "y": random.uniform(0.1, 0.9) * h,
                "r": random.uniform(18, 70),
                "color": random.choice(EMOTION_META["Happy"]["palette"]),
                "phase": random.uniform(0, math.tau),
                "amp": random.uniform(6, 18),
                "speed": random.uniform(0.4, 1.1),
                "alpha": random.randint(140, 220),
            })
        for _ in range(10):
            petals = []
            cx = random.uniform(0.15, 0.85) * w
            cy = random.uniform(0.2, 0.8) * h
            n = random.randint(5, 8)
            for i in range(n):
                ang = i * math.tau / n + random.uniform(-0.1, 0.1)
                rr = random.uniform(30, 90)
                petals.append((cx + math.cos(ang) * rr, cy + math.sin(ang) * rr * 0.7))
            self.elements.append({
                "type": "bloom",
                "points": petals,
                "color": random.choice(EMOTION_META["Happy"]["palette"]),
                "cx": cx, "cy": cy,
                "spin": random.uniform(-0.25, 0.25),
                "phase": random.uniform(0, math.tau),
            })
        for _ in range(35):
            self.elements.append({
                "type": "spark",
                "x": random.uniform(0, w),
                "y": random.uniform(0, h),
                "r": random.uniform(1.5, 4),
                "color": random.choice(EMOTION_META["Happy"]["palette"]),
                "phase": random.uniform(0, math.tau),
                "speed": random.uniform(0.6, 1.4),
            })

    def _sad(self, w, h):
        for _ in range(6):
            self.elements.append({
                "type": "mist",
                "x": random.uniform(-0.1, 0.7) * w,
                "y": random.uniform(0.15, 0.85) * h,
                "rw": random.uniform(0.25, 0.55) * w,
                "rh": random.uniform(0.12, 0.28) * h,
                "color": random.choice(EMOTION_META["Sad"]["palette"]),
                "phase": random.uniform(0, math.tau),
                "speed": random.uniform(0.15, 0.4),
                "alpha": random.randint(35, 70),
            })
        for _ in range(9):
            pts = []
            sx = random.uniform(0.05, 0.7) * w
            sy = random.uniform(0.2, 0.75) * h
            length = random.uniform(0.25, 0.55) * w
            for i in range(28):
                t = i / 27
                pts.append((
                    sx + length * t,
                    sy + math.sin(t * math.pi * 2.2 + random.random()) * random.uniform(20, 55)
                    + t * random.uniform(20, 80),
                ))
            self.elements.append({
                "type": "ribbon",
                "points": pts,
                "color": random.choice(EMOTION_META["Sad"]["palette"]),
                "width": random.uniform(2, 6),
                "phase": random.uniform(0, math.tau),
            })
        for _ in range(55):
            self.elements.append({
                "type": "rain",
                "x": random.uniform(0, w),
                "y": random.uniform(-h, h),
                "len": random.uniform(12, 34),
                "speed": random.uniform(2.5, 6.5),
                "color": random.choice(EMOTION_META["Sad"]["palette"]),
                "alpha": random.randint(80, 180),
            })
        for _ in range(12):
            self.elements.append({
                "type": "droplet",
                "x": random.uniform(0.1, 0.9) * w,
                "y": random.uniform(0.15, 0.9) * h,
                "r": random.uniform(4, 12),
                "color": random.choice(EMOTION_META["Sad"]["palette"]),
                "phase": random.uniform(0, math.tau),
            })

    def _angry(self, w, h):
        for _ in range(14):
            cx = random.uniform(0.1, 0.9) * w
            cy = random.uniform(0.1, 0.9) * h
            size = random.uniform(40, 120)
            spikes = random.randint(5, 9)
            pts = []
            for i in range(spikes * 2):
                ang = i * math.pi / spikes + random.uniform(-0.15, 0.15)
                rad = size if i % 2 == 0 else size * random.uniform(0.25, 0.45)
                pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
            self.elements.append({
                "type": "shard",
                "points": pts,
                "color": random.choice(EMOTION_META["Angry"]["palette"]),
                "cx": cx, "cy": cy,
                "shake": random.uniform(0.5, 2.2),
                "phase": random.uniform(0, math.tau),
            })
        for _ in range(8):
            self.elements.append({
                "type": "crack",
                "x1": random.uniform(0, w),
                "y1": random.uniform(0, h),
                "x2": random.uniform(0, w),
                "y2": random.uniform(0, h),
                "width": random.uniform(1.5, 4),
                "color": random.choice(EMOTION_META["Angry"]["palette"]),
                "phase": random.uniform(0, math.tau),
            })
        for _ in range(50):
            self.elements.append({
                "type": "ember",
                "x": random.uniform(0, w),
                "y": random.uniform(0, h),
                "r": random.uniform(2, 7),
                "vx": random.uniform(-0.4, 0.4),
                "vy": random.uniform(-2.8, -0.6),
                "color": random.choice(EMOTION_META["Angry"]["palette"]),
                "life": random.uniform(0, 1),
            })

    def _calm(self, w, h):
        for _ in range(5):
            self.elements.append({
                "type": "ripples",
                "x": random.uniform(0.2, 0.8) * w,
                "y": random.uniform(0.2, 0.8) * h,
                "max_r": random.uniform(70, 180),
                "rings": random.randint(4, 7),
                "color": random.choice(EMOTION_META["Calm"]["palette"]),
                "phase": random.uniform(0, math.tau),
                "speed": random.uniform(0.35, 0.7),
            })
        for _ in range(5):
            pts = []
            sx = -0.05 * w
            sy = random.uniform(0.2, 0.8) * h
            amp = random.uniform(30, 70)
            freq = random.uniform(1.5, 3.0)
            for i in range(60):
                t = i / 59
                pts.append((
                    sx + t * w * 1.1,
                    sy + math.sin(t * math.pi * freq) * amp,
                ))
            self.elements.append({
                "type": "aurora",
                "points": pts,
                "color": random.choice(EMOTION_META["Calm"]["palette"]),
                "width": random.uniform(3, 8),
                "phase": random.uniform(0, math.tau),
                "speed": random.uniform(0.2, 0.5),
            })
        for _ in range(16):
            self.elements.append({
                "type": "float_orb",
                "x": random.uniform(0.05, 0.95) * w,
                "y": random.uniform(0.1, 0.9) * h,
                "r": random.uniform(8, 28),
                "color": random.choice(EMOTION_META["Calm"]["palette"]),
                "phase": random.uniform(0, math.tau),
                "amp": random.uniform(8, 22),
                "speed": random.uniform(0.25, 0.7),
                "alpha": random.randint(90, 160),
            })

    def _excited(self, w, h):
        for _ in range(12):
            self.elements.append({
                "type": "burst",
                "x": random.uniform(0.15, 0.85) * w,
                "y": random.uniform(0.15, 0.85) * h,
                "rays": random.randint(8, 16),
                "r": random.uniform(40, 110),
                "color": random.choice(EMOTION_META["Excited"]["palette"]),
                "spin": random.uniform(-1.5, 1.5),
                "phase": random.uniform(0, math.tau),
            })
        for _ in range(70):
            self.elements.append({
                "type": "trail",
                "x": random.uniform(0, w),
                "y": random.uniform(0, h),
                "r": random.uniform(2, 6),
                "vx": random.uniform(-3.5, 3.5),
                "vy": random.uniform(-3.5, 3.5),
                "color": random.choice(EMOTION_META["Excited"]["palette"]),
                "history": [],
            })
        for _ in range(10):
            self.elements.append({
                "type": "diamond",
                "x": random.uniform(0.1, 0.9) * w,
                "y": random.uniform(0.1, 0.9) * h,
                "s": random.uniform(18, 50),
                "color": random.choice(EMOTION_META["Excited"]["palette"]),
                "spin": random.uniform(0.5, 2.0),
                "phase": random.uniform(0, math.tau),
            })

    def update(self, dt):
        self.time += dt
        if self.reveal < 1.0:
            self.reveal = min(1.0, self.reveal + dt * 1.4)

        w, h = self.canvas_w, self.canvas_h
        for el in self.elements:
            t = el.get("type")
            if t == "rain":
                el["y"] += el["speed"] * dt * 60
                if el["y"] > h + 40:
                    el["y"] = random.uniform(-80, -10)
                    el["x"] = random.uniform(0, w)
            elif t == "ember":
                el["x"] += el["vx"] * dt * 60
                el["y"] += el["vy"] * dt * 60
                el["life"] += dt * 0.35
                if el["y"] < -10 or el["life"] > 1.2:
                    el["x"] = random.uniform(0, w)
                    el["y"] = h + random.uniform(0, 40)
                    el["life"] = 0
            elif t == "trail":
                el["history"].append((el["x"], el["y"]))
                if len(el["history"]) > 10:
                    el["history"].pop(0)
                el["x"] += el["vx"] * dt * 60
                el["y"] += el["vy"] * dt * 60
                if el["x"] < 0 or el["x"] > w:
                    el["vx"] *= -1
                if el["y"] < 0 or el["y"] > h:
                    el["vy"] *= -1
            elif t == "orb":
                el["_ox"] = el["x"] + math.sin(self.time * el["speed"] + el["phase"]) * el["amp"]
                el["_oy"] = el["y"] + math.cos(self.time * el["speed"] * 0.8 + el["phase"]) * el["amp"] * 0.6
            elif t == "float_orb":
                el["_ox"] = el["x"] + math.sin(self.time * el["speed"] + el["phase"]) * el["amp"]
                el["_oy"] = el["y"] + math.cos(self.time * el["speed"] * 0.7 + el["phase"]) * el["amp"]

    def draw(self, surface):
        w, h = surface.get_size()
        self.set_canvas_size(w, h)

        if not self.current_emotion:
            draw_radial_bg(surface, BG_DEEP, BG_MID)
            self.dust.draw(surface, (180, 190, 210), self.time)
            draw_vignette(surface, 140)
            msg = TITLE_FONT.render("Choose an emotion", True, TEXT_PRIMARY)
            sub = BODY_FONT.render("Art will bloom on this canvas", True, TEXT_MUTED)
            surface.blit(msg, msg.get_rect(center=(w // 2, h // 2 - 12)))
            surface.blit(sub, sub.get_rect(center=(w // 2, h // 2 + 24)))
            return

        meta = EMOTION_META[self.current_emotion]
        pulse = self.time * 0.8
        draw_radial_bg(surface, meta["bg"][0], meta["bg"][1], meta["accent"], pulse)
        self.dust.draw(surface, meta["palette"][0], self.time)

        reveal = max(0.15, self.reveal)
        for el in self.elements:
            self._draw_element(surface, el, reveal)

        draw_vignette(surface, 70)

    def _draw_element(self, surface, el, reveal):
        t = self.time
        kind = el["type"]

        if kind == "sun":
            x, y = el["x"], el["y"]
            r = el["r"] * (0.92 + 0.08 * math.sin(t * 1.2 + el["pulse"])) * reveal
            glow_circle(surface, x, y, r, el["color"], 0.85)
            soft_circle(surface, x, y, r * 0.55, (255, 245, 210), 230)

        elif kind == "orb":
            x = el.get("_ox", el["x"])
            y = el.get("_oy", el["y"])
            r = el["r"] * reveal
            glow_circle(surface, x, y, r, el["color"], 0.5)
            soft_circle(surface, x, y, r * 0.7, el["color"], el["alpha"])

        elif kind == "bloom":
            ang = t * el["spin"]
            cx, cy = el["cx"], el["cy"]
            pts = []
            for px, py in el["points"]:
                dx, dy = px - cx, py - cy
                ca, sa = math.cos(ang), math.sin(ang)
                pts.append((int(cx + dx * ca - dy * sa), int(cy + dx * sa + dy * ca)))
            if len(pts) >= 3:
                pygame.draw.polygon(surface, el["color"], pts)
                glow_circle(surface, cx, cy, 22, el["color"], 0.4)

        elif kind == "spark":
            tw = 0.5 + 0.5 * abs(math.sin(t * el["speed"] + el["phase"]))
            soft_circle(surface, el["x"], el["y"], max(2, el["r"] * tw), el["color"], 255)

        elif kind == "mist":
            drift = math.sin(t * el["speed"] + el["phase"]) * 30
            rw, rh = max(20, int(el["rw"])), max(12, int(el["rh"]))
            s = pygame.Surface((rw, rh), pygame.SRCALPHA)
            pygame.draw.ellipse(s, (*el["color"], max(60, int(el["alpha"] * reveal))), s.get_rect())
            surface.blit(s, (int(el["x"] + drift), int(el["y"])))

        elif kind == "ribbon":
            pts = [(int(p[0]), int(p[1] + math.sin(t * 0.6 + el["phase"] + i * 0.2) * 6))
                   for i, p in enumerate(el["points"])]
            if len(pts) > 1:
                pygame.draw.lines(surface, el["color"], False, pts, max(2, int(el["width"])))

        elif kind == "rain":
            x, y = int(el["x"]), int(el["y"])
            pygame.draw.line(surface, el["color"], (x, y), (x - 2, y + int(el["len"])), 2)

        elif kind == "droplet":
            bob = math.sin(t * 0.9 + el["phase"]) * 4
            glow_circle(surface, el["x"], el["y"] + bob, max(4, el["r"]), el["color"], 0.7)

        elif kind == "shard":
            shake = math.sin(t * 12 + el["phase"]) * el["shake"] * (1.2 - reveal * 0.5)
            pts = [(int(p[0] + shake), int(p[1] + shake * 0.4)) for p in el["points"]]
            if len(pts) >= 3:
                pygame.draw.polygon(surface, el["color"], pts)
                glow_circle(surface, el["cx"], el["cy"], 22, el["color"], 0.45)

        elif kind == "crack":
            flicker = 0.5 + 0.5 * abs(math.sin(t * 8 + el["phase"]))
            pygame.draw.line(
                surface, el["color"],
                (el["x1"], el["y1"]), (el["x2"], el["y2"]),
                max(1, int(el["width"] * flicker)),
            )

        elif kind == "ember":
            life = clamp(1.0 - el["life"], 0, 1)
            glow_circle(surface, el["x"], el["y"], el["r"] * life, el["color"], 0.7 * life * reveal)

        elif kind == "ripples":
            for i in range(el["rings"]):
                base = el["max_r"] * (i + 1) / el["rings"]
                wave = (math.sin(t * el["speed"] + el["phase"] + i * 0.7) + 1) * 0.5
                r = max(2, int((base + wave * 10) * reveal))
                width = max(2, 4 - i // 2)
                pygame.draw.circle(surface, el["color"], (int(el["x"]), int(el["y"])), r, width)

        elif kind == "aurora":
            offset = math.sin(t * el["speed"] + el["phase"]) * 18
            pts = [(int(p[0]), int(p[1] + offset)) for p in el["points"]]
            if len(pts) > 1:
                pygame.draw.lines(surface, el["color"], False, pts, max(3, int(el["width"])))

        elif kind == "float_orb":
            x = el.get("_ox", el["x"])
            y = el.get("_oy", el["y"])
            soft_circle(surface, x, y, max(4, el["r"] * reveal), el["color"], 255)

        elif kind == "burst":
            ang0 = t * el["spin"] + el["phase"]
            for i in range(el["rays"]):
                ang = ang0 + i * math.tau / el["rays"]
                x2 = el["x"] + math.cos(ang) * el["r"] * reveal
                y2 = el["y"] + math.sin(ang) * el["r"] * reveal
                pygame.draw.line(surface, el["color"], (int(el["x"]), int(el["y"])), (int(x2), int(y2)), 3)
            soft_circle(surface, el["x"], el["y"], 14, el["color"], 255)

        elif kind == "trail":
            if len(el["history"]) > 1:
                pts = [(int(p[0]), int(p[1])) for p in el["history"]]
                pygame.draw.lines(surface, el["color"], False, pts, 3)
            soft_circle(surface, el["x"], el["y"], max(3, el["r"]), el["color"], 255)

        elif kind == "diamond":
            ang = t * el["spin"] + el["phase"]
            s = el["s"] * reveal
            pts = []
            for i in range(4):
                a = ang + i * math.pi / 2
                pts.append((int(el["x"] + math.cos(a) * s), int(el["y"] + math.sin(a) * s * 0.65)))
            if len(pts) >= 3:
                pygame.draw.polygon(surface, el["color"], pts)

    def save_artwork(self, w, h):
        self.save_count += 1
        filename = f"emotion_art_{self.current_emotion}_{self.save_count}.png"
        art = pygame.Surface((w, h))
        self.draw(art)
        pygame.image.save(art, filename)
        return filename


class UIButton:
    def __init__(self, rect, label, kind="emotion", emotion=None):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.kind = kind
        self.emotion = emotion
        self.hover = 0.0
        self.was_down = False

    def update(self, mouse_pos, dt):
        inside = self.rect.collidepoint(mouse_pos)
        target = 1.0 if inside else 0.0
        self.hover = lerp(self.hover, target, min(1.0, dt * 12))
        return inside

    def clicked(self, mouse_pos, mouse_up):
        return mouse_up and self.rect.collidepoint(mouse_pos)


def draw_sidebar(surface, sidebar_w, height, selected, music_on, buttons, t):
    panel = pygame.Surface((sidebar_w, height), pygame.SRCALPHA)
    panel.fill((*SIDEBAR_BG, 245))

    # Subtle vertical texture line
    for i in range(0, height, 4):
        a = 18 + int(8 * math.sin(i * 0.02 + t))
        pygame.draw.line(panel, (*SIDEBAR_EDGE, a), (sidebar_w - 1, i), (sidebar_w - 1, i + 2))

    # Brand
    brand = BRAND_FONT.render("AURA", True, TEXT_PRIMARY)
    tag = SMALL_FONT.render("emotion canvas", True, TEXT_MUTED)
    panel.blit(brand, (28, 28))
    panel.blit(tag, (30, 62))

    pygame.draw.line(panel, ACCENT_LINE, (28, 92), (sidebar_w - 28, 92), 1)

    surface.blit(panel, (0, 0))

    # Buttons drawn on main surface for correct mouse coords
    for btn in buttons:
        draw_button(surface, btn, selected, music_on)


def draw_button(surface, btn, selected, music_on):
    r = btn.rect
    hov = btn.hover

    if btn.kind == "emotion":
        accent = EMOTION_META[btn.emotion]["accent"]
        is_sel = selected == btn.emotion
        base = PANEL if not is_sel else lerp_color(PANEL, accent, 0.35)
        bg = lerp_color(base, PANEL_HOVER, hov)
        s = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
        pygame.draw.rect(s, (*bg, 235), (0, 0, r.w, r.h), border_radius=14)
        if is_sel:
            pygame.draw.rect(s, (*accent, 220), (0, 0, 4, r.h), border_radius=2)
            glow = pygame.Surface((r.w + 20, r.h + 20), pygame.SRCALPHA)
            pygame.draw.rect(glow, (*accent, 35), (6, 6, r.w, r.h), border_radius=16)
            surface.blit(glow, (r.x - 6, r.y - 6))
        surface.blit(s, r.topleft)

        # Color swatch
        pygame.draw.circle(surface, accent, (r.x + 28, r.centery), 7)
        pygame.draw.circle(surface, TEXT_PRIMARY, (r.x + 28, r.centery), 7, 1)

        name = BODY_FONT.render(btn.label, True, TEXT_PRIMARY if is_sel else lerp_color(TEXT_MUTED, TEXT_PRIMARY, hov))
        surface.blit(name, (r.x + 48, r.centery - name.get_height() // 2))

        if is_sel:
            hint = SMALL_FONT.render(EMOTION_META[btn.emotion]["hint"], True, TEXT_MUTED)
            # Only show if enough height — we keep buttons compact, so skip inline hint
            _ = hint

    else:
        active = music_on if btn.kind == "music" else False
        accent = (90, 190, 140) if (btn.kind == "music" and active) else (100, 140, 210) if btn.kind == "save" else PANEL_HOVER
        bg = lerp_color(PANEL, accent, 0.25 + 0.2 * hov + (0.25 if active else 0))
        s = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
        pygame.draw.rect(s, (*bg, 230), (0, 0, r.w, r.h), border_radius=12)
        surface.blit(s, r.topleft)
        label = BODY_FONT.render(btn.label, True, TEXT_PRIMARY)
        surface.blit(label, label.get_rect(center=r.center))


def build_buttons(sidebar_w, height):
    buttons = []
    y = 118
    bw = sidebar_w - 48
    for emotion, meta in EMOTION_META.items():
        buttons.append(UIButton((24, y, bw, 52), meta["label"], "emotion", emotion))
        y += 64

    y = height - 150
    buttons.append(UIButton((24, y, bw, 42), "Music Off", "music"))
    buttons.append(UIButton((24, y + 54, bw, 42), "Save Artwork", "save"))
    return buttons


def main():
    global WIDTH, HEIGHT
    clock = pygame.time.Clock()
    generator = EmotionArtGenerator()
    running = True
    show_sidebar = True
    save_message = None
    save_message_time = 0
    sidebar_anim = 1.0

    WIDTH, HEIGHT = 1100, 720
    screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
    pygame.display.set_caption("AURA — Emotion Canvas")

    buttons = build_buttons(260, HEIGHT)
    mouse_was_down = False

    def play_music_for(emotion):
        mixer.music.stop()
        if generator.music_enabled and emotion in MUSIC_FILES and os.path.exists(MUSIC_FILES[emotion]):
            try:
                mixer.music.load(MUSIC_FILES[emotion])
                mixer.music.set_volume(0.55)
                mixer.music.play(-1)
            except Exception as e:
                print(f"Music error: {e}")

    def on_emotion(emotion):
        generator.generate_art(emotion)
        play_music_for(emotion)

    def on_music():
        generator.music_enabled = not generator.music_enabled
        # refresh label
        for b in buttons:
            if b.kind == "music":
                b.label = "Music On" if generator.music_enabled else "Music Off"
        if not generator.music_enabled:
            mixer.music.stop()
        elif generator.current_emotion:
            play_music_for(generator.current_emotion)

    def on_save():
        nonlocal save_message, save_message_time
        art_w = max(200, WIDTH - int(260 * sidebar_anim))
        filename = generator.save_artwork(art_w, HEIGHT)
        save_message = f"Saved  ·  {filename}"
        save_message_time = pygame.time.get_ticks()

    # Start with a gentle default
    on_emotion("Calm")
    generator.music_enabled = False

    while running:
        dt = clock.tick(60) / 1000.0
        mouse_pos = pygame.mouse.get_pos()
        mouse_down = pygame.mouse.get_pressed()[0]
        mouse_up = mouse_was_down and not mouse_down
        mouse_was_down = mouse_down

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    show_sidebar = not show_sidebar
                elif event.key == pygame.K_m:
                    on_music()
                elif event.key == pygame.K_s and generator.current_emotion:
                    on_save()
                elif event.key == pygame.K_r and generator.current_emotion:
                    on_emotion(generator.current_emotion)
            elif event.type == pygame.VIDEORESIZE:
                WIDTH, HEIGHT = max(800, event.w), max(560, event.h)
                screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
                buttons = build_buttons(260, HEIGHT)
                for b in buttons:
                    if b.kind == "music":
                        b.label = "Music On" if generator.music_enabled else "Music Off"

        target_sidebar = 1.0 if show_sidebar else 0.0
        sidebar_anim = lerp(sidebar_anim, target_sidebar, min(1.0, dt * 8))
        sidebar_w = int(260 * sidebar_anim)
        art_x = sidebar_w
        art_w = WIDTH - sidebar_w

        # Update buttons
        if show_sidebar and sidebar_anim > 0.85:
            for btn in buttons:
                btn.update(mouse_pos, dt)
                if btn.clicked(mouse_pos, mouse_up):
                    if btn.kind == "emotion":
                        on_emotion(btn.emotion)
                    elif btn.kind == "music":
                        on_music()
                    elif btn.kind == "save" and generator.current_emotion:
                        on_save()

        generator.update(dt)

        # Frame background
        screen.fill(BG_DEEP)

        # Art canvas with soft inset
        if art_w > 10:
            pad = 18
            canvas_rect = pygame.Rect(art_x + pad, pad, art_w - pad * 2, HEIGHT - pad * 2)
            if canvas_rect.w > 20 and canvas_rect.h > 20:
                # Soft outer glow
                glow = pygame.Surface((canvas_rect.w + 24, canvas_rect.h + 24), pygame.SRCALPHA)
                pygame.draw.rect(glow, (255, 255, 255, 12), (8, 8, canvas_rect.w, canvas_rect.h), border_radius=22)
                screen.blit(glow, (canvas_rect.x - 8, canvas_rect.y - 8))

                # Keep generator sized to the real canvas, regenerate once if needed
                if (abs(generator.canvas_w - canvas_rect.w) > 8 or
                        abs(generator.canvas_h - canvas_rect.h) > 8) and generator.current_emotion:
                    prev = generator.current_emotion
                    generator.set_canvas_size(canvas_rect.w, canvas_rect.h)
                    generator.generate_art(prev)

                art_surface = pygame.Surface((canvas_rect.w, canvas_rect.h))
                generator.draw(art_surface)
                screen.blit(art_surface, canvas_rect.topleft)
                pygame.draw.rect(screen, (70, 78, 92), canvas_rect, 2, border_radius=16)

                # Emotion caption on canvas
                if generator.current_emotion:
                    meta = EMOTION_META[generator.current_emotion]
                    cap = SMALL_FONT.render(meta["label"].upper(), True, TEXT_MUTED)
                    screen.blit(cap, (canvas_rect.x + 20, canvas_rect.bottom - 36))

        if sidebar_anim > 0.02:
            draw_sidebar(screen, max(1, sidebar_w), HEIGHT, generator.current_emotion,
                         generator.music_enabled, buttons, generator.time)
            # Shortcuts
            if sidebar_anim > 0.9:
                tip = SMALL_FONT.render("R regenerate   ·   ESC panel   ·   M music   ·   S save", True, TEXT_MUTED)
                screen.blit(tip, (24, HEIGHT - 28))

        if save_message and pygame.time.get_ticks() - save_message_time < 2800:
            msg = BODY_FONT.render(save_message, True, TEXT_PRIMARY)
            box = pygame.Surface((msg.get_width() + 28, 40), pygame.SRCALPHA)
            pygame.draw.rect(box, (20, 24, 32, 220), box.get_rect(), border_radius=10)
            screen.blit(box, (art_x + 28, HEIGHT - 70))
            screen.blit(msg, (art_x + 42, HEIGHT - 60))
        else:
            save_message = None

        pygame.display.flip()

    mixer.music.stop()
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
