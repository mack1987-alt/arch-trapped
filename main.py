import sys
import random
import pygame
from settings import WIDTH, HEIGHT, TILE_SIZE, FPS, PLAYER_COLOR, ENEMY_COLOR, PORTAL_COLOR, TEXT_COLOR, ACCENT_COLOR, OVERLAY_BG
from entities import Player, Item, WorldLoot
from levels import build_level

class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Arch: Trapped in TTY1")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("monospace", 17)
        self.title_font = pygame.font.SysFont("monospace", 40, bold=True)
        self.sub_font = pygame.font.SysFont("monospace", 22, bold=True)

        self.state = "MENU"
        self.status_msg = "Find the glowing yellow artifact, then run it at a green Terminal!"
        self.anim_time = 0.0
        self.teleport_timer = 0.0
        self.term_input = ""
        self.term_history: list[str] = []
        self.reset_game()

    def reset_game(self):
        self.player = Player(400, 400)
        self.camera = pygame.Vector2(0, 0)
        self.levels_cache: dict[str, dict] = {}
        self.load_level("meadow", (400, 400))

    def load_level(self, level_id: str, spawn_pos: tuple[int, int]):
        if level_id not in self.levels_cache:
            self.levels_cache[level_id] = build_level(level_id)
        self.current_level = self.levels_cache[level_id]
        self.player.pos = pygame.Vector2(spawn_pos)
        self.player.rect.topleft = spawn_pos
        self.status_msg = f"Entered {self.current_level['name']}"

    def update_camera(self):
        world_w, world_h = self.current_level["world_size"]
        target_x = self.player.rect.centerx - WIDTH // 2
        target_y = self.player.rect.centery - HEIGHT // 2
        self.camera.x = max(0, min(world_w - WIDTH, target_x))
        self.camera.y = max(0, min(world_h - HEIGHT, target_y))

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type != pygame.KEYDOWN:
                continue

            if self.state == "MENU":
                if event.key == pygame.K_RETURN:
                    self.reset_game()
                    self.state = "PLAYING"
                elif event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()

            elif self.state in ("GAME_OVER", "VICTORY"):
                if event.key == pygame.K_r:
                    self.reset_game()
                    self.state = "PLAYING"
                elif event.key == pygame.K_q:
                    self.state = "MENU"

            elif self.state == "TERMINAL":
                self.handle_terminal_key(event)

            elif self.state == "PLAYING":
                if event.key in (pygame.K_ESCAPE, pygame.K_p):
                    self.state = "PAUSE"
                elif event.key in (pygame.K_i, pygame.K_TAB):
                    self.state = "INVENTORY"
                elif event.key == pygame.K_m:
                    self.state = "MAP"
                elif event.key == pygame.K_SPACE:
                    self.perform_attack()
                elif event.key == pygame.K_e:
                    self.interact()
                elif event.key == pygame.K_1 and "ping" in self.player.abilities:
                    self.player.radar_timer = 8.0
                    self.status_msg = "ABILITY: Ping Beacon Radar active for 8s! (Check Map [M])"
                elif event.key == pygame.K_2 and "chrono" in self.player.abilities:
                    self.player.chrono_timer = 6.0
                    self.status_msg = "ABILITY: NTP Chrono-Slow active for 6s! Enemies slowed!"

            elif self.state == "PAUSE":
                if event.key in (pygame.K_ESCAPE, pygame.K_p):
                    self.state = "PLAYING"
                elif event.key == pygame.K_q:
                    self.state = "MENU"

            elif self.state == "INVENTORY":
                if event.key in (pygame.K_i, pygame.K_TAB, pygame.K_ESCAPE):
                    self.state = "PLAYING"
                elif event.key in (pygame.K_UP, pygame.K_w) and self.player.inventory:
                    self.player.selected_idx = (self.player.selected_idx - 1) % len(self.player.inventory)
                elif event.key in (pygame.K_DOWN, pygame.K_s) and self.player.inventory:
                    self.player.selected_idx = (self.player.selected_idx + 1) % len(self.player.inventory)
                elif event.key in (pygame.K_u, pygame.K_RETURN):
                    self.status_msg = self.player.use_selected_item()

            elif self.state == "MAP":
                if event.key in (pygame.K_m, pygame.K_ESCAPE):
                    self.state = "PLAYING"

    def handle_terminal_key(self, event: pygame.event.Event):
        step = self.player.held_step
        if event.key == pygame.K_ESCAPE:
            self.state = "PLAYING"
        elif event.key == pygame.K_TAB and step:
            self.term_input = step.command
        elif event.key == pygame.K_BACKSPACE:
            self.term_input = self.term_input[:-1]
        elif event.key == pygame.K_RETURN and step:
            typed = self.term_input.strip()
            self.term_history.append(f"root@archiso ~ # {typed}")
            if typed == step.command:
                self.term_history.append(f"[OK] Executed {step.desc}")
                self.player.completed_steps.append(step)
                self.player.held_step = None
                self.term_input = ""
                xp_msg = self.player.gain_xp(75)
                self.status_msg = f"Executed {step.name}! {xp_msg}"

                if step.name == "Live ISO Spark":
                    self.player.pos = pygame.Vector2(980, 620)
                    self.player.rect.topleft = (980, 620)
                    self.teleport_timer = 0.65

                if self.current_level["id"] == "cavern" and not self.current_level["step_queue"]:
                    self.state = "VICTORY"
                else:
                    self.state = "PLAYING"
            else:
                self.term_history.append(f"zsh: command not found: {typed} (Expected: {step.command})")
                self.term_input = ""
        elif event.unicode and event.unicode.isprintable():
            self.term_input += event.unicode

    def apply_artifact_perk(self, item: Item) -> str:
        xp_msg = self.player.gain_xp(50)
        perk_msg = ""
        if item.ability == "ping":
            self.player.abilities.append("ping")
            perk_msg = " | Unlocked [1] Ping Radar!"
        elif item.ability == "chrono":
            self.player.abilities.append("chrono")
            perk_msg = " | Unlocked [2] Chrono Slow!"
        elif item.ability == "cleaver":
            blade = Item("Partition Cleaver", "weapon", 24, "Carves sectors & enemies (+24 ATK).")
            self.player.inventory.append(blade)
            self.player.equipped_weapon = blade
            perk_msg = " | Equipped Partition Cleaver (+24 ATK)!"
        elif item.ability == "pacstrap":
            self.player.max_hp += 40
            self.player.hp = self.player.max_hp
            perk_msg = " | Base System Synced (+40 Max HP)!"
        return f"Collected {item.name} ({xp_msg}){perk_msg}"

    def perform_attack(self):
        self.player.start_attack()
        hits = 0
        for enemy in self.current_level["enemies"][:]:
            if self.player.attack_rect.colliderect(enemy.rect):
                enemy.hp -= self.player.total_atk
                enemy.hit_flash = 0.15
                hits += 1
                if enemy.hp <= 0:
                    xp_msg = self.player.gain_xp(enemy.xp_reward)
                    self.current_level["enemies"].remove(enemy)
                    if random.random() < 0.45:
                        self.current_level["drops"].append(
                            WorldLoot(enemy.rect.x, enemy.rect.y, Item("sudo Patch", "heal", 35, "Restores 35 HP."), (166, 227, 161))
                        )
                    self.status_msg = f"Defeated {enemy.name}! {xp_msg}"
                else:
                    self.status_msg = f"Hit {enemy.name} for {self.player.total_atk} DMG! ({enemy.hp} HP left)"
        if hits == 0:
            self.status_msg = "Swung weapon!"

    def interact(self):
        zone = self.player.rect.inflate(32, 32)
        lvl = self.current_level

        for term in lvl["terminals"]:
            if zone.colliderect(term.rect):
                if not self.player.held_step:
                    if lvl["step_queue"]:
                        self.status_msg = f"Find '{lvl['step_queue'][0].item.name}' first before using the Terminal!"
                    else:
                        self.status_msg = "All stage commands executed! Step into the green Portal."
                    return
                self.term_input = ""
                self.term_history = [
                    f"Connected to {term.label} — Carrying: {self.player.held_step.name}",
                    f"Task: {self.player.held_step.desc}",
                    "Type the exact command below and press [ENTER] (or [TAB] to autocomplete):",
                ]
                self.state = "TERMINAL"
                return

        for portal in lvl["portals"]:
            if zone.colliderect(portal.rect):
                if lvl["step_queue"] or self.player.held_step:
                    self.status_msg = "Portal Locked! Complete and execute all stage steps first."
                    return
                self.load_level(portal.target_level, portal.spawn_pos)
                self.teleport_timer = 0.65
                return

        if not self.player.held_step and lvl["step_queue"]:
            active_node = lvl["step_queue"][0]
            if zone.colliderect(active_node.rect):
                lvl["step_queue"].pop(0)
                self.player.held_step = active_node.item
                self.status_msg = self.apply_artifact_perk(active_node.item) + " -> Take to Terminal!"
                return

        for drop in lvl["drops"][:]:
            if zone.colliderect(drop.rect):
                self.player.inventory.append(drop.item)
                lvl["drops"].remove(drop)
                self.status_msg = f"Picked up {drop.item.name}!"
                return

        self.status_msg = "Nothing nearby to interact with."

    def update(self, dt: float):
        if self.state != "PLAYING":
            return

        self.anim_time += dt
        if self.teleport_timer > 0:
            self.teleport_timer = max(0.0, self.teleport_timer - dt)

        keys = pygame.key.get_pressed()
        solid = self.current_level["walls"] + self.current_level["ponds"]
        world_size = self.current_level["world_size"]
        slow = 0.45 if self.player.chrono_timer > 0 else 1.0

        self.player.update(dt, keys, solid, world_size)

        for enemy in self.current_level["enemies"]:
            enemy.update(dt, self.player.pos, solid, world_size, slow)
            if self.player.rect.colliderect(enemy.rect) and self.player.invuln_timer <= 0:
                dmg = max(2, enemy.damage - self.player.defense)
                self.player.hp = max(0, self.player.hp - dmg)
                self.player.invuln_timer = 0.8
                self.status_msg = f"{enemy.name} hit you for {dmg} DMG (DEF blocked {self.player.defense})!"
                if self.player.hp <= 0:
                    self.state = "GAME_OVER"
                    return

        self.update_camera()

    def draw_world(self):
        lvl = self.current_level
        self.screen.fill(lvl["bg_color"])

        start_x = int(self.camera.x // TILE_SIZE) * TILE_SIZE
        start_y = int(self.camera.y // TILE_SIZE) * TILE_SIZE

        for x in range(start_x, int(self.camera.x + WIDTH) + TILE_SIZE, TILE_SIZE):
            sx = x - self.camera.x
            pygame.draw.line(self.screen, lvl["grid_color"], (sx, 0), (sx, HEIGHT))
            if (x // TILE_SIZE) % 3 == 0:
                pulse_y = int((self.anim_time * 180 + x) % HEIGHT)
                pygame.draw.line(self.screen, ACCENT_COLOR, (sx, pulse_y), (sx, min(HEIGHT, pulse_y + 28)), 2)

        for y in range(start_y, int(self.camera.y + HEIGHT) + TILE_SIZE, TILE_SIZE):
            sy = y - self.camera.y
            pygame.draw.line(self.screen, lvl["grid_color"], (0, sy), (WIDTH, sy))
            if (y // TILE_SIZE) % 3 == 0:
                bit_x = int((self.anim_time * 120 + y * 2) % WIDTH)
                bit_char = "1" if ((y // TILE_SIZE) + int(self.anim_time * 2)) % 2 == 0 else "0"
                bit_surf = self.font.render(bit_char, True, lvl["wall_color"])
                bit_surf.set_alpha(110)
                self.screen.blit(bit_surf, (bit_x, sy - 10))

        for pond in lvl["ponds"]:
            pygame.draw.rect(self.screen, lvl["water_color"], pond.move(-self.camera.x, -self.camera.y), border_radius=16)
        for wall in lvl["walls"]:
            pygame.draw.rect(self.screen, lvl["wall_color"], wall.move(-self.camera.x, -self.camera.y), border_radius=6)

        for term in lvl["terminals"]:
            t_rect = term.rect.move(-self.camera.x, -self.camera.y)
            pygame.draw.rect(self.screen, (166, 227, 161), t_rect, border_radius=8)
            pygame.draw.rect(self.screen, (17, 17, 27), t_rect.inflate(-10, -10), border_radius=4)
            lbl = self.font.render("[E] Terminal", True, (166, 227, 161))
            self.screen.blit(lbl, (t_rect.centerx - lbl.get_width() // 2, t_rect.y - 22))

        for portal in lvl["portals"]:
            p_rect = portal.rect.move(-self.camera.x, -self.camera.y)
            pygame.draw.rect(self.screen, PORTAL_COLOR, p_rect, border_radius=28)
            lbl = self.font.render(portal.label, True, PORTAL_COLOR)
            self.screen.blit(lbl, (p_rect.centerx - lbl.get_width() // 2, p_rect.y - 24))

        if not self.player.held_step and lvl["step_queue"]:
            nxt = lvl["step_queue"][0]
            draw_rect = nxt.rect.move(-self.camera.x, -self.camera.y)
            pygame.draw.rect(self.screen, (249, 226, 175), draw_rect, border_radius=6)
            tag = self.font.render(nxt.item.name, True, (249, 226, 175))
            self.screen.blit(tag, (draw_rect.centerx - tag.get_width() // 2, draw_rect.y - 22))

        for drop in lvl["drops"]:
            pygame.draw.rect(self.screen, drop.color, drop.rect.move(-self.camera.x, -self.camera.y), border_radius=6)

        for enemy in lvl["enemies"]:
            enemy.draw(self.screen, self.camera)

        self.player.draw(self.screen, self.camera)

        if self.teleport_timer > 0:
            progress = 1.0 - (self.teleport_timer / 0.65)
            p_center = (int(self.player.rect.centerx - self.camera.x), int(self.player.rect.centery - self.camera.y))
            radius = int(16 + progress * 90)
            pygame.draw.circle(self.screen, ACCENT_COLOR, p_center, radius, width=3)

        pygame.draw.rect(self.screen, (17, 17, 27), (0, 0, WIDTH, 42))
        if self.player.held_step:
            obj = f"Carry '{self.player.held_step.name}' -> Terminal"
        elif lvl["step_queue"]:
            obj = f"Find: {lvl['step_queue'][0].item.name}"
        else:
            obj = "Stage Ready -> Enter Portal"
        hud = f"Lv.{self.player.level} | HP:{self.player.hp}/{self.player.max_hp} ATK:{self.player.total_atk} DEF:{self.player.defense} | {obj}"
        self.screen.blit(self.font.render(hud, True, TEXT_COLOR), (10, 11))

        pygame.draw.rect(self.screen, (17, 17, 27), (0, HEIGHT - 34, WIDTH, 34))
        self.screen.blit(self.font.render(self.status_msg, True, ACCENT_COLOR), (12, HEIGHT - 26))

    def draw_terminal(self):
        self.screen.fill((10, 12, 16))
        pygame.draw.rect(self.screen, (23, 147, 209), (24, 24, WIDTH - 48, HEIGHT - 48), width=2, border_radius=8)
        header = self.sub_font.render("ARCH LINUX INSTALLATION TTY1", True, (23, 147, 209))
        self.screen.blit(header, (48, 44))

        for idx, line in enumerate(self.term_history[-12:]):
            color = (166, 227, 161) if line.startswith("[OK]") else TEXT_COLOR
            self.screen.blit(self.font.render(line, True, color), (48, 95 + idx * 30))

        cursor = "_" if int(self.anim_time * 3) % 2 == 0 else " "
        prompt_line = f"root@archiso ~ # {self.term_input}{cursor}"
        self.screen.blit(self.sub_font.render(prompt_line, True, ACCENT_COLOR), (48, HEIGHT - 110))

        hint = "[ENTER] Run Command  |  [TAB] Auto-complete  |  [ESC] Exit Terminal"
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
        controls = self.font.render("[WASD] Move | [SPACE] Attack | [E] Loot/Terminal | [1/2] Abilities | [I] Bag | [M] Map", True, (147, 153, 178))
        self.screen.blit(title, ((WIDTH - title.get_width()) // 2, HEIGHT // 3))
        self.screen.blit(prompt, ((WIDTH - prompt.get_width()) // 2, HEIGHT // 2))
        self.screen.blit(controls, ((WIDTH - controls.get_width()) // 2, HEIGHT // 2 + 55))

    def draw_pause(self):
        self.draw_world()
        box = self.draw_overlay_box("SYSTEM SUSPENDED (PAUSED)", 440, 240)
        for idx, line in enumerate(["Press [ESC] or [P] to Resume", "Press [Q] to Quit to Main Menu"]):
            self.screen.blit(self.font.render(line, True, TEXT_COLOR), (box.x + 28, box.y + 85 + idx * 38))

    def draw_game_over(self):
        self.draw_world()
        box = self.draw_overlay_box("KERNEL PANIC — DEFEATED", 460, 240)
        for idx, line in enumerate(["Press [R] to Reboot from Live ISO", "Press [Q] to Quit to Main Menu"]):
            self.screen.blit(self.font.render(line, True, TEXT_COLOR), (box.x + 28, box.y + 85 + idx * 38))

    def draw_victory(self):
        self.draw_world()
        box = self.draw_overlay_box("ARCH LINUX INSTALLED!", 520, 260)
        lines = [
            "You escaped TTY1 and booted into Openbox!",
            "Press [R] to Reinstall from Scratch",
            "Press [Q] to Quit to Main Menu",
        ]
        for idx, line in enumerate(lines):
            self.screen.blit(self.font.render(line, True, TEXT_COLOR), (box.x + 28, box.y + 80 + idx * 38))

    def draw_inventory(self):
        self.draw_world()
        box = self.draw_overlay_box(f"BAG & INSTALL LOG ({len(self.player.completed_steps)}/19 Steps)", 640, 460)
        for idx, item in enumerate(self.player.inventory):
            prefix = "> " if idx == self.player.selected_idx else "  "
            eq = " (EQUIPPED)" if item == self.player.equipped_weapon else ""
            color = ACCENT_COLOR if idx == self.player.selected_idx else TEXT_COLOR
            self.screen.blit(self.font.render(f"{prefix}{item.name}{eq}", True, color), (box.x + 24, box.y + 70 + idx * 28))

        if self.player.inventory:
            sel = self.player.inventory[self.player.selected_idx]
            self.screen.blit(self.font.render(sel.desc, True, (166, 227, 161)), (box.x + 24, box.bottom - 115))

        if self.player.completed_steps:
            last = self.player.completed_steps[-1]
            self.screen.blit(self.font.render(f"Last Step: {last.name} -> {last.desc}", True, (249, 226, 175)), (box.x + 24, box.bottom - 80))

        self.screen.blit(self.font.render("[Up/Down] Select | [U/Enter] Use/Equip | [I/ESC] Close", True, (147, 153, 178)), (box.x + 24, box.bottom - 38))

    def draw_map(self):
        self.draw_world()
        lvl = self.current_level
        box = self.draw_overlay_box(f"MAP: {lvl['name']}", 520, 510)
        map_size = 380
        map_rect = pygame.Rect(box.centerx - map_size // 2, box.y + 65, map_size, map_size)
        pygame.draw.rect(self.screen, lvl["bg_color"], map_rect)
        pygame.draw.rect(self.screen, (147, 153, 178), map_rect, width=2)
        scale = map_size / lvl["world_size"][0]

        for pond in lvl["ponds"]:
            pygame.draw.rect(self.screen, lvl["water_color"], pygame.Rect(map_rect.x + pond.x * scale, map_rect.y + pond.y * scale, pond.w * scale, pond.h * scale))
        for wall in lvl["walls"]:
            pygame.draw.rect(self.screen, lvl["wall_color"], pygame.Rect(map_rect.x + wall.x * scale, map_rect.y + wall.y * scale, wall.w * scale, wall.h * scale))
        for term in lvl["terminals"]:
            pygame.draw.rect(self.screen, (166, 227, 161), pygame.Rect(map_rect.x + term.rect.x * scale, map_rect.y + term.rect.y * scale, 8, 8))
        for portal in lvl["portals"]:
            pygame.draw.circle(self.screen, PORTAL_COLOR, (int(map_rect.x + portal.rect.centerx * scale), int(map_rect.y + portal.rect.centery * scale)), 6)

        if not self.player.held_step and lvl["step_queue"]:
            nxt = lvl["step_queue"][0]
            pygame.draw.circle(self.screen, (249, 226, 175), (int(map_rect.x + nxt.rect.centerx * scale), int(map_rect.y + nxt.rect.centery * scale)), 6)

        if self.player.radar_timer > 0:
            for enemy in lvl["enemies"]:
                pygame.draw.circle(self.screen, ENEMY_COLOR, (int(map_rect.x + enemy.rect.centerx * scale), int(map_rect.y + enemy.rect.centery * scale)), 3)

        px = int(map_rect.x + self.player.rect.centerx * scale)
        py = int(map_rect.y + self.player.rect.centery * scale)
        pygame.draw.circle(self.screen, PLAYER_COLOR, (px, py), 5)

        legend = "Blue: You | Yellow: Artifact | Green: Terminal | Purple: Portal"
        self.screen.blit(self.font.render(legend, True, TEXT_COLOR), (box.x + 24, box.bottom - 36))

    def run(self):
        while True:
            dt = self.clock.tick(FPS) / 1000.0
            self.anim_time += dt
            self.handle_events()
            self.update(dt)

            if self.state == "MENU":
                self.draw_menu()
            elif self.state == "PLAYING":
                self.draw_world()
            elif self.state == "TERMINAL":
                self.draw_terminal()
            elif self.state == "PAUSE":
                self.draw_pause()
            elif self.state == "GAME_OVER":
                self.draw_game_over()
            elif self.state == "VICTORY":
                self.draw_victory()
            elif self.state == "INVENTORY":
                self.draw_inventory()
            elif self.state == "MAP":
                self.draw_map()

            pygame.display.flip()

if __name__ == "__main__":
    Game().run()
