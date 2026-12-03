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
        pygame.draw.
