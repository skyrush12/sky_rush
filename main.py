"""
SKY RUSH  -  파이썬 점프맵(오비) 게임  (PC + 모바일 + 실시간 온라인 DB 랭킹)

로컬 실행:  python main.py
웹 빌드:    pip install pygame pygbag && pygbag --build main.py
"""
import asyncio
import json
import math
import os
import random
import sys
import urllib.parse
import urllib.request

import pygame

# ----------------------------------------------------------------- 설정
W, H = 900, 520
FPS = 60
GRAVITY = 0.6
JUMP_POWER = -13
MOVE_SPEED = 5
MAX_FALL = 15
COYOTE_FRAMES = 6
BUFFER_FRAMES = 6
SAVE_FILE = "python_obby_best.json"

# ★ [필수 입력] 아래 따옴표 안에 Firebase Realtime Database URL을 붙여넣으세요!
# 예: FIREBASE_URL = "https://skyrush12-default-rtdb.firebaseio.com"
FIREBASE_URL = "https://skyrush12-bd8b5-default-rtdb.firebaseio.com/"

SKY_TOP = (120, 190, 255)
SKY_BOTTOM = (210, 235, 255)
GROUND_COLOR = (90, 170, 90)
MOVING_COLOR = (80, 130, 220)
LAVA_COLOR = (230, 70, 40)
FLAG_OFF = (200, 200, 200)
FLAG_ON = (60, 200, 90)
GOAL_COLOR = (255, 205, 40)

# 모바일 터치 버튼 영역
TOUCH_LEFT = pygame.Rect(24, H - 104, 84, 84)
TOUCH_RIGHT = pygame.Rect(122, H - 104, 84, 84)
TOUCH_JUMP = pygame.Rect(W - 118, H - 114, 94, 94)

# 플레이 상단 미니 버튼
TOP_MENU_BTN = pygame.Rect(W // 2 - 115, 10, 70, 32)
TOP_RESTART_BTN = pygame.Rect(W // 2 - 35, 10, 70, 32)
TOP_GHOST_BTN = pygame.Rect(W // 2 + 45, 10, 70, 32)

# ----------------------------------------------------------------- 캐릭터 꾸미기
SKIN = (243, 201, 160)
PANTS = (47, 60, 92)
GLASSES_NAMES = [("없음", "None"), ("둥근 안경", "Round"), ("네모 안경", "Square"), ("선글라스", "Shades")]
CLOTH_NAMES = [("티셔츠", "Tee"), ("줄무늬", "Striped"), ("후드", "Hoodie"), ("정장", "Suit")]
COLOR_LIST = [((255, 120, 60), ("주황", "Orange")), ((232, 80, 58), ("빨강", "Red")),
              ((242, 207, 58), ("노랑", "Yellow")), ((63, 181, 107), ("초록", "Green")),
              ((59, 123, 232), ("파랑", "Blue")), ((138, 92, 214), ("보라", "Purple")),
              ((43, 47, 58), ("검정", "Black"))]
DEFAULT_LOOK = [0, 0, 0]
LOOK_SIZES = [len(GLASSES_NAMES), len(CLOTH_NAMES), len(COLOR_LIST)]


def shade_color(c, k):
    return tuple(max(0, min(255, int(v * (1 + k)))) for v in c)


def draw_character(surf, ox, oy, s, look):
    g_i, c_i, k_i = look
    col = COLOR_LIST[k_i][0]
    dark = shade_color(col, -0.25)
    light = shade_color(col, 0.5)
    ink = (34, 34, 34)
    lw = max(1, int(s * 0.6))

    def R(x, y, w, h, color, r=0, width=0):
        pygame.draw.rect(surf, color, (round(ox + x * s), round(oy + y * s), round(w * s), round(h * s)),
                         width, border_radius=round(r * s))

    def P(pts, color):
        pygame.draw.polygon(surf, color, [(ox + x * s, oy + y * s) for x, y in pts])

    R(7, 26, 6, 8, PANTS)
    R(15, 26, 6, 8, PANTS)
    R(7, 34, 6, 2, (32, 36, 46))
    R(15, 34, 6, 2, (32, 36, 46))
    R(0, 14, 4, 11, SKIN, 1)
    R(24, 14, 4, 11, SKIN, 1)

    sleeve_h = 10 if c_i in (2, 3) else 5
    R(0, 14, 4, sleeve_h, col, 1)
    R(24, 14, 4, sleeve_h, col, 1)
    R(4, 14, 20, 12, col, 1)
    if c_i == 1:
        for y in (16, 20, 24):
            R(4, y, 20, 2, light)
    elif c_i == 2:
        R(8, 13, 12, 3, dark, 1)
        R(9, 21, 10, 4, dark, 1)
    elif c_i == 3:
        P([(11, 14), (17, 14), (14, 20)], (250, 250, 250))
        P([(13, 15), (15, 15), (15, 19), (14, 21), (13, 19)], (214, 58, 58))
        pygame.draw.line(surf, dark, (ox + 11 * s, oy + 14 * s), (ox + 14 * s, oy + 20 * s), lw)
        pygame.draw.line(surf, dark, (ox + 17 * s, oy + 14 * s), (ox + 14 * s, oy + 20 * s), lw)

    R(7, 0, 14, 13, SKIN, 3)
    for ex in (11, 17):
        pygame.draw.circle(surf, ink, (round(ox + ex * s), round(oy + 6 * s)), max(1, round(1.1 * s)))
    pygame.draw.lines(surf, ink, False,
                      [(ox + 11.5 * s, oy + 9.5 * s), (ox + 14 * s, oy + 10.8 * s), (ox + 16.5 * s, oy + 9.5 * s)], lw)

    if g_i == 1:
        for ex in (11, 17):
            pygame.draw.circle(surf, ink, (round(ox + ex * s), round(oy + 6 * s)), max(2, round(2.8 * s)), lw)
    elif g_i == 2:
        R(8, 3.6, 5.6, 5, ink, 0.8, lw)
        R(14.4, 3.6, 5.6, 5, ink, 0.8, lw)
    elif g_i == 3:
        R(8, 3.6, 5.6, 5, (27, 27, 34), 0.8)
        R(14.4, 3.6, 5.6, 5, (27, 27, 34), 0.8)
        pygame.draw.line(surf, (255, 255, 255), (ox + 9 * s, oy + 4.8 * s), (ox + 11 * s, oy + 4.8 * s), lw)
        pygame.draw.line(surf, (255, 255, 255), (ox + 15.4 * s, oy + 4.8 * s), (ox + 17.4 * s, oy + 4.8 * s), lw)


# ----------------------------------------------------------------- 스테이지 데이터
def make_levels():
    G = 420
    levels = []

    levels.append(dict(
        name="Stage 1",
        start=(60, 360),
        platforms=[(0, G, 320, 100), (430, G, 250, 100), (790, G, 220, 100),
                   (1120, G - 40, 260, 140), (1500, G, 300, 100), (1900, G, 300, 100)],
        moving=[],
        lava=[(1600, G - 12, 60, 12)],
        checkpoints=[(1180, G - 40 - 50)],
        goal=(2100, G - 70),
    ))

    levels.append(dict(
        name="Stage 2",
        start=(60, 360),
        platforms=[(0, G, 260, 100), (390, G - 30, 110, 20), (620, G - 60, 110, 20),
                   (1100, G - 60, 160, 20), (1400, G - 20, 120, 20), (1640, G - 50, 120, 20),
                   (1900, G, 400, 100)],
        moving=[(780, G - 60, 110, 20, 90, 0, 0.03, 0.0),
                (1260, G - 40, 100, 20, 0, 50, 0.035, 0.0)],
        lava=[(260, 490, 1640, 40)],
        checkpoints=[(1130, G - 60 - 50)],
        goal=(2200, G - 70),
    ))

    levels.append(dict(
        name="Stage 3",
        start=(60, 360),
        platforms=[(0, G, 250, 100), (330, G, 300, 100), (760, G - 40, 120, 20),
                   (1040, G - 80, 140, 20), (1330, G - 40, 300, 100), (1780, G, 250, 100),
                   (2180, G - 30, 120, 20), (2420, G, 360, 100)],
        moving=[(1180, G - 120, 100, 20, 0, 70, 0.04, 1.0),
                (1950, G - 90, 100, 20, 80, 0, 0.04, 0.0)],
        lava=[(430, G - 12, 90, 12), (1480, G - 40 - 12, 80, 12), (250, 490, 80, 40),
              (630, 490, 1500, 40)],
        checkpoints=[(1380, G - 40 - 50), (1830, G - 50)],
        goal=(2680, G - 70),
    ))

    levels.append(dict(
        name="Stage 4",
        start=(60, 360),
        platforms=[(0, G, 240, 100), (400, G - 40, 70, 20), (620, G - 90, 70, 20),
                   (860, G - 40, 70, 20), (1120, G - 100, 80, 20), (1380, G - 60, 70, 20),
                   (1660, G, 200, 100), (1990, G - 50, 70, 20), (2250, G - 100, 70, 20),
                   (2500, G - 50, 300, 100)],
        moving=[(1220, G - 20, 80, 20, 0, 60, 0.05, 0.0),
                (1780, G - 90, 80, 20, 70, 0, 0.05, 2.0)],
        lava=[(240, 490, 1420, 40), (1860, 490, 640, 40), (1790, G - 12, 50, 12)],
        checkpoints=[(1700, G - 50), (2540, G - 100)],
        goal=(2720, G - 120),
    ))

    levels.append(dict(
        name="Stage 5",
        start=(60, 360),
        platforms=[(0, G, 220, 100), (360, G - 50, 80, 20), (590, G - 100, 80, 20),
                   (850, G - 50, 90, 20), (1260, G - 90, 80, 20), (1500, G - 40, 220, 100),
                   (1900, G - 90, 70, 20), (2150, G - 40, 70, 20), (2680, G, 280, 100),
                   (3100, G - 60, 70, 20), (3360, G, 400, 100)],
        moving=[(1040, G - 70, 90, 20, 70, 0, 0.05, 0.0),
                (1660 + 60, G - 120, 80, 20, 0, 80, 0.05, 0.5),
                (2330, G - 70, 90, 20, 100, 0, 0.055, 0.0),
                (2520, G - 120, 80, 20, 0, 60, 0.06, 1.0)],
        lava=[(220, 490, 1280, 40), (1720, 490, 960, 40), (2960, 490, 400, 40),
              (1640, G - 52, 50, 12)],
        checkpoints=[(1560, G - 40 - 50), (2720, G - 50)],
        goal=(3660, G - 70),
    ))
    return levels


# ----------------------------------------------------------------- 오브젝트
class Platform:
    def __init__(self, x, y, w, h, move=None):
        self.rect = pygame.Rect(x, y, w, h)
        self.base = (x, y)
        self.move = move
        self.dx = 0
        self.dy = 0

    def update(self, t):
        if not self.move:
            return
        ax, ay, speed, phase = self.move
        old_x, old_y = self.rect.x, self.rect.y
        s = math.sin(t * speed + phase)
        self.rect.x = round(self.base[0] + ax * s)
        self.rect.y = round(self.base[1] + ay * s)
        self.dx = self.rect.x - old_x
        self.dy = self.rect.y - old_y


class Player:
    def __init__(self, pos):
        self.rect = pygame.Rect(pos[0], pos[1], 28, 36)
        self.y = float(self.rect.y)
        self.vy = 0.0
        self.on_ground = False
        self.ground = None
        self.coyote = 0
        self.buffer = 0

    def respawn(self, pos):
        self.rect.topleft = pos
        self.y = float(self.rect.y)
        self.vy = 0.0
        self.ground = None
        self.on_ground = False

    def update(self, keys, platforms, touch_left=False, touch_right=False, touch_jump=False):
        if self.ground is not None and self.ground.move:
            self.rect.x += self.ground.dx
            self.rect.y += self.ground.dy
            self.y = float(self.rect.y)

        direction = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a] or touch_left:
            direction -= 1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d] or touch_right:
            direction += 1

        self.rect.x += direction * MOVE_SPEED
        for p in platforms:
            if self.rect.colliderect(p.rect):
                if direction > 0:
                    self.rect.right = p.rect.left
                elif direction < 0:
                    self.rect.left = p.rect.right
        if self.rect.left < 0:
            self.rect.left = 0

        if self.coyote > 0:
            self.coyote -= 1
        if self.buffer > 0:
            self.buffer -= 1

        jump_pressed = keys[pygame.K_SPACE] or keys[pygame.K_UP] or keys[pygame.K_w] or touch_jump
        if jump_pressed:
            if self.buffer == 0 and not getattr(self, "_held", False):
                self.buffer = BUFFER_FRAMES
            self._held = True
        else:
            self._held = False
            if self.vy < -4:
                self.vy = -4
        if self.buffer > 0 and self.coyote > 0:
            self.vy = JUMP_POWER
            self.buffer = 0
            self.coyote = 0

        self.vy = min(self.vy + GRAVITY, MAX_FALL)
        self.y += self.vy
        self.rect.y = round(self.y)
        self.on_ground = False
        self.ground = None
        for p in platforms:
            if self.rect.colliderect(p.rect):
                if self.vy > 0:
                    self.rect.bottom = p.rect.top
                    self.on_ground = True
                    self.ground = p
                elif self.vy < 0:
                    self.rect.top = p.rect.bottom
                self.vy = 0
                self.y = float(self.rect.y)
        if self.on_ground:
            self.coyote = COYOTE_FRAMES


class Stage:
    def __init__(self, data):
        self.name = data["name"]
        self.start = data["start"]
        self.platforms = [Platform(*p) for p in data["platforms"]]
        for m in data["moving"]:
            x, y, w, h, ax, ay, speed, phase = m
            self.platforms.append(Platform(x, y, w, h, move=(ax, ay, speed, phase)))
        self.lava = [pygame.Rect(*r) for r in data["lava"]]
        self.checkpoints = [pygame.Rect(x, y, 20, 50) for x, y in data["checkpoints"]]
        self.active = [False] * len(self.checkpoints)
        self.goal = pygame.Rect(data["goal"][0], data["goal"][1], 40, 70)
        self.spawn = self.start
        self.width = max(p.rect.right for p in self.platforms) + 300


# ----------------------------------------------------------------- 웹 브라우저 DOM 브릿지 (팝업 없이 캔버스 좌표 동기화)
def get_js_window():
    if sys.platform != "emscripten":
        return None
    try:
        return __import__("js").window
    except Exception:
        return None


def show_inline_nick_input(box_rect):
    """게임 화면의 흰색 입력 박스(box_rect) 위치에 투명 HTML <input>을 정확히 겹쳐 팝업 없이 한글을 입력받는다."""
    win = get_js_window()
    if win is None:
        return
    # 순수 ASCII JS만 실행하여 WASM 문자열 인코딩 깨짐을 원천 차단
    rx, ry, rw, rh = box_rect.x, box_rect.y, box_rect.width, box_rect.height
    js_code = f"""
    (function() {{
        var old = document.getElementById('skyrush_nick');
        if (old) old.remove();
        var canvas = document.querySelector('canvas');
        var inp = document.createElement('input');
        inp.id = 'skyrush_nick';
        inp.type = 'text';
        inp.maxLength = 10;
        inp.autocomplete = 'off';
        inp.style.position = 'fixed';
        inp.style.border = 'none';
        inp.style.background = 'transparent';
        inp.style.color = '#19233c';
        inp.style.textAlign = 'center';
        inp.style.fontWeight = 'bold';
        inp.style.fontFamily = 'sans-serif';
        inp.style.outline = 'none';
        inp.style.zIndex = '999999';
        inp.style.padding = '0';
        inp.style.margin = '0';
        function syncPos() {{
            if (!canvas) return;
            var r = canvas.getBoundingClientRect();
            var sx = r.width / {W};
            var sy = r.height / {H};
            inp.style.left = (r.left + {rx} * sx) + 'px';
            inp.style.top = (r.top + {ry} * sy) + 'px';
            inp.style.width = ({rw} * sx) + 'px';
            inp.style.height = ({rh} * sy) + 'px';
            inp.style.fontSize = Math.max(14, Math.round(24 * sy)) + 'px';
        }}
        syncPos();
        window._skyrush_sync = syncPos;
        window.addEventListener('resize', syncPos);
        document.body.appendChild(inp);
        ['keydown', 'keyup', 'keypress', 'input'].forEach(function(ev) {{
            inp.addEventListener(ev, function(e) {{ e.stopPropagation(); }});
        }});
        setTimeout(function() {{ inp.focus(); }}, 30);
    }})();
    """
    win.eval(js_code)


def get_inline_nick_value():
    win = get_js_window()
    if win is None:
        return None
    try:
        doc = win.document
        el = doc.getElementById("skyrush_nick")
        if el:
            return str(el.value).strip()[:10]
    except Exception:
        pass
    return ""


def hide_inline_nick_input():
    win = get_js_window()
    if win is None:
        return
    try:
        win.eval("""
        (function() {
            if (window._skyrush_sync) {
                window.removeEventListener('resize', window._skyrush_sync);
                delete window._skyrush_sync;
            }
            var el = document.getElementById('skyrush_nick');
            if (el) el.remove();
        })();
        """)
    except Exception:
        pass


# ----------------------------------------------------------------- 저장 & 비동기 실시간 DB 유틸
def load_data():
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        best = data.get("best")
        ghosts = data.get("ghosts", [])
        if not isinstance(ghosts, list):
            ghosts = []
        look = data.get("look", DEFAULT_LOOK)
        if (not isinstance(look, list) or len(look) != 3
                or any(not isinstance(v, int) or not 0 <= v < n for v, n in zip(look, LOOK_SIZES))):
            look = DEFAULT_LOOK[:]
        ranks = data.get("ranks", [])
        if not isinstance(ranks, list):
            ranks = []
        last_nick = data.get("nickname", "")
        return best, ghosts, look, ranks, last_nick
    except Exception:
        return None, [], DEFAULT_LOOK[:], [], ""


def save_data(seconds, ghosts, look, ranks, nickname):
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump({
                "best": None if seconds is None else round(seconds, 2),
                "ghosts": ghosts,
                "look": look,
                "ranks": ranks[:10],
                "nickname": nickname
            }, f, ensure_ascii=False)
    except Exception:
        pass


async def http_json(url, method="GET", payload=None):
    """웹(Pygbag)에서는 순수 ASCII JS fetch + Promise 콜백으로 절대 멈추지 않고 한글까지 안전하게 통신한다."""
    win = get_js_window()
    if win is not None:
        req_id = f"_fb_{random.randint(100000, 999999)}"
        # 한글이 포함된 JSON도 ASCII 이스케이프(\uXXXX)로 변환하여 JS eval 인코딩 오류 방지
        body_str = json.dumps(payload, ensure_ascii=True) if payload is not None else ""
        js_code = f"""
        (function() {{
            window['{req_id}'] = {{ done: false, ok: false, text: '' }};
            var opts = {{ method: '{method}', headers: {{ 'Content-Type': 'application/json' }} }};
            if ('{method}' !== 'GET') {{
                opts.body = {json.dumps(body_str)};
            }}
            fetch({json.dumps(url)}, opts)
                .then(function(r) {{
                    window['{req_id}'].ok = r.ok;
                    return r.text();
                }})
                .then(function(t) {{
                    window['{req_id}'].text = t || '';
                    window['{req_id}'].done = true;
                }})
                .catch(function() {{
                    window['{req_id}'].done = true;
                }});
        }})();
        """
        win.eval(js_code)
        for _ in range(80):  # 최대 4초 대기 후 즉시 탈출
            await asyncio.sleep(0.05)
            try:
                slot = getattr(win, req_id, None)
                if slot is not None and bool(slot.done):
                    ok = bool(slot.ok)
                    text = str(slot.text or "")
                    win.eval(f"delete window['{req_id}'];")
                    if ok and text and text != "null":
                        return json.loads(text)
                    return None
            except Exception:
                pass
        try:
            win.eval(f"delete window['{req_id}'];")
        except Exception:
            pass
        return None
    else:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
        req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}, method=method)
        with urllib.request.urlopen(req, timeout=4) as resp:
            text = resp.read().decode("utf-8")
            return json.loads(text) if text and text != "null" else None


async def submit_online_rank(name, time_sec, deaths):
    if not FIREBASE_URL:
        return
    try:
        safe_key = urllib.parse.quote(name, safe="")
        url = f"{FIREBASE_URL.rstrip('/')}/rankings/{safe_key}.json"
        existing = await http_json(url, "GET")
        new_time = round(time_sec, 2)
        if isinstance(existing, dict):
            old_score = (existing.get("time", 999999), existing.get("deaths", 999999))
            if old_score <= (new_time, deaths):
                return
        await http_json(url, "PUT", {
            "name": name,
            "time": new_time,
            "deaths": deaths
        })
    except Exception:
        pass


async def fetch_online_ranks():
    if not FIREBASE_URL:
        return None
    try:
        url = f"{FIREBASE_URL.rstrip('/')}/rankings.json"
        raw = await http_json(url, "GET")
        if not raw or not isinstance(raw, dict):
            return []
        items = [v for v in raw.values() if isinstance(v, dict) and "time" in v]
        items.sort(key=lambda x: (x.get("time", 999999), x.get("deaths", 999999)))
        return items[:10]
    except Exception:
        return None


def fmt_time(sec):
    m, s = divmod(sec, 60)
    return f"{int(m):02d}:{s:05.2f}"


def draw_sky(screen):
    for y in range(0, H, 4):
        k = y / H
        color = tuple(int(SKY_TOP[i] + (SKY_BOTTOM[i] - SKY_TOP[i]) * k) for i in range(3))
        pygame.draw.rect(screen, color, (0, y, W, 4))


def draw_text(screen, font, text, pos, color=(255, 255, 255), center=False, shadow=True):
    img = font.render(text, True, color)
    rect = img.get_rect()
    if center:
        rect.center = pos
    else:
        rect.topleft = pos
    if shadow:
        sh = font.render(text, True, (30, 30, 50))
        screen.blit(sh, rect.move(2, 2))
    screen.blit(img, rect)


def draw_touch_controls(screen, font, t_left, t_right, t_jump, show_ghost):
    ui_surf = pygame.Surface((W, H), pygame.SRCALPHA)

    l_alpha = 180 if t_left else 95
    pygame.draw.rect(ui_surf, (20, 35, 60, l_alpha), TOUCH_LEFT, border_radius=20)
    pygame.draw.rect(ui_surf, (255, 255, 255, 190), TOUCH_LEFT, width=3, border_radius=20)
    cx, cy = TOUCH_LEFT.center
    pygame.draw.polygon(ui_surf, (255, 255, 255, 230), [(cx + 12, cy - 18), (cx + 12, cy + 18), (cx - 16, cy)])

    r_alpha = 180 if t_right else 95
    pygame.draw.rect(ui_surf, (20, 35, 60, r_alpha), TOUCH_RIGHT, border_radius=20)
    pygame.draw.rect(ui_surf, (255, 255, 255, 190), TOUCH_RIGHT, width=3, border_radius=20)
    cx, cy = TOUCH_RIGHT.center
    pygame.draw.polygon(ui_surf, (255, 255, 255, 230), [(cx - 12, cy - 18), (cx - 12, cy + 18), (cx + 16, cy)])

    j_alpha = 200 if t_jump else 110
    j_color = (247, 172, 28, j_alpha) if t_jump else (35, 65, 110, j_alpha)
    pygame.draw.circle(ui_surf, j_color, TOUCH_JUMP.center, TOUCH_JUMP.width // 2)
    pygame.draw.circle(ui_surf, (255, 255, 255, 210), TOUCH_JUMP.center, TOUCH_JUMP.width // 2, width=3)

    for rect in (TOP_MENU_BTN, TOP_RESTART_BTN, TOP_GHOST_BTN):
        pygame.draw.rect(ui_surf, (20, 35, 60, 110), rect, border_radius=8)
        pygame.draw.rect(ui_surf, (255, 255, 255, 150), rect, width=1, border_radius=8)

    screen.blit(ui_surf, (0, 0))

    j_txt = font.render("JUMP", True, (255, 255, 255))
    screen.blit(j_txt, j_txt.get_rect(center=TOUCH_JUMP.center))

    for rect, label in [(TOP_MENU_BTN, "MENU"), (TOP_RESTART_BTN, "RETRY"),
                        (TOP_GHOST_BTN, "GHOST" if show_ghost else "OFF")]:
        t_img = font.render(label, True, (255, 255, 255))
        screen.blit(t_img, t_img.get_rect(center=rect.center))


# ----------------------------------------------------------------- 메인
GAME_TITLE = "SKY RUSH"
MENU_ITEMS = [
    ("게임 시작", "Start"),
    ("캐릭터 꾸미기", "Customize"),
    ("랭킹 보기", "Ranking"),
    ("조작법 보기", "Controls"),
    ("게임 종료", "Quit")
]
HELP_BACK = pygame.Rect(W // 2 - 110, 435, 220, 52)
WIN_INPUT_BOX = pygame.Rect(W // 2 - 160, 290, 320, 48)
WIN_SUBMIT_BTN = pygame.Rect(W // 2 - 165, 365, 155, 50)
WIN_SKIP_BTN = pygame.Rect(W // 2 + 10, 365, 155, 50)


def menu_rects():
    return [pygame.Rect(W // 2 - 165, 182 + i * 58, 330, 46) for i in range(len(MENU_ITEMS))]


def custom_rects():
    rows = [pygame.Rect(400, 150 + i * 75, 380, 58) for i in range(3)]
    rows.append(pygame.Rect(400, 372, 380, 46))
    rows.append(pygame.Rect(400, 428, 380, 46))
    return rows


def draw_menu_button(screen, font, rect, text, selected):
    if selected:
        r = rect.inflate(16, 6)
        pygame.draw.rect(screen, (247, 172, 28), r, border_radius=14)
        pygame.draw.rect(screen, (255, 255, 255), r, 3, border_radius=14)
        color = (35, 28, 18)
        cy = r.centery
        pygame.draw.polygon(screen, color, [(r.x + 28, cy - 8), (r.x + 28, cy + 8), (r.x + 42, cy)])
        pygame.draw.polygon(screen, color, [(r.right - 28, cy - 8), (r.right - 28, cy + 8), (r.right - 42, cy)])
    else:
        r = rect
        pygame.draw.rect(screen, (40, 70, 105), r, border_radius=12)
        color = (255, 255, 255)
    img = font.render(text, True, color)
    screen.blit(img, img.get_rect(center=r.center))


def draw_button(screen, font, rect, text, selected):
    if selected:
        pygame.draw.rect(screen, (255, 255, 255), rect, border_radius=14)
        pygame.draw.rect(screen, (59, 109, 240), rect, 4, border_radius=14)
        color = (25, 35, 60)
    else:
        pygame.draw.rect(screen, (214, 224, 242), rect, border_radius=14)
        color = (75, 85, 105)
    img = font.render(text, True, color)
    screen.blit(img, img.get_rect(center=rect.center))


async def main():
    pygame.init()
    screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption(GAME_TITLE)
    clock = pygame.time.Clock()

    font_path = None
    for candidate in ("NanumSquareRoundR.ttf", "font.ttf"):
        if os.path.exists(candidate):
            font_path = candidate
            break
    if font_path is None:
        font_path = pygame.font.match_font("malgungothic,applegothic,nanumgothic,notosanscjkkr,notosanskr")

    korean = font_path is not None
    big = pygame.font.Font(font_path, 52)
    mid = pygame.font.Font(font_path, 28)
    title_font = pygame.font.Font(font_path, 74)
    title_font.set_bold(True)
    btn_font = pygame.font.Font(font_path, 25)
    btn_font.set_bold(True)
    small = pygame.font.Font(font_path, 21)
    tiny = pygame.font.Font(font_path, 16)
    tiny.set_bold(True)

    def tr(ko, en):
        return ko if korean else en

    levels_data = make_levels()
    best, best_ghosts, look, local_ranks, nickname = load_data()
    display_ranks = local_ranks[:]
    loading_ranks = False
    submitting_rank = False

    state = "menu"
    stage_idx = 0
    stage = None
    player = None
    deaths = 0
    total_time = 0.0
    stage_frames = 0
    clear_timer = 0
    frame_t = 0
    new_record = False
    rank_saved = False
    rec = []
    run_ghosts = []
    show_ghost = True
    custom_row = 0
    menu_sel = 0

    active_fingers = {}
    mouse_down = False
    is_web = get_js_window() is not None

    async def refresh_rankings():
        nonlocal display_ranks, loading_ranks
        loading_ranks = True
        try:
            online = await fetch_online_ranks()
            if online is not None:
                display_ranks = online
            else:
                display_ranks = sorted(local_ranks, key=lambda x: (x["time"], x["deaths"]))[:10]
        finally:
            loading_ranks = False

    async def register_rank():
        nonlocal rank_saved, submitting_rank, nickname
        if rank_saved or submitting_rank:
            return
        submitting_rank = True
        try:
            if is_web:
                html_val = get_inline_nick_value()
                if html_val is not None:
                    nickname = html_val
            clean_name = nickname.strip() or "PLAYER"
            entry = {"name": clean_name[:10], "time": round(total_time, 2), "deaths": deaths}
            local_ranks.append(entry)
            local_ranks.sort(key=lambda x: (x["time"], x["deaths"]))
            del local_ranks[10:]
            save_data(best, best_ghosts, look, local_ranks, clean_name)
            await submit_online_rank(entry["name"], entry["time"], entry["deaths"])
            rank_saved = True
            await refresh_rankings()
        finally:
            submitting_rank = False

    def start_stage(idx):
        nonlocal stage, player, stage_frames, frame_t, rec
        stage = Stage(levels_data[idx])
        player = Player(stage.start)
        stage_frames = 0
        frame_t = 0
        rec = []

    def die():
        nonlocal deaths
        deaths += 1
        player.respawn(stage.spawn)

    def begin_game():
        nonlocal stage_idx, deaths, total_time, new_record, rank_saved, submitting_rank, run_ghosts, state
        stage_idx, deaths, total_time = 0, 0, 0.0
        new_record, rank_saved, submitting_rank = False, False, False
        run_ghosts = []
        hide_inline_nick_input()
        pygame.key.stop_text_input()
        start_stage(0)
        state = "play"

    def finish_custom():
        nonlocal state
        save_data(best, best_ghosts, look, local_ranks, nickname)
        state = "menu"

    def randomize_look():
        look[:] = [random.randrange(n) for n in LOOK_SIZES]

    def open_menu_item(i):
        nonlocal state, custom_row, running
        if i == 0:
            begin_game()
        elif i == 1:
            custom_row = 0
            state = "custom"
        elif i == 2:
            state = "rank"
            asyncio.create_task(refresh_rankings())
        elif i == 3:
            state = "help"
        else:
            running = False

    async def handle_submit_and_view():
        await register_rank()
        hide_inline_nick_input()
        pygame.key.stop_text_input()
        nonlocal state
        state = "rank"

    running = True
    while running:
        clock.tick(FPS)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type in (pygame.FINGERDOWN, pygame.FINGERMOTION):
                active_fingers[event.finger_id] = (int(event.x * W), int(event.y * H))
            elif event.type == pygame.FINGERUP:
                active_fingers.pop(event.finger_id, None)

            elif event.type == pygame.MOUSEMOTION:
                if state == "menu":
                    for i, r in enumerate(menu_rects()):
                        if r.collidepoint(event.pos):
                            menu_sel = i
                elif state == "custom":
                    for i, r in enumerate(custom_rects()):
                        if r.collidepoint(event.pos):
                            custom_row = i

            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                mouse_down = False

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mouse_down = True
                if state == "menu":
                    for i, r in enumerate(menu_rects()):
                        if r.collidepoint(event.pos):
                            menu_sel = i
                            open_menu_item(i)
                            break
                elif state == "custom":
                    for i, r in enumerate(custom_rects()):
                        if r.collidepoint(event.pos):
                            custom_row = i
                            if i == 4:
                                finish_custom()
                            elif i == 3:
                                randomize_look()
                            else:
                                step = -1 if event.pos[0] < r.x + 250 else 1
                                look[i] = (look[i] + step) % LOOK_SIZES[i]
                            break
                elif state in ("help", "rank"):
                    if HELP_BACK.collidepoint(event.pos):
                        state = "menu"
                elif state == "win":
                    if WIN_SUBMIT_BTN.collidepoint(event.pos) and not submitting_rank:
                        asyncio.create_task(handle_submit_and_view())
                    elif WIN_SKIP_BTN.collidepoint(event.pos):
                        begin_game()
                elif state == "play":
                    if TOP_MENU_BTN.collidepoint(event.pos):
                        state = "menu"
                        active_fingers.clear()
                    elif TOP_RESTART_BTN.collidepoint(event.pos):
                        start_stage(stage_idx)
                    elif TOP_GHOST_BTN.collidepoint(event.pos):
                        show_ghost = not show_ghost

            elif event.type == pygame.TEXTINPUT and state == "win" and not rank_saved and not is_web:
                if len(nickname) < 10 and event.text.isprintable():
                    nickname += event.text

            elif event.type == pygame.KEYDOWN:
                if state == "win":
                    if event.key == pygame.K_BACKSPACE and not rank_saved and not is_web:
                        nickname = nickname[:-1]
                    elif event.key == pygame.K_RETURN and not submitting_rank:
                        if not rank_saved:
                            asyncio.create_task(handle_submit_and_view())
                        else:
                            begin_game()
                    elif event.key == pygame.K_ESCAPE:
                        hide_inline_nick_input()
                        pygame.key.stop_text_input()
                        state = "menu"
                elif event.key == pygame.K_ESCAPE:
                    if state == "custom":
                        finish_custom()
                    elif state in ("play", "help", "rank"):
                        state = "menu"
                    else:
                        running = False
                elif state == "menu":
                    if event.key in (pygame.K_UP, pygame.K_w):
                        menu_sel = (menu_sel - 1) % len(MENU_ITEMS)
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        menu_sel = (menu_sel + 1) % len(MENU_ITEMS)
                    elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        open_menu_item(menu_sel)
                elif state in ("help", "rank"):
                    if event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_BACKSPACE):
                        state = "menu"
                elif state == "custom":
                    if event.key == pygame.K_UP:
                        custom_row = (custom_row - 1) % 5
                    elif event.key == pygame.K_DOWN:
                        custom_row = (custom_row + 1) % 5
                    elif event.key in (pygame.K_LEFT, pygame.K_RIGHT) and custom_row < 3:
                        step = 1 if event.key == pygame.K_RIGHT else -1
                        look[custom_row] = (look[custom_row] + step) % LOOK_SIZES[custom_row]
                    elif event.key == pygame.K_r:
                        randomize_look()
                    elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        if custom_row == 3:
                            randomize_look()
                        else:
                            finish_custom()
                elif state == "play":
                    if event.key == pygame.K_r:
                        start_stage(stage_idx)
                    elif event.key == pygame.K_g:
                        show_ghost = not show_ghost

        keys = pygame.key.get_pressed()

        pointers = list(active_fingers.values())
        if mouse_down:
            pointers.append(pygame.mouse.get_pos())

        t_left = any(TOUCH_LEFT.inflate(16, 16).collidepoint(pt) for pt in pointers)
        t_right = any(TOUCH_RIGHT.inflate(16, 16).collidepoint(pt) for pt in pointers)
        t_jump = any(TOUCH_JUMP.inflate(20, 20).collidepoint(pt) for pt in pointers)

        # ---------------- 업데이트
        if state == "play":
            frame_t += 1
            stage_frames += 1
            for p in stage.platforms:
                p.update(frame_t)
            player.update(keys, stage.platforms, t_left, t_right, t_jump)
            rec.append((player.rect.x, player.rect.y))

            for i, cp in enumerate(stage.checkpoints):
                if player.rect.colliderect(cp) and not stage.active[i]:
                    stage.active[i] = True
                    stage.spawn = (cp.x - 4, cp.y + 50 - player.rect.height)

            hurt = player.rect.inflate(-8, -8)
            if player.rect.top > H + 250 or any(hurt.colliderect(l) for l in stage.lava):
                die()

            if player.rect.colliderect(stage.goal):
                total_time += stage_frames / FPS
                run_ghosts.append(rec[:])
                if stage_idx == len(levels_data) - 1:
                    if best is None or total_time < best:
                        best = round(total_time, 2)
                        best_ghosts = run_ghosts[:]
                        save_data(best, best_ghosts, look, local_ranks, nickname)
                        new_record = True
                    state = "win"
                    if is_web:
                        show_inline_nick_input(WIN_INPUT_BOX)
                    else:
                        pygame.key.start_text_input()
                else:
                    state = "clear"
                    clear_timer = FPS * 1.5

        elif state == "clear":
            clear_timer -= 1
            if clear_timer <= 0:
                stage_idx += 1
                start_stage(stage_idx)
                state = "play"

        # ---------------- 그리기
        draw_sky(screen)

        if state in ("play", "clear") or (state == "win" and stage):
            cam = max(0, min(player.rect.centerx - W // 3, stage.width - W))

            for l in stage.lava:
                r = l.move(-cam, 0)
                pygame.draw.rect(screen, LAVA_COLOR, r)
                pygame.draw.rect(screen, (255, 150, 60), (r.x, r.y, r.w, 4))
            for p in stage.platforms:
                r = p.rect.move(-cam, 0)
                pygame.draw.rect(screen, MOVING_COLOR if p.move else GROUND_COLOR, r)
                pygame.draw.rect(screen, (40, 90, 40) if not p.move else (40, 70, 140), r, 3)
            for i, cp in enumerate(stage.checkpoints):
                r = cp.move(-cam, 0)
                color = FLAG_ON if stage.active[i] else FLAG_OFF
                pygame.draw.rect(screen, (90, 70, 50), (r.x, r.y, 4, r.h))
                pygame.draw.polygon(screen, color, [(r.x + 4, r.y), (r.x + 4 + 22, r.y + 10), (r.x + 4, r.y + 22)])
            g = stage.goal.move(-cam, 0)
            pygame.draw.rect(screen, GOAL_COLOR, g)
            pygame.draw.rect(screen, (180, 130, 0), g, 4)
            draw_text(screen, small, "GOAL", (g.centerx, g.y - 14), center=True)

            if (show_ghost and state == "play" and stage_idx < len(best_ghosts)
                    and best_ghosts[stage_idx]):
                path = best_ghosts[stage_idx]
                gx, gy = path[min(max(stage_frames - 1, 0), len(path) - 1)]
                ghost_img = pygame.Surface((28, 36), pygame.SRCALPHA)
                pygame.draw.rect(ghost_img, (255, 255, 255, 110), ghost_img.get_rect(), border_radius=6)
                screen.blit(ghost_img, (gx - cam, gy))

            pr = player.rect.move(-cam, 0)
            draw_character(screen, pr.x, pr.y, 1, look)

            elapsed = total_time + (stage_frames / FPS if state == "play" else 0)
            draw_text(screen, mid, f"{stage.name} / {len(levels_data)}", (16, 10))
            draw_text(screen, small, tr("시간", "Time") + f" {fmt_time(elapsed)}", (16, 48))
            draw_text(screen, small, tr("죽은 횟수", "Deaths") + f" {deaths}", (16, 76))
            if best is not None:
                draw_text(screen, small, tr("최고 기록", "Best") + f" {fmt_time(best)}", (W - 230, 10))
            if best_ghosts:
                draw_text(screen, small, tr("고스트 ", "Ghost ") + ("ON" if show_ghost else "OFF") + " (G)", (W - 230, 38))

            if state == "play":
                draw_touch_controls(screen, tiny, t_left, t_right, t_jump, show_ghost)

        if state == "menu":
            overlay = pygame.Surface((W, H), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 110))
            screen.blit(overlay, (0, 0))
            shadow = title_font.render(GAME_TITLE, True, (15, 25, 50))
            img = title_font.render(GAME_TITLE, True, (255, 255, 255))
            screen.blit(shadow, shadow.get_rect(center=(W // 2 + 4, 68 + 4)))
            screen.blit(img, img.get_rect(center=(W // 2, 68)))
            sub = (tr("최고 기록", "Best") + f" {fmt_time(best)}") if best is not None \
                else tr("점프맵 챌린지", "JUMP CHALLENGE")
            draw_text(screen, mid, sub, (W // 2, 130), color=(190, 205, 230), center=True, shadow=False)
            for i, r in enumerate(menu_rects()):
                draw_menu_button(screen, btn_font, r, tr(*MENU_ITEMS[i]), i == menu_sel)
            draw_text(screen, small, tr("방향키 또는 터치/클릭으로 선택 및 실행",
                                        "Arrow keys or Touch/Click to select & start"),
                      (W // 2, 495), color=(170, 185, 210), center=True, shadow=False)

        elif state == "rank":
            overlay = pygame.Surface((W, H), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 125))
            screen.blit(overlay, (0, 0))
            mode_tag = " (ONLINE)" if FIREBASE_URL else ""
            draw_text(screen, big, tr("실시간 랭킹", "RANKING") + mode_tag, (W // 2, 55), center=True)

            panel = pygame.Rect(140, 102, 620, 315)
            pygame.draw.rect(screen, (242, 246, 255), panel, border_radius=16)
            pygame.draw.rect(screen, (59, 109, 240), panel, 3, border_radius=16)

            pygame.draw.rect(screen, (220, 230, 248), (panel.x, panel.y, panel.w, 38),
                             border_top_left_radius=14, border_top_right_radius=14)
            draw_text(screen, small, tr("순위", "Rank"), (panel.x + 28, panel.y + 8), color=(40, 55, 85), shadow=False)
            draw_text(screen, small, tr("닉네임", "Nickname"), (panel.x + 115, panel.y + 8), color=(40, 55, 85), shadow=False)
            draw_text(screen, small, tr("클리어 시간", "Clear Time"), (panel.x + 325, panel.y + 8), color=(40, 55, 85), shadow=False)
            draw_text(screen, small, tr("죽은 횟수", "Deaths"), (panel.x + 485, panel.y + 8), color=(40, 55, 85), shadow=False)

            if loading_ranks:
                draw_text(screen, mid, tr("DB에서 불러오는 중...", "Loading from DB..."),
                          (W // 2, panel.centery + 15), color=(59, 109, 240), center=True, shadow=False)
            elif not display_ranks:
                draw_text(screen, mid, tr("아직 등록된 기록이 없습니다!", "No records yet!"),
                          (W // 2, panel.centery + 15), color=(110, 120, 140), center=True, shadow=False)
            else:
                for idx, item in enumerate(display_ranks[:8]):
                    ry = panel.y + 46 + idx * 32
                    rank_col = (214, 140, 0) if idx == 0 else (100, 110, 130) if idx == 1 else (165, 95, 45) if idx == 2 else (50, 60, 80)
                    death_cnt = item.get("deaths", 0)
                    death_str = f"{death_cnt}회" if korean else f"{death_cnt}"
                    draw_text(screen, small, f"#{idx + 1}", (panel.x + 36, ry), color=rank_col, shadow=False)
                    draw_text(screen, small, str(item.get("name", "PLAYER")), (panel.x + 115, ry), color=(25, 35, 55), shadow=False)
                    draw_text(screen, small, fmt_time(item.get("time", 0)), (panel.x + 335, ry), color=(59, 109, 240), shadow=False)
                    draw_text(screen, small, death_str, (panel.x + 510, ry), color=(215, 70, 55), shadow=False)

            draw_button(screen, mid, HELP_BACK, tr("돌아가기", "Back"), True)

        elif state == "help":
            overlay = pygame.Surface((W, H), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 110))
            screen.blit(overlay, (0, 0))
            draw_text(screen, big, tr("조작법", "CONTROLS"), (W // 2, 75), center=True)
            panel = pygame.Rect(170, 135, 560, 260)
            pygame.draw.rect(screen, (240, 244, 252), panel, border_radius=16)
            entries = [
                (tr("이동", "Move"), tr("방향키 좌/우, A D 또는 화면 하단 ◀ ▶", "Left/Right, A D or Touch ◀ ▶")),
                (tr("점프", "Jump"), tr("Space, ↑, W 또는 화면 우측 JUMP", "Space, Up, W or Touch JUMP")),
                (tr("스테이지 다시 시작", "Restart stage"), tr("R 또는 상단 RETRY 버튼", "R or Top RETRY button")),
                (tr("고스트 켜기/끄기", "Ghost on/off"), tr("G 또는 상단 GHOST 버튼", "G or Top GHOST button")),
                (tr("메뉴로 나가기", "Back to menu"), tr("ESC 또는 상단 MENU 버튼", "ESC or Top MENU button")),
            ]
            for i, (label, value) in enumerate(entries):
                y = panel.y + 22 + i * 46
                draw_text(screen, small, label, (panel.x + 30, y), color=(60, 70, 90), shadow=False)
                draw_text(screen, small, value, (panel.x + 250, y), color=(59, 109, 240), shadow=False)
            draw_button(screen, mid, HELP_BACK, tr("돌아가기", "Back"), True)

        elif state == "clear":
            draw_text(screen, big, "STAGE CLEAR!", (W // 2, H // 2 - 20), center=True)

        elif state == "win":
            overlay = pygame.Surface((W, H), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 145))
            screen.blit(overlay, (0, 0))
            draw_text(screen, big, "ALL CLEAR!", (W // 2, 95), center=True)
            draw_text(screen, mid, tr("총 시간", "Total time") + f" {fmt_time(total_time)}    " + tr("죽은 횟수", "Deaths") + f" {deaths}회", (W // 2, 165), center=True)
            if new_record:
                draw_text(screen, mid, tr("★ 최고 기록 경신! ★", "★ NEW RECORD! ★"), (W // 2, 210), color=(255, 230, 90), center=True)

            draw_text(screen, small, tr("아래 입력칸을 터치해 닉네임을 입력하세요 (최대 10자)", "Tap box below to enter nickname (max 10 chars)"),
                      (W // 2, 260), color=(215, 230, 255), center=True)

            # 게임 UI 디자인의 흰색 둥근 입력 박스 (웹에서는 이 위에 투명 HTML input이 정확히 겹쳐짐)
            pygame.draw.rect(screen, (255, 255, 255), WIN_INPUT_BOX, border_radius=12)
            pygame.draw.rect(screen, (247, 172, 28), WIN_INPUT_BOX, 3, border_radius=12)

            if is_web:
                cur_val = get_inline_nick_value()
                if not cur_val:
                    draw_text(screen, small, tr("여기에 닉네임 입력...", "Enter nickname..."),
                              WIN_INPUT_BOX.center, color=(160, 170, 190), center=True, shadow=False)
            else:
                cursor = "|" if (pygame.time.get_ticks() // 500) % 2 == 0 else ""
                shown_nick = (nickname + cursor) if nickname else (tr("닉네임 입력...", "Type name...") if not cursor else cursor)
                nick_col = (25, 35, 60) if nickname else (150, 160, 180)
                draw_text(screen, mid, shown_nick, WIN_INPUT_BOX.center, color=nick_col, center=True, shadow=False)

            btn_label = tr("저장 중...", "Saving...") if submitting_rank else tr("랭킹 등록", "Submit")
            draw_menu_button(screen, btn_font, WIN_SUBMIT_BTN, btn_label, True)
            draw_button(screen, btn_font, WIN_SKIP_BTN, tr("다시 하기", "Play Again"), False)

        if state == "custom":
            dim = pygame.Surface((W, H), pygame.SRCALPHA)
            dim.fill((0, 0, 0, 70))
            screen.blit(dim, (0, 0))
            draw_text(screen, big, tr("캐릭터 꾸미기", "CUSTOMIZE"), (W // 2, 70), center=True)
            stage_box = pygame.Rect(130, 130, 220, 300)
            pygame.draw.rect(screen, (255, 255, 255), stage_box, border_radius=16)
            draw_character(screen, stage_box.centerx - 84, stage_box.centery - 108, 6, look)
            rows = [
                (tr("안경", "Glasses"), tr(*GLASSES_NAMES[look[0]])),
                (tr("옷 종류", "Clothes"), tr(*CLOTH_NAMES[look[1]])),
                (tr("옷 색", "Color"), tr(*COLOR_LIST[look[2]][1])),
            ]
            rects = custom_rects()
            for i, (label, value) in enumerate(rows):
                box = rects[i]
                selected = (i == custom_row)
                pygame.draw.rect(screen, (255, 255, 255) if selected else (214, 224, 242), box, border_radius=12)
                if selected:
                    pygame.draw.rect(screen, (59, 109, 240), box, 3, border_radius=12)
                draw_text(screen, small, label, (box.x + 16, box.y + 18), color=(70, 80, 100), shadow=False)
                text = ("<  " + value + "  >") if selected else value
                draw_text(screen, small, text, (box.x + 250, box.centery), color=(25, 35, 60), center=True, shadow=False)
                if i == 2:
                    pygame.draw.circle(screen, COLOR_LIST[look[2]][0], (box.right - 24, box.centery), 11)
            draw_button(screen, small, rects[3], tr("랜덤 꾸미기", "Random"), custom_row == 3)
            draw_button(screen, small, rects[4], tr("완료", "Done"), custom_row == 4)
            draw_text(screen, small, tr("터치 또는 방향키로 선택/변경  |  완료 클릭 시 저장",
                                        "Tap or Arrow keys to change  |  Tap Done to save"),
                      (W // 2, 498), center=True)

        pygame.display.flip()
        await asyncio.sleep(0)

    pygame.quit()


if __name__ == "__main__":
    asyncio.run(main())
