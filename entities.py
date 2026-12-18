import math
import random
import pygame
from settings import PLAYER_COLOR, ENEMY_COLOR, ACCENT_COLOR


class Item:
    def __init__(self, name: str, category: str, value: int, desc: str, command: str = "", ability: str = ""):
        self.name = name
        self.category = category  # "heal", "weapon", "step"
        self.value = value
        self.desc = desc
        self.command = command
        self.ability = ability


class WorldLoot:
    def __init__(self, x: float, y: float, item: Item, color: tuple[int, int, int]):
        self.rect = pygame.Rect(x, y, 28, 28)
        self.item = item
        self.color = color


class TerminalNode:
    def __init__(self, x: float, y: float, label: str = "Arch TTY Terminal"):
        self.rect = pygame.Rect(x, y, 48, 48)
        self.label = label


class Portal:
    def __init__(self, x: float, y: float, target_level: str, spawn_pos: tuple[int, int], label: str):
        self.rect = pygame.Rect(x, y, 56, 56)
        self.target_level = target_level
        self.spawn_pos = spawn_pos
        self.label = label
class Enemy:
    GLYPHS = {
        "404 Mirror Bug": "404",
        "Dependency Loop": "@_@",
        "Child Thread": "sub",
        "Kernel Panic": "!KP!",
        "Segfault": "SEG",
    }

    def __init__(self, x: float, y: float, name: str, hp: int, damage: int, speed: float, xp_reward: int, size: int = 36):
        self.pos = pygame.Vector2(x, y)
        self.rect = pygame.Rect(x, y, size, size)
        self.name = name
        self.hp = hp
        self.max_hp = hp
        self.damage = damage
        self.speed = speed
        self.xp_reward = xp_reward
        self.aggro_range = 360
        self.hit_flash = 0.0
        self.knockback_vel = pygame.Vector2(0, 0)
        self._glyph_font = pygame.font.SysFont("monospace", 13, bold=True)

        # Behavior timers for unique enemy archetypes
        self.ai_timer = random.uniform(0.8, 2.2)
        self.charge_dir = pygame.Vector2(0, 0)
        self.ai_state = "CHASE"  # "CHASE", "TELEGRAPH", "CHARGE"
        self.orbit_sign = random.choice([-1, 1])

    def apply_knockback(self, source_pos: pygame.Vector2, force: float = 360.0):
        """Push the enemy away from source_pos upon taking a melee hit."""
        away = self.pos - source_pos
        if away.length_squared() > 0:
            self.knockback_vel = away.normalize() * force

    def _move_and_collide(self, dx: float, dy: float, walls: list[pygame.Rect], world_size: tuple[int, int]):
        self.pos.x += dx
        self.pos.x = max(0, min(world_size[0] - self.rect.width, self.pos.x))
        self.rect.x = round(self.pos.x)
        for wall in walls:
            if self.rect.colliderect(wall):
                if dx > 0:
                    self.rect.right = wall.left
                elif dx < 0:
                    self.rect.left = wall.right
                self.pos.x = self.rect.x

        self.pos.y += dy
        self.pos.y = max(0, min(world_size[1] - self.rect.height, self.pos.y))
        self.rect.y = round(self.pos.y)
        for wall in walls:
            if self.rect.colliderect(wall):
                if dy > 0:
                    self.rect.bottom = wall.top
                elif dy < 0:
                    self.rect.top = wall.bottom
                self.pos.y = self.rect.y

    def update(
        self,
        dt: float,
        player_pos: pygame.Vector2,
        walls: list[pygame.Rect],
        world_size: tuple[int, int],
        slow_factor: float = 1.0,
    ):
        if self.hit_flash > 0:
            self.hit_flash = max(0.0, self.hit_flash - dt)

        # Resolve knockback impulse with rapid damping before normal AI
        if self.knockback_vel.length_squared() > 4:
            self._move_and_collide(self.knockback_vel.x * dt, self.knockback_vel.y * dt, walls, world_size)
            self.knockback_vel *= max(0.0, 1.0 - 12.0 * dt)
            return

        to_player = player_pos - self.pos
        dist = to_player.length()
        if dist <= 0 or dist > self.aggro_range:
            return

        direction = to_player.normalize()
        eff_speed = self.speed * slow_factor
        self.ai_timer -= dt * slow_factor

        # 1. 404 Mirror Bug: short-range phase blink toward a flanking angle
        if self.name == "404 Mirror Bug":
            if self.ai_timer <= 0 and dist > 70:
                self.ai_timer = random.uniform(2.0, 3.2)
                perp = pygame.Vector2(-direction.y, direction.x) * random.choice([-1, 1])
                blink = (direction * 85) + (perp * 55)
                self._move_and_collide(blink.x, blink.y, walls, world_size)
                self.hit_flash = 0.1
                return
            self._move_and_collide(direction.x * eff_speed * dt, direction.y * eff_speed * dt, walls, world_size)

        # 2. Dependency Loop: spirals/orbits around player while closing in
        elif self.name == "Dependency Loop":
            perp = pygame.Vector2(-direction.y, direction.x) * self.orbit_sign
            steer = (direction * 0.72 + perp * 0.68).normalize()
            self._move_and_collide(steer.x * eff_speed * dt, steer.y * eff_speed * dt, walls, world_size)

        # 3. Kernel Panic: pauses to telegraph [!], then dashes rapidly
        elif self.name == "Kernel Panic":
            if self.ai_state == "CHASE":
                self._move_and_collide(direction.x * eff_speed * 0.75 * dt, direction.y * eff_speed * 0.75 * dt, walls, world_size)
                if self.ai_timer <= 0 and dist < 240:
                    self.ai_state = "TELEGRAPH"
                    self.ai_timer = 0.55
                    self.charge_dir = direction
            elif self.ai_state == "TELEGRAPH":
                if self.ai_timer <= 0:
                    self.ai_state = "CHARGE"
                    self.ai_timer = 0.42
            elif self.ai_state == "CHARGE":
                dash_spd = eff_speed * 2.5
                self._move_and_collide(self.charge_dir.x * dash_spd * dt, self.charge_dir.y * dash_spd * dt, walls, world_size)
                if self.ai_timer <= 0:
                    self.ai_state = "CHASE"
                    self.ai_timer = random.uniform(1.8, 2.8)

        # 4. Default / Child Thread / Segfault direct pursuit
        else:
            self._move_and_collide(direction.x * eff_speed * dt, direction.y * eff_speed * dt, walls, world_size)

    def draw(self, surface: pygame.Surface, camera: pygame.Vector2):
        screen_rect = self.rect.move(-camera.x, -camera.y)
        is_flashing = self.hit_flash > 0
        is_telegraph = self.ai_state == "TELEGRAPH"

        fill_color = (255, 255, 255) if is_flashing else ((60, 45, 15) if is_telegraph else (30, 18, 28))
        border_color = (255, 255, 255) if is_flashing else ((249, 226, 175) if is_telegraph else ENEMY_COLOR)

        pygame.draw.rect(surface, fill_color, screen_rect, border_radius=6)
        pygame.draw.rect(surface, border_color, screen_rect, width=2, border_radius=6)

        glyph = "!" if is_telegraph else self.GLYPHS.get(self.name, "BUG")
        txt_color = (17, 17, 27) if is_flashing else border_color
        glyph_surf = self._glyph_font.render(glyph, True, txt_color)
        surface.blit(glyph_surf, glyph_surf.get_rect(center=screen_rect.center))

        # Health bar above enemy
        bar_w = self.rect.width
        hp_ratio = max(0.0, self.hp / self.max_hp)
        pygame.draw.rect(surface, (30, 30, 46), (screen_rect.x, screen_rect.y - 10, bar_w, 5))
        pygame.draw.rect(surface, (166, 227, 161), (screen_rect.x, screen_rect.y - 10, int(bar_w * hp_ratio), 5))
class Player:
    def __init__(self, x: float, y: float):
        self.pos = pygame.Vector2(x, y)
        self.rect = pygame.Rect(x, y, 36, 36)
        self.facing = pygame.Vector2(0, 1)
        self.speed = 290

        # RPG Leveling & Stats
        self.level = 1
        self.xp = 0
        self.xp_to_next = 100
        self.hp = 100
        self.max_hp = 100
        self.base_atk = 15
        self.defense = 2

        # Stage 3 Kernel Shield
        self.shield = 0.0
        self.max_shield = 0.0
        self.shield_regen_delay = 0.0

        self.equipped_weapon: Item | None = Item("Rusty USB Stick", "weapon", 8, "Basic bootable stick (+8 ATK).")
        self.held_step: Item | None = None
        self.completed_steps: list[Item] = []
        self.abilities: list[str] = []

        self.radar_timer = 0.0
        self.chrono_timer = 0.0
        self.sudo_cd = 0.0
        self.sudo_blast_timer = 0.0
        self.invuln_timer = 0.0
        self.attack_timer = 0.0
        self.attack_duration = 0.22
        self.attack_rect = pygame.Rect(0, 0, 56, 56)

        self.inventory: list[Item] = [
            self.equipped_weapon,
            Item("sudo Patch", "heal", 35, "Restores 35 HP."),
        ]
        self.selected_idx = 0

    @property
    def total_atk(self) -> int:
        bonus = self.equipped_weapon.value if self.equipped_weapon else 0
        return self.base_atk + bonus

    def gain_xp(self, amount: int) -> str:
        self.xp += amount
        leveled = False
        while self.xp >= self.xp_to_next:
            self.xp -= self.xp_to_next
            self.level += 1
            self.xp_to_next = int(self.xp_to_next * 1.35)
            self.max_hp += 20
            self.hp = self.max_hp
            self.base_atk += 4
            self.defense += 2
            leveled = True

        if leveled:
            return f"LEVEL UP! Now Lv.{self.level} (+20 Max HP, +4 ATK, +2 DEF)!"
        return f"+{amount} XP ({self.xp}/{self.xp_to_next})"

    def start_attack(self) -> bool:
        if self.attack_timer > 0:
            return False

        self.attack_timer = self.attack_duration
        offset = self.facing * 42
        self.attack_rect.center = (
            round(self.rect.centerx + offset.x),
            round(self.rect.centery + offset.y),
        )
        return True

    def update(
        self,
        dt: float,
        keys: pygame.key.ScancodeWrapper,
        walls: list[pygame.Rect],
        world_size: tuple[int, int],
        speed_mult: float = 1.0,
    ):
        if self.invuln_timer > 0:
            self.invuln_timer = max(0.0, self.invuln_timer - dt)
        if self.attack_timer > 0:
            self.attack_timer = max(0.0, self.attack_timer - dt)
        if self.radar_timer > 0:
            self.radar_timer = max(0.0, self.radar_timer - dt)
        if self.chrono_timer > 0:
            self.chrono_timer = max(0.0, self.chrono_timer - dt)
        if self.sudo_cd > 0:
            self.sudo_cd = max(0.0, self.sudo_cd - dt)
        if self.sudo_blast_timer > 0:
            self.sudo_blast_timer = max(0.0, self.sudo_blast_timer - dt)

        # Recharge Kernel Shield after 3.5s out of damage
        if self.max_shield > 0:
            if self.shield_regen_delay > 0:
                self.shield_regen_delay = max(0.0, self.shield_regen_delay - dt)
            elif self.shield < self.max_shield:
                self.shield = min(self.max_shield, self.shield + 6.0 * dt)

        direction = pygame.Vector2(0, 0)
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            direction.y -= 1
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            direction.y += 1
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            direction.x -= 1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            direction.x += 1

        if direction.length_squared() > 0:
            direction = direction.normalize()
            self.facing = direction

        eff_speed = self.speed * speed_mult
        self.pos.x += direction.x * eff_speed * dt
        self.pos.x = max(0, min(world_size[0] - self.rect.width, self.pos.x))
        self.rect.x = round(self.pos.x)
        for wall in walls:
            if self.rect.colliderect(wall):
                if direction.x > 0:
                    self.rect.right = wall.left
                elif direction.x < 0:
                    self.rect.left = wall.right
                self.pos.x = self.rect.x

        self.pos.y += direction.y * eff_speed * dt
        self.pos.y = max(0, min(world_size[1] - self.rect.height, self.pos.y))
        self.rect.y = round(self.pos.y)
        for wall in walls:
            if self.rect.colliderect(wall):
                if direction.y > 0:
                    self.rect.bottom = wall.top
                elif direction.y < 0:
                    self.rect.top = wall.bottom
                self.pos.y = self.rect.y

        if self.attack_timer > 0:
            offset = self.facing * 42
            self.attack_rect.center = (
                round(self.rect.centerx + offset.x),
                round(self.rect.centery + offset.y),
            )

    def use_selected_item(self) -> str:
        if not self.inventory:
            return "Inventory is empty."
        item = self.inventory[self.selected_idx]
        if item.category == "heal":
            if self.hp >= self.max_hp:
                return "HP is already full!"
            self.hp = min(self.max_hp, self.hp + item.value)
            self.inventory.pop(self.selected_idx)
            self.selected_idx = max(0, min(self.selected_idx, len(self.inventory) - 1))
            return f"Used {item.name} (+{item.value} HP)."
        elif item.category == "weapon":
            self.equipped_weapon = item
            return f"Equipped {item.name} (Total ATK: {self.total_atk})."
        return f"Inspected: {item.name}"

    def draw(self, surface: pygame.Surface, camera: pygame.Vector2):
        screen_rect = self.rect.move(-camera.x, -camera.y)

        if self.invuln_timer <= 0 or int(self.invuln_timer * 15) % 2 == 0:
            pygame.draw.rect(surface, (16, 24, 38), screen_rect, border_radius=8)
            pygame.draw.rect(surface, PLAYER_COLOR, screen_rect, width=2, border_radius=8)

            # Arch Linux stylized 'A' chevron
            cx, cy = screen_rect.center
            arch_pts = [
                (cx, screen_rect.top + 6),
                (screen_rect.right - 7, screen_rect.bottom - 7),
                (cx, screen_rect.bottom - 13),
                (screen_rect.left + 7, screen_rect.bottom - 7),
            ]
            pygame.draw.polygon(surface, PLAYER_COLOR, arch_pts)

            # Directional visor dot
            visor_pos = (
                int(cx + self.facing.x * 13),
                int(cy + self.facing.y * 13),
            )
            pygame.draw.circle(surface, ACCENT_COLOR, visor_pos, 3)

        # Kernel Shield ring when active
        if self.shield > 0:
            pygame.draw.circle(surface, (137, 180, 250), screen_rect.center, 25, width=2)

        # Expanding ring for [3] sudo AoE Blast
        if self.sudo_blast_timer > 0:
            progress = 1.0 - (self.sudo_blast_timer / 0.45)
            pygame.draw.circle(surface, (243, 139, 168), screen_rect.center, int(24 + progress * 150), width=4)

        # Sweeping directional melee arc
        if self.attack_timer > 0:
            angle = math.atan2(-self.facing.y, self.facing.x)
            sweep = math.radians(110)
            arc_rect = pygame.Rect(0, 0, 96, 96)
            arc_rect.center = screen_rect.center
            slash_color = ACCENT_COLOR if (self.equipped_weapon and self.equipped_weapon.value >= 20) else (249, 226, 175)
            pygame.draw.arc(surface, slash_color, arc_rect, angle - sweep / 2, angle + sweep / 2, width=5)
