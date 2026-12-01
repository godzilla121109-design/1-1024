import os
import random
import sys
import traceback
import pygame

SAVE_FILE = "save_data.txt"
TARGET_MONEY = 99999999

WIDTH, HEIGHT = 960, 640
FPS = 60

# ==================== 敵データ ====================
NORMAL_ENEMY_DATA = [
    ("Goblin", 30, 18, 500),
    ("Skelton", 50, 22, 1200),
    ("Golem", 100, 30, 3000),
]
BOSS_ENEMY_DATA = [("Dragon", 300, 200, 10000)]

# ==================== 武器データ ====================
WEAPON_SHOP = [
    {"name": "初期の剣", "price": 0, "atk": 30, "mult": 1},
    {"name": "倍加の剣", "price": 10000, "atk": 60, "mult": 2},
    {"name": "三倍の剣", "price": 200000, "atk": 90, "mult": 3},
    {"name": "五倍の剣", "price": 1000000, "atk": 150, "mult": 5},
    {"name": "七倍の剣", "price": 5000000, "atk": 230, "mult": 7},
]

# ==================== カラー定義 ====================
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


def get_japanese_font(size):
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

    for name in ["meiryo", "msgothic", "yugothic", "hiraginosans", "notosanscjkjp"]:
        try:
            f = pygame.font.SysFont(name, size)
            if f is not None:
                return f
        except Exception:
            pass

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
        return min(2000, 100 + bonus_hp)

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
                return f"セーブデータをロードしました（所持金: {self.money:,}円）"
            except Exception as e:
                return f"ロード失敗のため初期化しました: {e}"
        return "はじめからスタートします！"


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
        label = font.render(self.text, True, fg)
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


class GameApp:

    def __init__(self):
        pygame.init()
        pygame.font.init()
        pygame.display.set_caption("トレジャーRPG - Pygame版")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()

        self.font_title = get_japanese_font(28)
        self.font_lg = get_japanese_font(22)
        self.font_md = get_japanese_font(18)
        self.font_sm = get_japanese_font(15)

        self.player = Player()
        self.status_message = self.player.load_game()

        self.scene = "menu"  # "menu", "battle", "shop"
        self.enemy = None
        self.max_hp = self.player.get_max_hp()
        self.turn = 1
        self.battle_logs = []
        self.battle_finished = False
        self.shop_message = ""

    def start_battle(self):
        self.max_hp = self.player.get_max_hp()
        self.player.current_hp = self.max_hp
        step = self.player.get_money_bonus_step()

        if self.player.money >= 100000:
            pool = NORMAL_ENEMY_DATA + BOSS_ENEMY_DATA
        else:
            pool = NORMAL_ENEMY_DATA

        base_name, base_hp, atk, base_reward = random.choice(pool)
        self.enemy = Enemy(base_name, base_hp, atk, base_reward, step)
        self.turn = 1
        self.battle_finished = False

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

        if action == "attack":
            if enemy_action == "attack":
                turn_lines.append(
                    f"剣を振るったが、{self.enemy.name} の通常攻撃に押し込まれた！"
                )
                turn_lines.append(
                    f"プレイヤーは {self.enemy.attack} のダメージを受けた！"
                )
                self.player.current_hp -= self.enemy.attack
            else:
                turn_lines.append(
                    f"{self.enemy.name} は吠えたてている！ 隙を突いて攻撃！"
                )
                turn_lines.append(
                    f"{self.enemy.name} に {weapon['atk']} のダメージ！"
                )
                self.enemy.hp -= weapon["atk"]
        elif action == "guard":
            if enemy_action == "attack":
                turn_lines.append(
                    f"{self.enemy.name} の通常攻撃！ たてで完全に防ぎきった！"
                )
            else:
                turn_lines.append(
                    f"{self.enemy.name} が激しく吠えたてた！ 10 のダメージ！"
                )
                self.player.current_hp -= 10

        if self.enemy.hp <= 0:
            reward = self.enemy.reward * weapon["mult"]
            self.player.money += reward
            save_msg = self.player.save_game()
            turn_lines.append(
                f"勝利！ {self.enemy.name} をたおし、{reward:,}円 を獲得！（{save_msg}）"
            )
            self.status_message = f"{self.enemy.name} を撃破して {reward:,}円 獲得！"
            self.battle_finished = True
        elif self.player.current_hp <= 0:
            loss = min(self.player.money, self.enemy.reward * weapon["mult"])
            self.player.money -= loss
            save_msg = self.player.save_game()
            turn_lines.append(
                f"敗北… 罰金として {loss:,}円 を失った…（{save_msg}）"
            )
            self.status_message = f"敗北して {loss:,}円 を失いました…"
            self.battle_finished = True
        else:
            self.turn += 1

        self.battle_logs = (self.battle_logs + turn_lines)[-8:]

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
            f"最大HP: {max_hp:,} / 2,000（上限）",
            f"装備中の剣: {weapon['name']}（攻撃力: {weapon['atk']} / 報酬倍率: {weapon['mult']}倍）",
        ]
        right_lines = [
            f"敵補正段階: {step}段階（10万円ごとにHP+10 / 報酬+100）",
            f"ドラゴン出現: {dragon_status}",
            f"メッセージ: {self.status_message}",
        ]

        for i, text in enumerate(left_lines):
            surf = self.font_md.render(text, True, TEXT_COLOR)
            self.screen.blit(surf, (56, 80 + i * 34))

        for i, text in enumerate(right_lines):
            color = BOSS_PURPLE if (i == 1 and self.player.money >= 100000) else SUBTEXT_COLOR
            surf = self.font_md.render(text, True, color)
            self.screen.blit(surf, (505, 80 + i * 34))

        if self.player.money >= self.player.target_money:
            clear_surf = self.font_lg.render(
                "🎉 目標金額 99,999,999円 達成おめでとうございます！",
                True,
                ACCENT_GOLD,
            )
            self.screen.blit(clear_surf, (36, 200))

    def draw_menu_scene(self, mouse_pos, events):
        self.draw_header_and_status()

        btn_battle = Button((80, 260, 380, 72), "1. 冒険に出かける（バトル）", BTN_BLUE, BTN_BLUE_HOVER)
        btn_shop = Button((500, 260, 380, 72), "2. 商店（武器屋）に行く", BTN_GREEN, BTN_GREEN_HOVER)
        btn_save = Button((80, 360, 380, 64), "3. セーブする", BTN_GRAY, BTN_GRAY_HOVER)
        btn_quit = Button((500, 360, 380, 64), "4. ゲームをやめる", BTN_GRAY, BTN_GRAY_HOVER)

        buttons = [btn_battle, btn_shop, btn_save, btn_quit]
        for b in buttons:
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

        guide = self.font_sm.render(
            "ヒント: 敵が「吠えたてる」ターンに攻撃すると命中し、「通常攻撃」のターンに盾を使うと防げます。",
            True,
            SUBTEXT_COLOR,
        )
        self.screen.blit(guide, (80, 460))

    def draw_battle_scene(self, mouse_pos, events):
        self.draw_header_and_status()

        if self.enemy is None:
            self.scene = "menu"
            return

        box = pygame.Rect(36, 232, WIDTH - 72, 372)
        pygame.draw.rect(self.screen, PANEL_COLOR, box, border_radius=10)
        pygame.draw.rect(self.screen, BORDER_COLOR, box, width=2, border_radius=10)

        enemy = self.enemy
        weapon = self.player.current_weapon

        enemy_title = self.font_lg.render(
            f"敵: {enemy.name}（通常攻撃力: {enemy.attack} / ターン {self.turn}）",
            True,
            BOSS_PURPLE if enemy.name == "Dragon" else TEXT_COLOR,
        )
        self.screen.blit(enemy_title, (60, 248))
        draw_hp_bar(
            self.screen,
            (60, 282, 390, 32),
            enemy.hp,
            enemy.max_hp,
            self.font_sm,
            f"{enemy.name} ",
        )

        player_title = self.font_lg.render("プレイヤー", True, TEXT_COLOR)
        self.screen.blit(player_title, (490, 248))
        draw_hp_bar(
            self.screen,
            (490, 282, 390, 32),
            self.player.current_hp,
            self.max_hp,
            self.font_sm,
            "自分 ",
        )

        log_panel = pygame.Rect(60, 328, 820, 184)
        pygame.draw.rect(self.screen, (22, 26, 34), log_panel, border_radius=8)
        pygame.draw.rect(self.screen, BORDER_COLOR, log_panel, width=1, border_radius=8)

        for idx, line in enumerate(self.battle_logs):
            line_surf = self.font_sm.render(line, True, TEXT_COLOR)
            self.screen.blit(line_surf, (74, 338 + idx * 21))

        btn_atk = Button(
            (60, 528, 260, 56),
            f"1. 攻撃（{weapon['atk']}ダメ）",
            BTN_BLUE,
            BTN_BLUE_HOVER,
            enabled=not self.battle_finished,
        )
        btn_guard = Button(
            (340, 528, 250, 56),
            "2. たてでふせぐ",
            BTN_GREEN,
            BTN_GREEN_HOVER,
            enabled=not self.battle_finished,
        )
        btn_back = Button(
            (610, 528, 270, 56),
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

        box = pygame.Rect(36, 232, WIDTH - 72, 372)
        pygame.draw.rect(self.screen, PANEL_COLOR, box, border_radius=10)
        pygame.draw.rect(self.screen, BORDER_COLOR, box, width=2, border_radius=10)

        header = self.font_lg.render("武器屋 - 剣を購入して装備強化", True, ACCENT_GOLD)
        self.screen.blit(header, (60, 246))

        buy_buttons = []
        for i, w in enumerate(WEAPON_SHOP):
            y = 286 + i * 44
            owned = i <= self.player.weapon_index
            affordable = self.player.money >= w["price"]
            status = "【装備中】" if i == self.player.weapon_index else ("【所持済み】" if owned else f"{w['price']:,}円")
            row_text = f"{w['name']}  |  攻撃力: {w['atk']}  |  報酬倍率: {w['mult']}倍  |  {status}"
            row_surf = self.font_md.render(row_text, True, TEXT_COLOR)
            self.screen.blit(row_surf, (60, y + 6))

            can_buy = (not owned) and affordable
            btn = Button(
                (670, y, 210, 36),
                "購入して装備" if not owned else "入手済み",
                BTN_GREEN if can_buy else BTN_GRAY,
                BTN_GREEN_HOVER if can_buy else BTN_GRAY_HOVER,
                enabled=can_buy,
            )
            btn.draw(self.screen, self.font_sm, mouse_pos)
            buy_buttons.append((i, w, btn))

        if self.shop_message:
            msg_surf = self.font_sm.render(self.shop_message, True, ACCENT_GOLD)
            self.screen.blit(msg_surf, (60, 514))

        btn_exit = Button((670, 542, 210, 46), "0. 商店を出る", BTN_GRAY, BTN_GRAY_HOVER)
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
                err_text = traceback.format_exc()
                print(err_text)
                self.status_message = "エラーが発生しました（ターミナルを確認してください）"
                self.scene = "menu"

            pygame.display.flip()
            self.clock.tick(FPS)


if __name__ == "__main__":
    GameApp().run()
