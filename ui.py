
import pygame
from entities import Player
from settings import WIDTH, HEIGHT, PLAYER_COLOR, ENEMY_COLOR, PORTAL_COLOR, TEXT_COLOR, ACCENT_COLOR, OVERLAY_BG


class UI:
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.font = pygame.font.SysFont("monospace", 17)
        self.title_font = pygame.font.SysFont("monospace", 40, bold=True)
        self.sub_font = pygame.font.SysFont("monospace", 22, bold=True)

    def draw_hud(self, player: Player, current_level: dict, status_msg: str):
        """Draw top status bars (HP, Kernel Shield, XP, Abilities) and bottom controls."""
        hud_h = 84 if player.max_shield > 0 else 68
        pygame.draw.rect(self.screen, (17, 17, 27), (0, 0, WIDTH, hud_h))
        pygame.draw.line(self.screen, (49, 50, 68), (0, hud_h), (WIDTH, hud_h), 2)

        # Row 1 Left: HP Bar (x: 16..206)
        hp_ratio = max(0.0, player.hp / player.max_hp)
        pygame.draw.rect(self.screen, (49, 50, 68), (16, 12, 190, 18), border_radius=4)
        pygame.draw.rect(self.screen, (243, 139, 168), (16, 12, int(190 * hp_ratio), 18), border_radius=4)
        hp_txt = self.font.render(f"HP {player.hp}/{player.max_hp}", True, TEXT_COLOR)
        self.screen.blit(hp_txt, (22, 12))

        # Row 2 Left: Kernel Shield Bar (appears once Step 3.6 mkinitcpio -P is collected)
        if player.max_shield > 0:
            shd_ratio = max(0.0, player.shield / player.max_shield)
            pygame.draw.rect(self.screen, (49, 50, 68), (16, 35, 190, 14), border_radius=4)
            pygame.draw.rect(self.screen, (137, 180, 250), (16, 35, int(190 * shd_ratio), 14), border_radius=4)
            shd_txt = self.font.render(
                f"SHD {int(player.shield)}/{int(player.max_shield)}",
                True,
                (17, 17, 27) if shd_ratio > 0.35 else TEXT_COLOR,
            )
            self.screen.blit(shd_txt, (22, 33))

        # Row 1 Middle: XP & Level Bar (x: 220..390)
        xp_ratio = min(1.0, player.xp / max(1, player.xp_to_next))
        pygame.draw.rect(self.screen, (49, 50, 68), (220, 12, 170, 18), border_radius=4)
        pygame.draw.rect(self.screen, ACCENT_COLOR, (220, 12, int(170 * xp_ratio), 18), border_radius=4)
        lvl_txt = self.font.render(f"Lv.{player.level} ({player.xp}/{player.xp_to_next})", True, TEXT_COLOR)
        self.screen.blit(lvl_txt, (226, 12))

        # Row 2 Middle: Active Abilities & [3] sudo Cooldown Indicator
        ab_parts = []
        if "ping" in player.abilities:
            ab_parts.append("[1]Ping:ON" if player.radar_timer > 0 else "[1]Ping")
        if "chrono" in player.abilities:
            ab_parts.append("[2]Slow:ON" if player.chrono_timer > 0 else "[2]Slow")
        if "sudo_blast" in player.abilities:
            if player.sudo_cd > 0:
                ab_parts.append(f"[3]Sudo:{player.sudo_cd:.1f}s")
            else:
                ab_parts.append("[3]Sudo:RDY")

        ab_str = " | ".join(ab_parts) if ab_parts else "Abilities: None"
        ab_color = (243, 139, 168) if ("sudo_blast" in player.abilities and player.sudo_cd <= 0) else (166, 227, 161)
        ab_txt = self.font.render(ab_str, True, ab_color)
        self.screen.blit(ab_txt, (220, 36))

        # Row 1 Right: Stage Name (x > 410, guaranteed clear of XP bar)
        stage_txt = self.font.render(current_level["name"], True, ACCENT_COLOR)
        self.screen.blit(stage_txt, (WIDTH - stage_txt.get_width() - 16, 12))

        # Row 2 Right: Current Objective
        step_info = (
            f"Run: {player.held_step.name} -> [E] Terminal"
            if player.held_step
            else (
                f"Find: {current_level['step_queue'][0].item.name}"
                if current_level["step_queue"]
                else "Stage Clear -> Enter Portal"
            )
        )
        obj_txt = self.font.render(step_info, True, (249, 226, 175))
        self.screen.blit(obj_txt, (WIDTH - obj_txt.get_width() - 16, 36))

        # Bottom Status Bar
        pygame.draw.rect(self.screen, (17, 17, 27), (0, HEIGHT - 34, WIDTH, 34))
        status_surf = self.font.render(status_msg, True, ACCENT_COLOR)
        self.screen.blit(status_surf, (16, HEIGHT - 27))


    def draw_terminal(self, term_history: list[str], term_input: str, anim_time: float, prompt_prefix: str):
        self.screen.fill((10, 12, 16))
        pygame.draw.rect(self.screen, (23, 147, 209), (24, 24, WIDTH - 48, HEIGHT - 48), width=2, border_radius=8)

        header = self.sub_font.render("ARCH LINUX INSTALLATION TTY1", True, (23, 147, 209))
        self.screen.blit(header, (48, 44))

        for idx, line in enumerate(term_history[-12:]):
            color = (166, 227, 161) if line.startswith("[OK]") else TEXT_COLOR
            self.screen.blit(self.font.render(line, True, color), (48, 95 + idx * 30))

        cursor = "_" if int(anim_time * 3) % 2 == 0 else " "
        prompt_line = f"{prompt_prefix} {term_input}{cursor}"
        self.screen.blit(self.sub_font.render(prompt_line, True, ACCENT_COLOR), (48, HEIGHT - 110))

        hint = "[ENTER] Run Command | [TAB] Auto-complete | [ESC] Exit Terminal"
        self.screen.blit(self.font.render(hint, True, (147, 153, 178)), (48, HEIGHT - 62))

    def draw_overlay_box(self, title: str, w: int = 560, h: int = 420) -> pygame.Rect:
        dim = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        dim.fill(OVERLAY_BG)
        self.screen.blit(dim, (0, 0))

        box = pygame.Rect((WIDTH - w) // 2, (HEIGHT - h) // 2, w, h)
        pygame.draw.rect(self.screen, (30, 30, 46), box, border_radius=12)
        pygame.draw.rect(self.screen, PLAYER_COLOR, box, width=2, border_radius=12)
        self.screen.blit(self.sub_font.render(title, True, ACCENT_COLOR), (box.x + 24, box.y + 20))
        return box

    def draw_menu(self):
        self.screen.fill((12, 16, 22))
        title = self.title_font.render("ARCH: TRAPPED IN TTY1", True, (23, 147, 209))
        prompt = self.sub_font.render("Press [ENTER] to Boot Live ISO", True, TEXT_COLOR)
        controls = self.font.render(
            "[WASD] Move | [SPACE] Attack | [E] Loot/Terminal | [1/2] Abilities | [I] Bag | [M] Map",
            True,
            (147, 153, 178),
        )
        self.screen.blit(title, ((WIDTH - title.get_width()) // 2, HEIGHT // 3))
        self.screen.blit(prompt, ((WIDTH - prompt.get_width()) // 2, HEIGHT // 2))
        self.screen.blit(controls, ((WIDTH - controls.get_width()) // 2, HEIGHT // 2 + 55))

    def draw_pause(self):
        box = self.draw_overlay_box("SYSTEM SUSPENDED (PAUSED)", 440, 240)
        lines = ["Press [ESC] or [P] to Resume", "Press [Q] to Quit to Main Menu"]
        for idx, line in enumerate(lines):
            self.screen.blit(self.font.render(line, True, TEXT_COLOR), (box.x + 28, box.y + 85 + idx * 38))

    def draw_game_over(self):
        box = self.draw_overlay_box("KERNEL PANIC — DEFEATED", 460, 240)
        lines = ["Press [R] to Reboot from Live ISO", "Press [Q] to Quit to Main Menu"]
        for idx, line in enumerate(lines):
            self.screen.blit(self.font.render(line, True, TEXT_COLOR), (box.x + 28, box.y + 85 + idx * 38))

    def draw_victory(self):
        box = self.draw_overlay_box("ARCH LINUX INSTALLED!", 520, 260)
        lines = [
            "You escaped TTY1 and booted into Openbox!",
            "Press [R] to Reinstall from Scratch",
            "Press [Q] to Quit to Main Menu",
        ]
        for idx, line in enumerate(lines):
            self.screen.blit(self.font.render(line, True, TEXT_COLOR), (box.x + 28, box.y + 80 + idx * 38))

    def draw_inventory(self, player):
        box = self.draw_overlay_box(f"BAG & INSTALL LOG ({len(player.completed_steps)}/19 Steps)", 640, 460)
        for idx, item in enumerate(player.inventory):
            prefix = "> " if idx == player.selected_idx else "  "
            eq = " (EQUIPPED)" if item == player.equipped_weapon else ""
            color = ACCENT_COLOR if idx == player.selected_idx else TEXT_COLOR
            self.screen.blit(self.font.render(f"{prefix}{item.name}{eq}", True, color), (box.x + 24, box.y + 70 + idx * 28))

        if player.inventory:
            sel = player.inventory[player.selected_idx]
            self.screen.blit(self.font.render(sel.desc, True, (166, 227, 161)), (box.x + 24, box.bottom - 115))

        if player.completed_steps:
            last = player.completed_steps[-1]
            self.screen.blit(
                self.font.render(f"Last Step: {last.name} -> {last.desc}", True, (249, 226, 175)),
                (box.x + 24, box.bottom - 80),
            )

        hint = "[Up/Down] Select | [U/Enter] Use/Equip | [I/ESC] Close"
        self.screen.blit(self.font.render(hint, True, (147, 153, 178)), (box.x + 24, box.bottom - 38))

    def draw_map(self, player, lvl: dict):
        box = self.draw_overlay_box(f"MAP: {lvl['name']}", 520, 510)
        map_size = 380
        map_rect = pygame.Rect(box.centerx - map_size // 2, box.y + 65, map_size, map_size)
        pygame.draw.rect(self.screen, lvl["bg_color"], map_rect)
        pygame.draw.rect(self.screen, (147, 153, 178), map_rect, width=2)

        scale = map_size / lvl["world_size"][0]

        for pond in lvl["ponds"]:
            pygame.draw.rect(
                self.screen,
                lvl["water_color"],
                pygame.Rect(map_rect.x + pond.x * scale, map_rect.y + pond.y * scale, pond.w * scale, pond.h * scale),
            )
        for wall in lvl["walls"]:
            pygame.draw.rect(
                self.screen,
                lvl["wall_color"],
                pygame.Rect(map_rect.x + wall.x * scale, map_rect.y + wall.y * scale, wall.w * scale, wall.h * scale),
            )
        for term in lvl["terminals"]:
            pygame.draw.rect(
                self.screen,
                (166, 227, 161),
                pygame.Rect(map_rect.x + term.rect.x * scale, map_rect.y + term.rect.y * scale, 8, 8),
            )
        for portal in lvl["portals"]:
            pygame.draw.circle(
                self.screen,
                PORTAL_COLOR,
                (int(map_rect.x + portal.rect.centerx * scale), int(map_rect.y + portal.rect.centery * scale)),
                6,
            )

        if not player.held_step and lvl["step_queue"]:
            nxt = lvl["step_queue"][0]
            pygame.draw.circle(
                self.screen,
                (249, 226, 175),
                (int(map_rect.x + nxt.rect.centerx * scale), int(map_rect.y + nxt.rect.centery * scale)),
                6,
            )

        if player.radar_timer > 0:
            for enemy in lvl["enemies"]:
                pygame.draw.circle(
                    self.screen,
                    ENEMY_COLOR,
                    (int(map_rect.x + enemy.rect.centerx * scale), int(map_rect.y + enemy.rect.centery * scale)),
                    3,
                )

        px = int(map_rect.x + player.rect.centerx * scale)
        py = int(map_rect.y + player.rect.centery * scale)
        pygame.draw.circle(self.screen, PLAYER_COLOR, (px, py), 5)

        legend = "Blue: You | Yellow: Artifact | Green: Terminal | Purple: Portal"
        self.screen.blit(self.font.render(legend, True, TEXT_COLOR), (box.x + 24, box.bottom - 36))
