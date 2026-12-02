import pygame
import sys
import random

# Pygameの初期化
pygame.init()

# 画面とグリッドの設定
GRID_WIDTH = 35
GRID_HEIGHT = 35
CELL_SIZE = 20
SCREEN_WIDTH = CELL_SIZE * GRID_WIDTH
SCREEN_HEIGHT = CELL_SIZE * GRID_HEIGHT

screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("コイン獲得＆弓矢バトル")
clock = pygame.time.Clock()

# フォントの設定
font = pygame.font.Font(None, 32)
large_font = pygame.font.Font(None, 64)

# 色定義
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
DARK_RED = (160, 0, 0)
ORANGE = (255, 100, 0)
YELLOW = (255, 230, 80)
GOLD = (255, 215, 0)
CYAN = (0, 220, 255)
GRAY = (80, 80, 80)
GREEN = (50, 220, 100)

FIRE_INTERVAL = 120  # 2秒（60FPS × 2）
TELEGRAPH_FRAMES = 30  # 発射前0.5秒間を予兆にする


def reset_game():
    """ゲーム状態を初期化する"""
    player_rect = pygame.Rect(200, 200, 30, 30)
    dragon_rect = pygame.Rect(40, 200, 100, 75)
    coin_rect = pygame.Rect(
        random.randint(40, SCREEN_WIDTH - 20),
        random.randint(70, SCREEN_HEIGHT - 20),
        20,
        20,
    )
    return {
        "player": player_rect,
        "speed": 5,
        "dragon": dragon_rect,
        "dragon_speed": 3,
        "dragon_max_hp": 100,
        "dragon_hp": 100,
        "dragon_damage": 25,
        "hit_flash_timer": 0,  # 被弾フラッシュ残りフレーム
        "fires": [],
        "fire_timer": 0,
        "arrows": [],
        "arrow_count": 0,
        "coin": coin_rect,
        "score": 0,
        "state": "playing",  # "playing", "gameover", "victory"
    }


game = reset_game()

# メインループ
while True:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

        if event.type == pygame.KEYDOWN:
            # プレイ中の弓矢発射（左方向へ発射）
            if game["state"] == "playing" and event.key == pygame.K_SPACE:
                if game["arrow_count"] > 0:
                    arrow_rect = pygame.Rect(
                        game["player"].left - 24,
                        game["player"].centery - 3,
                        24,
                        6,
                    )
                    game["arrows"].append(arrow_rect)
                    game["arrow_count"] -= 1

            # ゲームオーバー / 勝利時のリトライ
            if game["state"] in ("gameover", "victory") and event.key == pygame.K_r:
                game = reset_game()

    if game["state"] == "playing":
        player = game["player"]
        dragon = game["dragon"]
        coin = game["coin"]

        # 被弾フラッシュタイマーの減衰
        if game["hit_flash_timer"] > 0:
            game["hit_flash_timer"] -= 1

        # プレイヤーのキー入力処理
        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT] and player.left > 0:
            player.x -= game["speed"]
        if keys[pygame.K_RIGHT] and player.right < SCREEN_WIDTH:
            player.x += game["speed"]
        if keys[pygame.K_UP] and player.top > 50:
            player.y -= game["speed"]
        if keys[pygame.K_DOWN] and player.bottom < SCREEN_HEIGHT:
            player.y += game["speed"]

        # ドラゴンの移動処理（上部UIエリアを避けて上下往復）
        dragon.y += game["dragon_speed"]
        if dragon.top <= 50:
            dragon.top = 50
            game["dragon_speed"] = abs(game["dragon_speed"])
        elif dragon.bottom >= SCREEN_HEIGHT:
            dragon.bottom = SCREEN_HEIGHT
            game["dragon_speed"] = -abs(game["dragon_speed"])

        # 2秒おきに炎を発射する処理（発射直前は予兆フェーズ）
        game["fire_timer"] += 1
        if game["fire_timer"] >= FIRE_INTERVAL:
            fire_rect = pygame.Rect(
                dragon.right,
                dragon.centery - 7,
                25,
                15,
            )
            game["fires"].append(fire_rect)
            game["fire_timer"] = 0

        # 弓矢の移動と当たり判定（左方向へ移動）
        for arrow in game["arrows"][:]:
            arrow.x -= 12
            if arrow.colliderect(dragon):
                game["dragon_hp"] = max(0, game["dragon_hp"] - game["dragon_damage"])
                game["arrows"].remove(arrow)

                # 被弾リアクション：白フラッシュ＋わずかなノックバック
                game["hit_flash_timer"] = 8
                dragon.x = max(10, dragon.x - 10)

                if game["dragon_hp"] <= 0:
                    game["state"] = "victory"
                continue
            if arrow.right < 0:
                game["arrows"].remove(arrow)

        # 炎の移動と当たり判定
        for fire in game["fires"][:]:
            fire.x += 7
            if player.colliderect(fire):
                game["state"] = "gameover"
                break
            if fire.left > SCREEN_WIDTH:
                game["fires"].remove(fire)

        # 当たり判定（コイン獲得）
        if game["state"] == "playing" and player.colliderect(coin):
            game["score"] += 1
            # コイン10枚ごとに弓矢を1本獲得
            if game["score"] % 10 == 0:
                game["arrow_count"] += 1

            # ドラゴン本体や上部UIと重ならない位置に再配置
            while True:
                new_x = random.randint(0, SCREEN_WIDTH - coin.width)
                new_y = random.randint(55, SCREEN_HEIGHT - coin.height)
                candidate = pygame.Rect(new_x, new_y, coin.width, coin.height)
                if not candidate.colliderect(dragon):
                    coin.topleft = (new_x, new_y)
                    break

        # 当たり判定（ドラゴン本体にぶつかった場合）
        if game["state"] == "playing" and player.colliderect(dragon):
            game["state"] = "gameover"

    # --- ここから描画処理 ---
    screen.fill(BLACK)

    # 予兆フェーズの判定（残りTELEGRAPH_FRAMES未満）
    is_telegraph = (
        game["state"] == "playing"
        and game["fire_timer"] >= FIRE_INTERVAL - TELEGRAPH_FRAMES
    )

    # ドラゴンの描画位置（予兆中や被弾中はわずかに揺らす）
    draw_dragon = game["dragon"].copy()
    if is_telegraph:
        draw_dragon.x += random.randint(-2, 2)
        draw_dragon.y += random.randint(-2, 2)
    elif game["hit_flash_timer"] > 0:
        draw_dragon.x += random.randint(-3, 3)

    # ドラゴンの色決定（被弾中は白、予兆中は明滅、通常は赤）
    if game["hit_flash_timer"] > 0:
        current_dragon_color = WHITE
    elif is_telegraph:
        current_dragon_color = ORANGE if (game["fire_timer"] // 3) % 2 == 0 else RED
    else:
        current_dragon_color = RED

    pygame.draw.rect(screen, current_dragon_color, draw_dragon)

    # 予兆中の口元チャージ演出
    if is_telegraph:
        progress = (
            game["fire_timer"] - (FIRE_INTERVAL - TELEGRAPH_FRAMES)
        ) / TELEGRAPH_FRAMES
        charge_radius = max(4, int(16 * progress))
        charge_pos = (draw_dragon.right + 6, draw_dragon.centery)
        pygame.draw.circle(screen, YELLOW, charge_pos, charge_radius)
        pygame.draw.circle(screen, ORANGE, charge_pos, charge_radius + 3, 2)

    # プレイヤー・コイン・炎・弓矢の描画
    pygame.draw.rect(screen, WHITE, game["player"])
    pygame.draw.rect(screen, GOLD, game["coin"])

    for fire in game["fires"]:
        pygame.draw.rect(screen, ORANGE, fire)

    for arrow in game["arrows"]:
        pygame.draw.rect(screen, CYAN, arrow)

    # ドラゴンの体力バー（画面上部）
    bar_x = 240
    bar_y = 14
    bar_width = 430
    bar_height = 20
    pygame.draw.rect(screen, GRAY, (bar_x, bar_y, bar_width, bar_height))

    hp_ratio = game["dragon_hp"] / game["dragon_max_hp"]
    current_bar_width = int(bar_width * hp_ratio)
    hp_color = GREEN if hp_ratio > 0.5 else (ORANGE if hp_ratio > 0.25 else RED)
    pygame.draw.rect(screen, hp_color, (bar_x, bar_y, current_bar_width, bar_height))
    pygame.draw.rect(screen, WHITE, (bar_x, bar_y, bar_width, bar_height), 2)

    # スコア・弓矢ストック表示
    status_text = font.render(
        f"Score: {game['score']}   Arrows [SPACE]: {game['arrow_count']}",
        True,
        WHITE,
    )
    screen.blit(status_text, (15, 14))

    # 終了画面のオーバーレイ表示
    if game["state"] == "gameover":
        msg = large_font.render("GAME OVER", True, RED)
        sub = font.render(
            f"Score: {game['score']}  -  Press [R] to Retry", True, WHITE
        )
        screen.blit(msg, msg.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 25)))
        screen.blit(sub, sub.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 25)))

    elif game["state"] == "victory":
        msg = large_font.render("DRAGON DEFEATED!", True, GOLD)
        sub = font.render(
            f"Score: {game['score']}  -  Press [R] to Play Again", True, WHITE
        )
        screen.blit(msg, msg.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 25)))
        screen.blit(sub, sub.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 25)))

    pygame.display.flip()
    clock.tick(60)
