import sys
import random
import pygame
from settings import WIDTH, HEIGHT, TILE_SIZE, FPS, PORTAL_COLOR, ACCENT_COLOR
from entities import Player, Item, WorldLoot
from levels import build_level
from ui import UI


class Game:
    def __init__(self):
        # Core engine and display initialization
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Arch: Trapped in TTY1")
        self.clock = pygame.time.Clock()
        self.ui = UI(self.screen)

        # Global game state and animation timers
        self.state = "MENU"
        self.status_msg = "Find the glowing yellow artifact, then run it at a green Terminal!"
        self.anim_time = 0.0
        self.teleport_timer = 0.0

        # Interactive TTY1 terminal command buffer and log
        self.term_input = ""
        self.term_history: list[str] = []

        self.reset_game()

    def reset_game(self):
        """Reset player stats, camera, and cached stages for a fresh run."""
        self.player = Player(400, 400)
        self.camera = pygame.Vector2(0, 0)

        # Clear cached level states so enemies, loot, and steps respawn cleanly
        self.levels_cache: dict[str, dict] = {}
        self.load_level("meadow", (400, 400))


    def load_level(self, level_id: str, spawn_pos: tuple[int, int]):
        """Load or retrieve a cached stage and place the player at spawn_pos."""
        # Lazy-build levels on first visit so backtracking preserves cleared progress
        if level_id not in self.levels_cache:
            self.levels_cache[level_id] = build_level(level_id)

        self.current_level = self.levels_cache[level_id]
        self.player.pos = pygame.Vector2(spawn_pos)
        self.player.rect.topleft = spawn_pos
        self.status_msg = f"Entered {self.current_level['name']}"

    def get_terminal_prompt(self) -> str:
        """Return the shell prompt string matching the current stage context."""
        if self.current_level["id"] == "cavern":
            return "[root@archiso /]#"
        return "root@archiso ~ #"

    def update_camera(self):
        """Center the viewport on the player while clamping to world boundaries."""
        world_w, world_h = self.current_level["world_size"]
        target_x = self.player.rect.centerx - WIDTH // 2
        target_y = self.player.rect.centery - HEIGHT // 2

        # Prevent the camera from scrolling past the edges of the stage map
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
            self.term_history.append(f"{self.get_terminal_prompt()} {typed}")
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
                            WorldLoot(
                                enemy.rect.x,
                                enemy.rect.y,
                                Item("sudo Patch", "heal", 35, "Restores 35 HP."),
                                (166, 227, 161),
                            )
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
                bit_surf = self.ui.font.render(bit_char, True, lvl["wall_color"])
                bit_surf.set_alpha(110)
                self.screen.blit(bit_surf, (bit_x, sy - 10))

        for pond in lvl["ponds"]:
            pygame.draw.rect(
                self.screen, lvl["water_color"], pond.move(-self.camera.x, -self.camera.y), border_radius=16
            )

        for wall in lvl["walls"]:
            pygame.draw.rect(
                self.screen, lvl["wall_color"], wall.move(-self.camera.x, -self.camera.y), border_radius=6
            )

        for term in lvl["terminals"]:
            t_rect = term.rect.move(-self.camera.x, -self.camera.y)
            pygame.draw.rect(self.screen, (166, 227, 161), t_rect, border_radius=8)
            pygame.draw.rect(self.screen, (17, 17, 27), t_rect.inflate(-10, -10), border_radius=4)
            lbl = self.ui.font.render("[E] Terminal", True, (166, 227, 161))
            self.screen.blit(lbl, (t_rect.centerx - lbl.get_width() // 2, t_rect.y - 22))

        for portal in lvl["portals"]:
            p_rect = portal.rect.move(-self.camera.x, -self.camera.y)
            pygame.draw.rect(self.screen, PORTAL_COLOR, p_rect, border_radius=28)
            lbl = self.ui.font.render(portal.label, True, PORTAL_COLOR)
            self.screen.blit(lbl, (p_rect.centerx - lbl.get_width() // 2, p_rect.y - 24))

        if not self.player.held_step and lvl["step_queue"]:
            nxt = lvl["step_queue"][0]
            draw_rect = nxt.rect.move(-self.camera.x, -self.camera.y)
            pygame.draw.rect(self.screen, (249, 226, 175), draw_rect, border_radius=6)
            tag = self.ui.font.render(nxt.item.name, True, (249, 226, 175))
            self.screen.blit(tag, (draw_rect.centerx - tag.get_width() // 2, draw_rect.y - 22))

        for drop in lvl["drops"]:
            pygame.draw.rect(
                self.screen, drop.color, drop.rect.move(-self.camera.x, -self.camera.y), border_radius=6
            )

        for enemy in lvl["enemies"]:
            enemy.draw(self.screen, self.camera)

        self.player.draw(self.screen, self.camera)

        if self.teleport_timer > 0:
            progress = 1.0 - (self.teleport_timer / 0.65)
            p_center = (
                int(self.player.rect.centerx - self.camera.x),
                int(self.player.rect.centery - self.camera.y),
            )
            radius = int(16 + progress * 90)
            pygame.draw.circle(self.screen, ACCENT_COLOR, p_center, radius, width=3)

        self.ui.draw_hud(self.player, lvl, self.status_msg)

    def run(self):
        while True:
            dt = self.clock.tick(FPS) / 1000.0
            if self.state != "PAUSE":
                self.anim_time += dt

            self.handle_events()
            self.update(dt)

            if self.state == "MENU":
                self.ui.draw_menu()
            elif self.state == "PLAYING":
                self.draw_world()
            elif self.state == "TERMINAL":
                self.ui.draw_terminal(
                    self.term_history, self.term_input, self.anim_time, self.get_terminal_prompt()
                )
            elif self.state == "PAUSE":
                self.draw_world()
                self.ui.draw_pause()
            elif self.state == "GAME_OVER":
                self.draw_world()
                self.ui.draw_game_over()
            elif self.state == "VICTORY":
                self.draw_world()
                self.ui.draw_victory()
            elif self.state == "INVENTORY":
                self.draw_world()
                self.ui.draw_inventory(self.player)
            elif self.state == "MAP":
                self.draw_world()
                self.ui.draw_map(self.player, self.current_level)

            pygame.display.flip()


if __name__ == "__main__":
    Game().run()
