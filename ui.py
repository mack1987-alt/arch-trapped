
import pygame
from settings import WIDTH, HEIGHT, PLAYER_COLOR, ENEMY_COLOR, PORTAL_COLOR, TEXT_COLOR, ACCENT_COLOR, OVERLAY_BG


class UI:
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.font = pygame.font.SysFont("monospace", 17)
        self.title_font = pygame.font.SysFont("monospace", 40, bold=True)
        self.sub_font = pygame.font.SysFont("monospace", 22, bold=True)

    def draw_hud(self, player, lvl: dict, status_msg: str):
        pygame.draw.rect(self.screen, (17, 17, 27), (0, 0, WIDTH, 42))
        if player.held_step:
            obj = f"Carry '{player.held_step.name}' -> Terminal"
        elif lvl["step_queue"]:
            obj = f"Find: {lvl['step_queue'][0].item.name}"
        else:
            obj = "Stage Ready -> Enter Portal"

        hud = (
            f"Lv.{player.level} | HP:{player.hp}/{player.max_hp} "
            f"ATK:{player.total_atk} DEF:{player.defense} | {obj}"
        )
        self.screen.blit(self.font.render(hud, True, TEXT_COLOR), (10, 11))

        pygame.draw.rect(self.screen, (17, 17, 27), (0, HEIGHT - 34, WIDTH, 34))
        self.screen.blit(self.font.render(status_msg, True, ACCENT_COLOR), (12, HEIGHT - 26))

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
