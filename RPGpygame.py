import math
import os
import random
import sys
import traceback
import pygame

SAVE_FILE = "save_data.txt"
TARGET_MONEY = 99999999
MAX_PLAYER_HP = 5000

WIDTH, HEIGHT = 960, 640
FPS = 60

NORMAL_ENEMY_DATA = [
    ("Goblin", 30, 18, 500),
    ("Skelton", 50, 22, 1200),
    ("Golem", 100, 30, 3000),
]
BOSS_ENEMY_DATA = [("Dragon", 300, 200, 10000)]

WEAPON_SHOP = [
    {"name": "初期の剣", "price": 0, "atk": 30, "mult": 1},
    {"name": "倍加の剣", "price": 10000, "atk": 60, "mult": 2},
    {"name": "三倍の剣", "price": 200000, "atk": 90, "mult": 3},
    {"name": "五倍の剣", "price": 1000000, "atk": 150, "mult": 5},
    {"name": "七倍の剣", "price": 5000000, "atk": 230, "mult": 7},
    {"name": "十一倍の剣", "price": 10000000, "atk": 350, "mult": 11},
    {"name": "十五倍の剣", "price": 20000000, "atk": 400, "mult": 15},
]

BG_COLOR = (24, 28, 36)
PANEL_COLOR = (36, 42, 54)
BORDER_COLOR = (75, 88, 112)
TEXT_COLOR = (236, 240, 248)
SUBTEXT_COLOR = (165, 175, 194)
ACCENT_GOLD = (245, 194, 66)
HP_GREEN = (72, 199, 116)
HP_RED = (235, 87, 87)
BTN_BLUE = (58, 123, 213)
BTN_BLUE_HOVER = (78, 143, 233)
BTN_GREEN = (46, 158, 107)
BTN_GREEN_HOVER = (62, 178, 125)
BTN_GRAY = (68, 76, 92)
BTN_GRAY_HOVER = (86, 96, 116)
BOSS_PURPLE = (168, 85, 247)


def get_safe_font(size):
    candidates = [
        "C:/Windows/Fonts/meiryo.ttc",
        "C:/Windows/Fonts/msgothic.ttc",
        "C:/Windows/Fonts/YuGothM.ttc",
        "/System/Library/Fonts/ヒラギノ角ゴシック W3.ttc",
        "/System/Library/Fonts/Hiragino Sans GB.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return pygame.font.Font(path, size)
            except Exception:
                pass
    try:
        return pygame.font.SysFont("meiryo,msgothic,hiraginosans,notosanscjkjp", size)
    except Exception:
        return pygame.font.Font(None, size)


class Enemy:

    def __init__(self, name, base_hp, attack, base_reward, money_bonus_step):
        bonus_hp = money_bonus_step * 10
        bonus_reward = money_bonus_step * 100
        self.name = name
        self.max_hp = max(10, base_hp + bonus_hp)
        self.hp = self.max_hp
        self.attack = attack
        self.reward = max(100, base_reward + bonus_reward)


class Player:

    def __init__(self):
        self.money = 0
        self.target_money = TARGET_MONEY
        self.current_hp = 100
        self.weapon_index = 0

    @property
    def need_money(self):
        return max(0, self.target_money - self.money)

    @property
    def current_weapon(self):
        return WEAPON_SHOP[self.weapon_index]

    def get_max_hp(self):
        bonus_hp = (self.money // 500) * 10
        return min(MAX_PLAYER_HP, 100 + bonus_hp)

    def get_money_bonus_step(self):
        return self.money // 100000

    def save_game(self):
        try:
            with open(SAVE_FILE, "w", encoding="utf-8") as f:
                f.write(f"{self.money},{self.weapon_index}")
            return f"セーブ完了（所持金: {self.money:,}円 / 装備: {self.current_weapon['name']}）"
        except Exception as e:
            return f"セーブ失敗: {e}"

    def load_game(self):
        if os.path.exists(SAVE_FILE):
            try:
                with open(SAVE_FILE, "r", encoding="utf-8") as f:
                    data = f.read().strip().split(",")
                self.money = max(0, int(data[0]))
                if len(data) > 1:
                    self.weapon_index = max(
                        0, min(len(WEAPON_SHOP) - 1, int(data[1]))
                    )
                return f"ロード完了（所持金: {self.money:,}円）"
            except Exception as e:
                return f"ロード失敗: {e}"
        return "はじめからスタート！"


class Button:

    def __init__(self, rect, text, color, hover_color, enabled=True):
        self.rect = pygame.Rect(rect)
        self.text = text
        self.color = color
        self.hover_color = hover_color
        self.enabled = enabled

    def draw(self, surface, font, mouse_pos):
        if not self.enabled:
            bg = (48, 53, 64)
            fg = (120, 128, 145)
        else:
            hovered = self.rect.collidepoint(mouse_pos)
            bg = self.hover_color if hovered else self.color
            fg = TEXT_COLOR

        pygame.draw.rect(surface, bg, self.rect, border_radius=8)
        pygame.draw.rect(surface, BORDER_COLOR, self.rect, width=2, border_radius=8)
        label = font.render(str(self.text), True, fg)
        surface.blit(label, label.get_rect(center=self.rect.center))

    def is_clicked(self, event):
        if not self.enabled:
            return False
        return (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and self.rect.collidepoint(event.pos)
        )


def draw_hp_bar(surface, rect, current, maximum, font, label_prefix=""):
    bar_rect = pygame.Rect(rect)
    pygame.draw.rect(surface, (20, 24, 30), bar_rect, border_radius=6)
    ratio = 0.0 if maximum <= 0 else max(0.0, min(1.0, current / maximum))
    fill_w = int((bar_rect.width - 4) * ratio)
    if fill_w > 0:
        bar_color = HP_GREEN if ratio > 0.35 else HP_RED
        pygame.draw.rect(
            surface,
            bar_color,
            (bar_rect.x + 2, bar_rect.y + 2, fill_w, bar_rect.height - 4),
            border_radius=5,
        )
    pygame.draw.rect(surface, BORDER_COLOR, bar_rect, width=2, border_radius=6)
    txt = font.render(f"{label_prefix}HP: {max(0, current)} / {maximum}", True, TEXT_COLOR)
    surface.blit(txt, txt.get_rect(center=bar_rect.center))


def draw_enemy_sprite(surface, enemy_name, center_x, center_y, shake_x=0):
    cx = center_x + shake_x
    cy = center_y

    if enemy_name == "Goblin":
        pygame.draw.polygon(surface, (68, 168, 78), [(cx - 48, cy - 10), (cx - 24, cy - 22), (cx - 28, cy + 4)])
        pygame.draw.polygon(surface, (68, 168, 78), [(cx + 48, cy - 10), (cx + 24, cy - 22), (cx + 28, cy + 4)])
        pygame.draw.ellipse(surface, (82, 188, 90), (cx - 28, cy - 26, 56, 54))
        pygame.draw.circle(surface, (235, 64, 52), (cx - 9, cy - 4), 5)
        pygame.draw.circle(surface, (235, 64, 52), (cx + 9, cy - 4), 5)
        pygame.draw.line(surface, (35, 75, 40), (cx - 10, cy + 11), (cx + 10, cy + 11), 3)
    elif enemy_name == "Skelton":
        pygame.draw.circle(surface, (226, 228, 235), (cx, cy - 16), 24)
        pygame.draw.rect(surface, (226, 228, 235), (cx - 13, cy + 2, 26, 14), border_radius=4)
        pygame.draw.circle(surface, (30, 34, 42), (cx - 9, cy - 17), 6)
        pygame.draw.circle(surface, (30, 34, 42), (cx + 9, cy - 17), 6)
        pygame.draw.polygon(surface, (30, 34, 42), [(cx, cy - 9), (cx - 4, cy - 2), (cx + 4, cy - 2)])
        for r_y in [cy + 20, cy + 28, cy + 36]:
            pygame.draw.rect(surface, (205, 210, 220), (cx - 18, r_y, 36, 5), border_radius=2)
    elif enemy_name == "Golem":
        pygame.draw.rect(surface, (118, 126, 140), (cx - 38, cy - 24, 76, 66), border_radius=12)
        pygame.draw.rect(surface, (98, 106, 120), (cx - 52, cy - 16, 16, 46), border_radius=6)
        pygame.draw.rect(surface, (98, 106, 120), (cx + 36, cy - 16, 16, 46), border_radius=6)
        pygame.draw.circle(surface, (245, 194, 66), (cx, cy + 6), 9)
        pygame.draw.circle(surface, (255, 110, 80), (cx - 11, cy - 8), 4)
        pygame.draw.circle(surface, (255, 110, 80), (cx + 11, cy - 8), 4)
    else:
        pygame.draw.polygon(surface, (112, 48, 184), [(cx - 24, cy - 6), (cx - 72, cy - 42), (cx - 56, cy + 16)])
        pygame.draw.polygon(surface, (112, 48, 184), [(cx + 24, cy - 6), (cx + 72, cy - 42), (cx + 56, cy + 16)])
        pygame.draw.ellipse(surface, (148, 72, 228), (cx - 34, cy - 14, 68, 54))
        pygame.draw.circle(surface, (168, 85, 247), (cx, cy - 24), 22)
        pygame.draw.polygon(surface, (245, 194, 66), [(cx - 14, cy - 40), (cx - 22, cy - 58), (cx - 4, cy - 44)])
        pygame.draw.polygon(surface, (245, 194, 66), [(cx + 14, cy - 40), (cx + 22, cy - 58), (cx + 4, cy - 44)])
        pygame.draw.circle(surface, (255, 70, 70), (cx - 8, cy - 25), 5)
        pygame.draw.circle(surface, (255, 70, 70), (cx + 8, cy - 25), 5)


class GameApp:

    def __init__(self):
        pygame.init()
        pygame.font.init()
        pygame.display.set_caption("トレジャーRPG - Pygame版")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()

        self.font_title = get_safe_font(28)
        self.font_lg = get_safe_font(22)
        self.font_md = get_safe_font(18)
        self.font_sm = get_safe_font(15)

        self.player = Player()
        self.status_message = self.player.load_game()

        self.scene = "menu"
        self.enemy = None
        self.max_hp = self.player.get_max_hp()
        self.turn = 1
        self.battle_logs = []
        self.battle_finished = False
        self.shop_message = ""
        self.last_error = ""
        self.anim_tick = 0
        self.shake_timer = 0

    def start_battle(self):
        self.max_hp = self.player.get_max_hp()
        self.player.current_hp = self.max_hp
        step = self.player.get_money_bonus_step()

        pool = NORMAL_ENEMY_DATA + BOSS_ENEMY_DATA if self.player.money >= 100000 else NORMAL_ENEMY_DATA
        base_name, base_hp, atk, base_reward = random.choice(pool)
        self.enemy = Enemy(base_name, base_hp, atk, base_reward, step)
        self.turn = 1
        self.battle_finished = False
        self.last_error = ""
        self.shake_timer = 12

        if self.enemy.name == "Dragon":
            self.battle_logs = [
                "警告！ 超強力ボス【Dragon】が現れた！（通常攻撃力: 200）",
                f"敵HP: {self.enemy.hp} / 基本報酬: {self.enemy.reward:,}円（補正: HP+{step*10}, 報酬+{step*100}）",
            ]
        else:
            self.battle_logs = [
                f"{self.enemy.name} があらわれた！",
                f"敵HP: {self.enemy.hp} / 通常攻撃力: {self.enemy.attack} / 基本報酬: {self.enemy.reward:,}円",
            ]
        self.scene = "battle"

    def resolve_battle_turn(self, action):
        if self.battle_finished or self.enemy is None:
            return

        weapon = self.player.current_weapon
        enemy_action = random.choice(["attack", "roar"])
        turn_lines = [f"--- ターン {self.turn} ---"]
        self.shake_timer = 14

        if action == "attack":
            if enemy_action == "attack":
                turn_lines.append(f"剣を振るったが、{self.enemy.name} の通常攻撃に押し込まれた！")
                turn_lines.append(f"プレイヤーは {self.enemy.attack} のダメージを受けた！")
                self.player.current_hp -= self.enemy.attack
            else:
                turn_lines.append(f"{self.enemy.name} は吠えたてている！ 隙を突いて攻撃！")
                turn_lines.append(f"{self.enemy.name} に {weapon['atk']} のダメージ！")
                self.enemy.hp -= weapon["atk"]
        elif action == "guard":
            if enemy_action == "attack":
                turn_lines.append(f"{self.enemy.name} の通常攻撃！ たてで完全に防ぎきった！")
            else:
                turn_lines.append(f"{self.enemy.name} が激しく吠えたてた！ 10 のダメージ！")
                self.player.current_hp -= 10

        if self.enemy.hp <= 0:
            reward = self.enemy.reward * weapon["mult"]
            self.player.money += reward
            save_msg = self.player.save_game()
            turn_lines.append(f"勝利！ {self.enemy.name} をたおし、{reward:,}円 を獲得！（{save_msg}）")
            self.status_message = f"{self.enemy.name} を撃破して {reward:,}円 獲得！"
            self.battle_finished = True
        elif self.player.current_hp <= 0:
            loss = min(self.player.money, self.enemy.reward * weapon["mult"])
            self.player.money -= loss
            save_msg = self.player.save_game()
            turn_lines.append(f"敗北… 罰金として {loss:,}円 を失った…（{save_msg}）")
            self.status_message = f"敗北して {loss:,}円 を失いました…"
            self.battle_finished = True
        else:
            self.turn += 1

        self.battle_logs = (self.battle_logs + turn_lines)[-6:]

    def draw_header_and_status(self):
        title = self.font_title.render("トレジャーRPG（目標: 99,999,999円）", True, ACCENT_GOLD)
        self.screen.blit(title, (36, 20))

        panel = pygame.Rect(36, 64, WIDTH - 72, 128)
        pygame.draw.rect(self.screen, PANEL_COLOR, panel, border_radius=10)
        pygame.draw.rect(self.screen, BORDER_COLOR, panel, width=2, border_radius=10)

        max_hp = self.player.get_max_hp()
        step = self.player.get_money_bonus_step()
        weapon = self.player.current_weapon
        dragon_status = "解放済み" if self.player.money >= 100000 else "未解放（10万円以上）"

        left_lines = [
            f"所持金: {self.player.money:,} 円（目標まであと {self.player.need_money:,} 円）",
            f"最大HP: {max_hp:,} / {MAX_PLAYER_HP:,}（上限）",
            f"装備中の剣: {weapon['name']}（攻撃力: {weapon['atk']} / 報酬倍率: {weapon['mult']}倍）",
        ]
        right_lines = [
            f"敵補正段階: {step}段階（10万円ごとにHP+10 / 報酬+100）",
            f"ドラゴン出現: {dragon_status}",
            f"状態: {self.status_message}",
        ]

        for i, text in enumerate(left_lines):
            self.screen.blit(self.font_md.render(text, True, TEXT_COLOR), (56, 80 + i * 34))

        for i, text in enumerate(right_lines):
            color = BOSS_PURPLE if (i == 1 and self.player.money >= 100000) else SUBTEXT_COLOR
            self.screen.blit(self.font_md.render(text, True, color), (505, 80 + i * 34))

    def draw_menu_scene(self, mouse_pos, events):
        self.draw_header_and_status()

        btn_battle = Button((80, 250, 380, 72), "1. 冒険に出かける（バトル）", BTN_BLUE, BTN_BLUE_HOVER)
        btn_shop = Button((500, 250, 380, 72), "2. 商店（武器屋）に行く", BTN_GREEN, BTN_GREEN_HOVER)
        btn_save = Button((80, 345, 380, 64), "3. セーブする", BTN_GRAY, BTN_GRAY_HOVER)
        btn_quit = Button((500, 345, 380, 64), "4. ゲームをやめる", BTN_GRAY, BTN_GRAY_HOVER)

        for b in [btn_battle, btn_shop, btn_save, btn_quit]:
            b.draw(self.screen, self.font_lg, mouse_pos)

        for event in events:
            if btn_battle.is_clicked(event) or (event.type == pygame.KEYDOWN and event.key == pygame.K_1):
                self.start_battle()
            elif btn_shop.is_clicked(event) or (event.type == pygame.KEYDOWN and event.key == pygame.K_2):
                self.shop_message = ""
                self.scene = "shop"
            elif btn_save.is_clicked(event) or (event.type == pygame.KEYDOWN and event.key == pygame.K_3):
                self.status_message = self.player.save_game()
            elif btn_quit.is_clicked(event) or (event.type == pygame.KEYDOWN and event.key == pygame.K_4):
                self.player.save_game()
                pygame.quit()
                sys.exit()

        if self.last_error:
            err_box = pygame.Rect(36, 430, WIDTH - 72, 175)
            pygame.draw.rect(self.screen, (60, 24, 28), err_box, border_radius=8)
            pygame.draw.rect(self.screen, HP_RED, err_box, width=2, border_radius=8)
            for i, line in enumerate(self.last_error.splitlines()[-6:]):
                self.screen.blit(self.font_sm.render(line[:110], True, TEXT_COLOR), (48, 442 + i * 24))

    def draw_battle_scene(self, mouse_pos, events):
        self.draw_header_and_status()

        if self.enemy is None:
            self.scene = "menu"
            return

        box = pygame.Rect(36, 220, WIDTH - 72, 384)
        pygame.draw.rect(self.screen, PANEL_COLOR, box, border_radius=10)
        pygame.draw.rect(self.screen, BORDER_COLOR, box, width=2, border_radius=10)

        enemy = self.enemy
        weapon = self.player.current_weapon

        sprite_box = pygame.Rect(60, 236, 220, 170)
        pygame.draw.rect(self.screen, (22, 26, 34), sprite_box, border_radius=8)
        pygame.draw.rect(self.screen, BORDER_COLOR, sprite_box, width=1, border_radius=8)

        bob_y = int(math.sin(self.anim_tick * 0.08) * 4)
        shake_x = int(math.sin(self.shake_timer * 1.4) * 8) if self.shake_timer > 0 else 0
        draw_enemy_sprite(
            self.screen,
            enemy.name,
            sprite_box.centerx,
            sprite_box.centery + bob_y,
            shake_x=shake_x,
        )

        self.screen.blit(
            self.font_lg.render(
                f"敵: {enemy.name}（攻撃力: {enemy.attack} / ターン {self.turn}）",
                True,
                BOSS_PURPLE if enemy.name == "Dragon" else TEXT_COLOR,
            ),
            (300, 238),
        )
        draw_hp_bar(self.screen, (300, 272, 580, 30), enemy.hp, enemy.max_hp, self.font_sm, f"{enemy.name} ")

        self.screen.blit(self.font_lg.render("プレイヤー", True, TEXT_COLOR), (300, 314))
        draw_hp_bar(self.screen, (300, 348, 580, 30), self.player.current_hp, self.max_hp, self.font_sm, "自分 ")

        log_panel = pygame.Rect(60, 418, 820, 92)
        pygame.draw.rect(self.screen, (22, 26, 34), log_panel, border_radius=8)
        pygame.draw.rect(self.screen, BORDER_COLOR, log_panel, width=1, border_radius=8)

        for idx, line in enumerate(self.battle_logs[-4:]):
            self.screen.blit(self.font_sm.render(str(line), True, TEXT_COLOR), (74, 426 + idx * 21))

        btn_atk = Button(
            (60, 526, 260, 56),
            f"1. 攻撃（{weapon['atk']}ダメ）",
            BTN_BLUE,
            BTN_BLUE_HOVER,
            enabled=not self.battle_finished,
        )
        btn_guard = Button(
            (340, 526, 250, 56),
            "2. たてでふせぐ",
            BTN_GREEN,
            BTN_GREEN_HOVER,
            enabled=not self.battle_finished,
        )
        btn_back = Button(
            (610, 526, 270, 56),
            "メニューへ戻る",
            BTN_GRAY,
            BTN_GRAY_HOVER,
            enabled=self.battle_finished,
        )

        for b in [btn_atk, btn_guard, btn_back]:
            b.draw(self.screen, self.font_md, mouse_pos)

        for event in events:
            if btn_atk.is_clicked(event) or (
                not self.battle_finished and event.type == pygame.KEYDOWN and event.key == pygame.K_1
            ):
                self.resolve_battle_turn("attack")
            elif btn_guard.is_clicked(event) or (
                not self.battle_finished and event.type == pygame.KEYDOWN and event.key == pygame.K_2
            ):
                self.resolve_battle_turn("guard")
            elif btn_back.is_clicked(event) and self.battle_finished:
                self.scene = "menu"

    def draw_shop_scene(self, mouse_pos, events):
        self.draw_header_and_status()

        box = pygame.Rect(36, 220, WIDTH - 72, 384)
        pygame.draw.rect(self.screen, PANEL_COLOR, box, border_radius=10)
        pygame.draw.rect(self.screen, BORDER_COLOR, box, width=2, border_radius=10)

        self.screen.blit(self.font_lg.render("武器屋 - 剣を購入して装備強化", True, ACCENT_GOLD), (60, 234))

        buy_buttons = []
        for i, w in enumerate(WEAPON_SHOP):
            y = 270 + i * 38
            owned = i <= self.player.weapon_index
            affordable = self.player.money >= w["price"]
            status = "【装備中】" if i == self.player.weapon_index else ("【所持済み】" if owned else f"{w['price']:,}円")
            row_text = f"{w['name']}  |  攻撃力: {w['atk']}  |  報酬倍率: {w['mult']}倍  |  {status}"
            self.screen.blit(self.font_md.render(row_text, True, TEXT_COLOR), (60, y + 4))

            can_buy = (not owned) and affordable
            btn = Button(
                (670, y, 210, 32),
                "購入して装備" if not owned else "入手済み",
                BTN_GREEN if can_buy else BTN_GRAY,
                BTN_GREEN_HOVER if can_buy else BTN_GRAY_HOVER,
                enabled=can_buy,
            )
            btn.draw(self.screen, self.font_sm, mouse_pos)
            buy_buttons.append((i, w, btn))

        if self.shop_message:
            self.screen.blit(self.font_sm.render(self.shop_message, True, ACCENT_GOLD), (60, 504))

        btn_exit = Button((670, 536, 210, 46), "0. 商店を出る", BTN_GRAY, BTN_GRAY_HOVER)
        btn_exit.draw(self.screen, self.font_md, mouse_pos)

        for event in events:
            if btn_exit.is_clicked(event) or (event.type == pygame.KEYDOWN and event.key == pygame.K_0):
                self.scene = "menu"
            for i, w, btn in buy_buttons:
                if btn.is_clicked(event):
                    self.player.money -= w["price"]
                    self.player.weapon_index = i
                    save_msg = self.player.save_game()
                    self.shop_message = f"{w['name']} を購入して装備しました！（{save_msg}）"
                    self.status_message = f"{w['name']} を装備中！"

    def run(self):
        while True:
            self.anim_tick += 1
            if self.shake_timer > 0:
                self.shake_timer -= 1

            mouse_pos = pygame.mouse.get_pos()
            events = pygame.event.get()
            for event in events:
                if event.type == pygame.QUIT:
                    self.player.save_game()
                    pygame.quit()
                    sys.exit()

            try:
                self.screen.fill(BG_COLOR)
                if self.scene == "menu":
                    self.draw_menu_scene(mouse_pos, events)
                elif self.scene == "battle":
                    self.draw_battle_scene(mouse_pos, events)
                elif self.scene == "shop":
                    self.draw_shop_scene(mouse_pos, events)
            except Exception:
                self.last_error = traceback.format_exc()
                print(self.last_error)
                self.status_message = "エラーが発生したためメニューに戻りました"
                self.scene = "menu"

            pygame.display.flip()
            self.clock.tick(FPS)


if __name__ == "__main__":
    GameApp().run()
