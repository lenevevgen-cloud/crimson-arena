"""
Модуль hud.py — интерфейс игрока (HUD) и все игровые экраны:
меню, пауза, выбор улучшений, завершение уровня, смерть и победа.
"""

from __future__ import annotations

import math
from typing import Dict, List, Optional, Tuple

import pygame

from monsters import Monster
from player import Player
from upgrades import UpgradeDef
from shop import SHOP_MAP, SHOP_POOL
from weapons import WEAPON_ORDER, WEAPONS


class HUD:
    """Отрисовка интерфейса и интерактивных кнопок."""

    def __init__(self, screen_w: int, screen_h: int) -> None:
        self.w = screen_w
        self.h = screen_h
        self.font_xs = pygame.font.SysFont("arial", 13, bold=True)
        self.font_sm = pygame.font.SysFont("arial", 16, bold=True)
        self.font_md = pygame.font.SysFont("arial", 24, bold=True)
        self.font_lg = pygame.font.SysFont("arial", 46, bold=True)
        self.font_xl = pygame.font.SysFont("arial", 58, bold=True)

        # Прямоугольники кликабельных элементов
        self.menu_start_rect = pygame.Rect(0, 0, 260, 56)
        self.menu_quit_rect = pygame.Rect(0, 0, 260, 48)
        self.restart_rect = pygame.Rect(0, 0, 260, 54)
        self.gameover_menu_rect = pygame.Rect(0, 0, 260, 48)
        self.next_level_rect = pygame.Rect(0, 0, 280, 54)
        self.upgrade_rects: List[pygame.Rect] = []
        self.menu_records_rect = pygame.Rect(0, 0, 260, 48)
        self.shop_rects: List[pygame.Rect] = []

    def draw_hud(
        self,
        surf: pygame.Surface,
        player: Player,
        level_name: str,
        wave_num: int,
        total_waves: int,
        weapon_sprites: Dict[str, pygame.Surface],
        boss: Optional[Monster] = None,
    ) -> None:
        """Рисует боевой HUD поверх экрана."""
        # --- Левый верхний угол: HP, XP, Рывок ---
        panel = pygame.Surface((290, 108), pygame.SRCALPHA)
        panel.fill((14, 16, 22, 185))
        surf.blit(panel, (14, 14))
        pygame.draw.rect(surf, (60, 68, 86), (14, 14, 290, 108), 2, border_radius=6)

        # Полоса HP
        hp_ratio = max(0.0, min(1.0, player.hp / max(1.0, player.max_hp)))
        pygame.draw.rect(surf, (38, 22, 26), (26, 26, 266, 22), border_radius=4)
        pygame.draw.rect(surf, (220, 52, 62), (26, 26, int(266 * hp_ratio), 22), border_radius=4)
        hp_txt = self.font_sm.render(f"HP: {int(player.hp)} / {int(player.max_hp)}", True, (250, 250, 255))
        surf.blit(hp_txt, (34, 28))

        # Полоса опыта + Уровень
        xp_ratio = max(0.0, min(1.0, player.xp / max(1, player.xp_to_next)))
        pygame.draw.rect(surf, (20, 32, 46), (26, 56, 266, 18), border_radius=4)
        pygame.draw.rect(surf, (70, 195, 255), (26, 56, int(266 * xp_ratio), 18), border_radius=4)
        xp_txt = self.font_xs.render(f"Ур. {player.level}  ({player.xp}/{player.xp_to_next} XP)", True, (235, 248, 255))
        surf.blit(xp_txt, (34, 57))

        # Индикатор рывка с зарядами (двойной рывок из магазина)
        dash_ready = player.dash_charges > 0
        dash_col = (100, 235, 200) if dash_ready else (130, 140, 160)
        charges = f" x{player.dash_charges}" if player.max_dash_charges > 1 else ""
        dash_label = f"РЫВОК [Space]: ГОТОВ{charges}" if dash_ready else f"РЫВОК: {max(0.0, player.dash_cd_timer):.1f}с"
        surf.blit(self.font_xs.render(dash_label, True, dash_col), (26, 84))

        # --- Правый верхний угол: уровень, волна, счёт, монеты ---
        rpanel = pygame.Surface((260, 104), pygame.SRCALPHA)
        rpanel.fill((14, 16, 22, 185))
        rx = self.w - 274
        surf.blit(rpanel, (rx, 14))
        pygame.draw.rect(surf, (60, 68, 86), (rx, 14, 260, 104), 2, border_radius=6)
        surf.blit(self.font_sm.render(level_name, True, (255, 215, 110)), (rx + 12, 22))
        surf.blit(self.font_sm.render(f"Волна: {wave_num} / {total_waves}", True, (215, 225, 240)), (rx + 12, 46))
        surf.blit(self.font_sm.render(f"Счёт: {player.score}", True, (130, 245, 175)), (rx + 12, 70))
        surf.blit(self.font_xs.render(f"Монеты: {player.coins}", True, (255, 210, 80)), (rx + 12, 94))

        # --- Полоса Босса ---
        if boss is not None and not boss.dead:
            bw = 480
            bx = (self.w - bw) // 2
            by = 18
            pygame.draw.rect(surf, (20, 16, 22), (bx - 4, by - 4, bw + 8, 38), border_radius=6)
            pygame.draw.rect(surf, (190, 45, 70), (bx - 4, by - 4, bw + 8, 38), 2, border_radius=6)
            bratio = max(0.0, boss.hp / max(1.0, boss.max_hp))
            bar_col = (210, 35, 65) if boss.phase == 1 else (255, 85, 35)
            pygame.draw.rect(surf, (45, 20, 28), (bx, by + 16, bw, 14), border_radius=3)
            pygame.draw.rect(surf, bar_col, (bx, by + 16, int(bw * bratio), 14), border_radius=3)
            phase_txt = "ФАЗА II: ЯРОСТЬ" if boss.phase == 2 else "ФАЗА I"
            btitle = self.font_xs.render(f"{boss.spec.name} ({phase_txt}) — {int(boss.hp)}/{int(boss.max_hp)}", True, (255, 230, 230))
            surf.blit(btitle, (bx + 4, by - 1))

        # --- Нижняя панель оружия (слоты 1-9) ---
        count = len(WEAPON_ORDER)
        gap = 8
        slot_w = max(84, (self.w - 28 - gap * (count - 1)) // count)
        slot_h = 56
        total_w = count * slot_w + (count - 1) * gap
        sx0 = (self.w - total_w) // 2
        sy0 = self.h - slot_h - 14

        # Индикатор разгона минигана над панелью оружия
        if player.current_weapon == "minigun":
            spin = getattr(player, "spinup", 0.0)
            bar_w = 180
            bar_x = (self.w - bar_w) // 2
            bar_y = self.h - 56 - 30
            pygame.draw.rect(surf, (18, 20, 26), (bar_x - 2, bar_y - 2, bar_w + 4, 12), border_radius=4)
            spin_col = (120, 128, 145) if spin < 0.99 else (255, 205, 90)
            pygame.draw.rect(surf, spin_col, (bar_x, bar_y, int(bar_w * spin), 8), border_radius=3)
            label = "МИНИГАН: ПОЛНЫЙ РАЗГОН" if spin >= 0.99 else f"РАЗГОН: {int(spin * 100)}%"
            surf.blit(self.font_xs.render(label, True, spin_col), (bar_x, bar_y - 15))

        for idx, wid in enumerate(WEAPON_ORDER):
            spec = WEAPONS[wid]
            x = sx0 + idx * (slot_w + gap)
            owned = wid in getattr(player, "owned_weapons", ())
            empty = (not spec.infinite_ammo) and player.ammo.get(wid, 0) <= 0
            usable = owned and (not empty)
            active = player.current_weapon == wid and usable
            bg = (40, 52, 72, 225) if active else ((16, 20, 28, 190) if usable else (10, 12, 16, 150))
            border = (255, 210, 80) if active else ((65, 72, 90) if usable else (36, 40, 50))

            slot_surf = pygame.Surface((slot_w, slot_h), pygame.SRCALPHA)
            slot_surf.fill(bg)
            surf.blit(slot_surf, (x, sy0))
            pygame.draw.rect(surf, border, (x, sy0, slot_w, slot_h), 2 if active else 1, border_radius=6)

            name_col = (240, 240, 245) if usable else (95, 100, 112)
            name_txt = self.font_xs.render(f"[{spec.slot}] {spec.name}", True, name_col)
            if name_txt.get_width() > slot_w - 12:
                name_txt = pygame.transform.smoothscale(
                    name_txt, (slot_w - 12, name_txt.get_height()))
            surf.blit(name_txt, (x + 6, sy0 + 4))
            wspr = weapon_sprites.get(wid)
            if wspr is not None:
                spr = wspr.copy() if not owned else wspr
                if not owned:
                    spr.set_alpha(60)
                surf.blit(spr, (x + 8, sy0 + 24))
            if not owned:
                # Значок замка на неоткрытом слоте
                pygame.draw.rect(surf, (140, 145, 155), (x + slot_w - 22, sy0 + 4, 14, 10), 1, border_radius=2)
                pygame.draw.arc(surf, (140, 145, 155), (x + slot_w - 20, sy0 - 1, 10, 9), 0, math.pi, 2)

            if not owned:
                ammo_str, ammo_col = "—", (95, 100, 112)
            elif spec.infinite_ammo:
                ammo_str, ammo_col = "∞", (140, 245, 175)
            else:
                ammo_str = str(player.ammo.get(wid, 0))
                ammo_col = (140, 245, 175) if player.ammo.get(wid, 0) > 0 else (235, 80, 80)
            atxt = self.font_sm.render(ammo_str, True, ammo_col)
            surf.blit(atxt, (x + slot_w - atxt.get_width() - 8, sy0 + 27))

    def draw_menu(self, surf: pygame.Surface, mouse_pos: Tuple[int, int]) -> None:
        """Главное меню игры."""
        surf.fill((18, 21, 28))
        title = self.font_xl.render("CRIMSON ARENA", True, (235, 65, 75))
        sub = self.font_md.render("Top-Down Survival Shooter • 5 уровней • Босс • 20 улучшений • 9 стволов", True, (185, 195, 215))
        surf.blit(title, (self.w // 2 - title.get_width() // 2, 110))
        surf.blit(sub, (self.w // 2 - sub.get_width() // 2, 185))

        controls = [
            "WASD — движение   |   Мышь — прицел   |   ЛКМ — стрельба",
            "1–9 или колесо мыши — смена оружия   |   Space — рывок (двойной)",
            "Q — орбитальный удар   |   E — замедление времени   |   Esc / P — пауза",
        ]
        for i, line in enumerate(controls):
            t = self.font_sm.render(line, True, (150, 165, 190))
            surf.blit(t, (self.w // 2 - t.get_width() // 2, 245 + i * 26))

        self.menu_start_rect.center = (self.w // 2, 356)
        self.menu_records_rect.center = (self.w // 2, 428)
        self.menu_quit_rect.center = (self.w // 2, 500)
        self._draw_button(surf, self.menu_start_rect, "НАЧАТЬ ИГРУ", mouse_pos, (195, 48, 60))
        self._draw_button(surf, self.menu_records_rect, "РЕКОРДЫ", mouse_pos, (55, 62, 78))
        self._draw_button(surf, self.menu_quit_rect, "ВЫХОД", mouse_pos, (55, 62, 78))

    def draw_pause(self, surf: pygame.Surface) -> None:
        """Оверлей паузы."""
        overlay = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        overlay.fill((10, 12, 18, 175))
        surf.blit(overlay, (0, 0))
        t1 = self.font_lg.render("ПАУЗА", True, (245, 245, 250))
        t2 = self.font_sm.render("Нажмите Esc или P чтобы продолжить • R — рестарт", True, (190, 200, 220))
        surf.blit(t1, (self.w // 2 - t1.get_width() // 2, self.h // 2 - 50))
        surf.blit(t2, (self.w // 2 - t2.get_width() // 2, self.h // 2 + 16))

    def draw_upgrade_screen(
        self,
        surf: pygame.Surface,
        choices: List[UpgradeDef],
        player: Player,
        icons: Dict[str, pygame.Surface],
        mouse_pos: Tuple[int, int],
    ) -> None:
        """Экран выбора одного из 3 улучшений при левел-апе."""
        overlay = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        overlay.fill((10, 12, 20, 200))
        surf.blit(overlay, (0, 0))

        title = self.font_lg.render(f"УРОВЕНЬ {player.level}!", True, (255, 220, 90))
        sub = self.font_sm.render("Выберите одно улучшение (клик или клавиши 1, 2, 3):", True, (215, 225, 240))
        surf.blit(title, (self.w // 2 - title.get_width() // 2, 95))
        surf.blit(sub, (self.w // 2 - sub.get_width() // 2, 158))

        card_w, card_h = 250, 240
        gap = 24
        total = len(choices) * card_w + max(0, len(choices) - 1) * gap
        x0 = (self.w - total) // 2
        y0 = 215
        self.upgrade_rects = []

        for idx, upg in enumerate(choices):
            rect = pygame.Rect(x0 + idx * (card_w + gap), y0, card_w, card_h)
            self.upgrade_rects.append(rect)
            hovered = rect.collidepoint(mouse_pos)
            bg = (44, 52, 72) if hovered else (28, 33, 46)
            border = (255, 215, 85) if hovered else (80, 92, 118)
            pygame.draw.rect(surf, bg, rect, border_radius=10)
            pygame.draw.rect(surf, border, rect, 2, border_radius=10)

            icon = icons.get(upg.uid)
            if icon is not None:
                surf.blit(icon, (rect.centerx - 20, rect.y + 22))

            cur_lvl = player.upgrades.get_level(upg.uid)
            lvl_txt = self.font_xs.render(f"Ранг {cur_lvl} → {cur_lvl + 1} / {upg.max_level}", True, (130, 230, 255))
            surf.blit(lvl_txt, (rect.centerx - lvl_txt.get_width() // 2, rect.y + 72))

            name_txt = self.font_md.render(upg.name, True, (250, 250, 255))
            surf.blit(name_txt, (rect.centerx - name_txt.get_width() // 2, rect.y + 100))

            self._draw_wrapped_text(surf, upg.description, rect.x + 16, rect.y + 140, card_w - 32, (200, 210, 225))

            key_hint = self.font_xs.render(f"Клавиша [{idx + 1}]", True, (255, 210, 95))
            surf.blit(key_hint, (rect.centerx - key_hint.get_width() // 2, rect.bottom - 28))

    def draw_level_clear(self, surf: pygame.Surface, level_name: str, player: Player, mouse_pos: Tuple[int, int]) -> None:
        """Короткий экран результата после прохождения уровня."""
        overlay = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        overlay.fill((12, 16, 24, 200))
        surf.blit(overlay, (0, 0))

        t1 = self.font_lg.render("УРОВЕНЬ ПРОЙДЕН!", True, (110, 240, 155))
        t2 = self.font_md.render(level_name, True, (235, 240, 250))
        t3 = self.font_sm.render(
            f"Счёт: {player.score}   |   Убито монстров: {player.kills}   |   Уровень героя: {player.level}",
            True,
            (200, 215, 230),
        )
        surf.blit(t1, (self.w // 2 - t1.get_width() // 2, 175))
        surf.blit(t2, (self.w // 2 - t2.get_width() // 2, 240))
        surf.blit(t3, (self.w // 2 - t3.get_width() // 2, 290))

        self.next_level_rect.center = (self.w // 2, 385)
        self._draw_button(surf, self.next_level_rect, "СЛЕДУЮЩИЙ УРОВЕНЬ", mouse_pos, (48, 155, 95))

    def draw_game_over(
        self, surf: pygame.Surface, player: Player, level_num: int, victory: bool,
        mouse_pos: Tuple[int, int], entries=None,
    ) -> None:
        """Экран смерти или полной победы."""
        overlay = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        overlay.fill((14, 10, 14, 215))
        surf.blit(overlay, (0, 0))

        title_text = "ПОБЕДА!" if victory else "ВЫ ПОГИБЛИ"
        title_col = (255, 215, 80) if victory else (235, 65, 70)
        t1 = self.font_xl.render(title_text, True, title_col)
        sub = "Владыка повержен — арена зачищена!" if victory else f"Вы пали на уровне {level_num}"
        t2 = self.font_md.render(sub, True, (230, 230, 240))
        t3 = self.font_sm.render(
            f"Итоговый счёт: {player.score}   |   Убито: {player.kills}   |   Уровень героя: {player.level}",
            True,
            (195, 205, 220),
        )
        surf.blit(t1, (self.w // 2 - t1.get_width() // 2, 165))
        surf.blit(t2, (self.w // 2 - t2.get_width() // 2, 245))
        surf.blit(t3, (self.w // 2 - t3.get_width() // 2, 295))

        self.restart_rect.center = (self.w // 2, 390)
        self._draw_button(surf, self.restart_rect, "ИГРАТЬ СНОВА", mouse_pos, (195, 52, 65))

        self.gameover_menu_rect.center = (self.w // 2, 455)
        self._draw_button(surf, self.gameover_menu_rect, "В МЕНЮ", mouse_pos, (55, 62, 78))

        # Топ-5 забегов прямо на экране результата
        if entries:
            panel = pygame.Rect(self.w - 345, 110, 315, 260)
            pygame.draw.rect(surf, (24, 28, 40), panel, border_radius=10)
            pygame.draw.rect(surf, (60, 68, 86), panel, 2, border_radius=10)
            head = self.font_md.render("ТОП-5 ЗАБЕГОВ", True, (235, 170, 90))
            surf.blit(head, (panel.centerx - head.get_width() // 2, panel.y + 12))
            for i, e in enumerate(entries[:5]):
                y = panel.y + 62 + i * 36
                is_current = e.score == player.score and e.kills == player.kills
                col = (255, 210, 80) if is_current else (220, 226, 240)
                surf.blit(self.font_sm.render(f"{i + 1}.", True, col), (panel.x + 16, y))
                surf.blit(self.font_sm.render(str(e.score), True, col), (panel.x + 55, y))
                info = self.font_xs.render(f"герой ур.{e.hero_level} • лв.{e.reached_level}", True, (150, 160, 185))
                surf.blit(info, (panel.x + 150, y + 3))

    def draw_shop_screen(self, surf, player, shop_state, mouse_pos) -> None:
        """Магазин улучшений между уровнями: все карточки, клик — покупка."""
        surf.fill((16, 19, 27))

        title = self.font_lg.render("МАГАЗИН УЛУЧШЕНИЙ", True, (255, 215, 90))
        info = self.font_sm.render(
            f"Монеты: {player.coins}   |   Покупки действуют до конца забега",
            True, (215, 225, 240),
        )
        surf.blit(title, (self.w // 2 - title.get_width() // 2, 40))
        surf.blit(info, (self.w // 2 - info.get_width() // 2, 100))

        card_w, card_h = 210, 132
        gap_x, gap_y = 24, 14
        cols = 4
        rows = (len(SHOP_POOL) + cols - 1) // cols
        total_w = cols * card_w + (cols - 1) * gap_x
        x0 = (self.w - total_w) // 2
        y0 = 148

        self.shop_rects = []

        for idx, item in enumerate(SHOP_POOL):
            col, row = idx % cols, idx // cols
            rect = pygame.Rect(x0 + col * (card_w + gap_x), y0 + row * (card_h + gap_y), card_w, card_h)
            self.shop_rects.append(rect)

            rank = player.shop_rank(item.uid)
            locked = item.requires is not None and player.shop_rank(item.requires) <= 0
            maxed = rank >= item.max_rank
            price = shop_state.price_of(item.uid)
            afford = player.coins >= price

            hovered = rect.collidepoint(mouse_pos) and not locked and not maxed
            if locked:
                bg = (22, 20, 26)
            elif maxed:
                bg = (30, 46, 34)
            else:
                bg = (44, 52, 68) if hovered else (32, 38, 52)
            pygame.draw.rect(surf, bg, rect, border_radius=10)
            border = (140, 220, 120) if maxed else ((255, 210, 80) if (afford and not locked) else (70, 76, 94))
            pygame.draw.rect(surf, border, rect, 2, border_radius=10)

            surf.blit(self.font_xs.render(item.name, True, (240, 240, 245) if not locked else (120, 120, 130)), (rect.x + 10, rect.y + 7))
            self._draw_wrapped_text(surf, item.description, rect.x + 10, rect.y + 26, card_w - 20, (200, 210, 225) if not locked else (110, 110, 120), font=self.font_xs, line_h=15, max_lines=4)

            if locked:
                req_name = SHOP_MAP[item.requires].name
                self._draw_wrapped_text(surf, f"Требуется: {req_name}", rect.x + 10, rect.bottom - 34, card_w - 20, (235, 130, 90), font=self.font_xs, line_h=13, max_lines=2)
            elif maxed:
                t = self.font_xs.render("МАКС. РАНГ", True, (140, 220, 120))
                surf.blit(t, (rect.x + 10, rect.bottom - 22))
            else:
                t = self.font_sm.render(str(price), True, (255, 210, 80) if afford else (235, 90, 90))
                surf.blit(t, (rect.x + 12, rect.bottom - 28))
                rank_t = self.font_xs.render(f"ранг {rank}/{item.max_rank}", True, (170, 180, 200))
                surf.blit(rank_t, (rect.right - rank_t.get_width() - 10, rect.bottom - 22))

        self.next_level_rect.center = (self.w // 2, self.h - 44)
        self._draw_button(surf, self.next_level_rect, "СЛЕДУЮЩИЙ УРОВЕНЬ [Enter]", mouse_pos, (48, 155, 95))

    def draw_records_screen(self, surf, entries, mouse_pos) -> None:
        """Таблица рекордов: топ-10 забегов."""
        surf.fill((18, 21, 28))
        title = self.font_lg.render("ТАБЛИЦА РЕКОРДОВ", True, (255, 215, 90))
        surf.blit(title, (self.w // 2 - title.get_width() // 2, 60))

        panel = pygame.Rect((self.w - 760) // 2, 140, 760, 380)
        pygame.draw.rect(surf, (24, 28, 40), panel, border_radius=10)
        pygame.draw.rect(surf, (60, 68, 86), panel, 2, border_radius=10)

        headers = ["Место", "Счёт", "Убийства", "Герой ур.", "Уровень", "Дата"]
        col_x = [panel.x + 24, panel.x + 130, panel.x + 260, panel.x + 410, panel.x + 540, panel.x + 620]
        for hx, label in zip(col_x, headers):
            surf.blit(self.font_sm.render(label, True, (235, 170, 90)), (hx, panel.y + 14))

        if not entries:
            t = self.font_md.render("Пока нет записей — сыграйте забег!", True, (170, 180, 200))
            surf.blit(t, (self.w // 2 - t.get_width() // 2, panel.centery))

        for i, e in enumerate(entries):
            y = panel.y + 52 + i * 32
            if i % 2 == 0:
                pygame.draw.rect(surf, (30, 35, 50), (panel.x + 10, y - 6, panel.w - 20, 28), border_radius=4)
            surf.blit(self.font_sm.render(str(i + 1), True, (230, 230, 240)), (col_x[0], y))
            surf.blit(self.font_sm.render(str(e.score), True, (255, 215, 90)), (col_x[1], y))
            surf.blit(self.font_sm.render(str(e.kills), True, (230, 230, 240)), (col_x[2], y))
            surf.blit(self.font_sm.render(str(e.hero_level), True, (230, 230, 240)), (col_x[3], y))
            surf.blit(self.font_sm.render(f"{e.reached_level}/5", True, (230, 230, 240)), (col_x[4], y))
            surf.blit(self.font_xs.render(e.date, True, (150, 160, 185)), (col_x[5], y))

        self.menu_quit_rect.center = (self.w // 2, self.h - 60)
        self._draw_button(surf, self.menu_quit_rect, "НАЗАД [Esc]", mouse_pos, (55, 62, 78))

    def _draw_button(
        self,
        surf: pygame.Surface,
        rect: pygame.Rect,
        label: str,
        mouse_pos: Tuple[int, int],
        base_color: Tuple[int, int, int],
    ) -> None:
        hovered = rect.collidepoint(mouse_pos)
        col = tuple(min(255, c + 28) for c in base_color) if hovered else base_color
        pygame.draw.rect(surf, col, rect, border_radius=8)
        pygame.draw.rect(surf, (235, 240, 250), rect, 2, border_radius=8)
        txt = self.font_md.render(label, True, (255, 255, 255))
        surf.blit(txt, (rect.centerx - txt.get_width() // 2, rect.centery - txt.get_height() // 2))

    def _draw_wrapped_text(
        self,
        surf: pygame.Surface,
        text: str,
        x: int,
        y: int,
        max_w: int,
        color: Tuple[int, int, int],
        font: pygame.font.Font | None = None,
        line_h: int = 22,
        max_lines: int | None = None,
    ) -> None:
        font = font or self.font_sm
        words = text.split(" ")
        line = ""
        cy = y
        drawn = 0
        for w in words:
            test = (line + " " + w).strip()
            if font.size(test)[0] <= max_w:
                line = test
            else:
                surf.blit(font.render(line, True, color), (x, cy))
                drawn += 1
                if max_lines is not None and drawn >= max_lines:
                    return
                cy += line_h
                line = w
        if line:
            surf.blit(font.render(line, True, color), (x, cy))
