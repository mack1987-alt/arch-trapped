import pygame
from settings import PLAYER_COLOR, ENEMY_COLOR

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
    def __init__(self, x: float, y: float, name: str, hp: int, damage: int, speed: float, xp_reward: int):
        self.pos = pygame.Vector2(x, y)
        self.rect = pygame.Rect(x, y, 36, 36)
        self.name = name
        self.hp = hp
        self.max_hp = hp
        self.damage = damage
        self.speed = speed
        self.xp_reward = xp_reward
        self.aggro_range = 340
        self.hit_flash = 0.0

    def update(self, dt: float, player_pos: pygame.Vector2, walls: list[pygame.Rect], world_size: tuple[int, int], slow_factor: float = 1.0):
        if self.hit_flash > 0:
            self.hit_flash = max(0.0, self.hit_flash - dt)

        to_player = player_pos - self.pos
        dist = to_player.length()

        if 0 < dist < self.aggro_range:
            direction = to_player.normalize()
            eff_speed = self.speed * slow_factor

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

    def draw(self, surface: pygame.Surface, camera: pygame.Vector2):
        screen_rect = self.rect.move(-camera.x, -camera.y)
        color = (255, 255, 255) if self.hit_flash > 0 else ENEMY_COLOR
        pygame.draw.rect(surface, color, screen_rect, border_radius=8)

        bar_w = 36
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

        self.equipped_weapon: Item | None = Item("Rusty USB Stick", "weapon", 8, "Basic bootable stick (+8 ATK).")
        self.held_step: Item | None = None
        self.completed_steps: list[Item] = []
        self.abilities: list[str] = []
        self.radar_timer = 0.0
        self.chrono_timer = 0.0

        self.invuln_timer = 0.0
        self.attack_timer = 0.0
        self.attack_rect = pygame.Rect(0, 0, 48, 48)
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

    def start_attack(self):
        if self.attack_timer <= 0:
            self.attack_timer = 0.22
            offset = self.facing * 42
            self.attack_rect.center = (
                round(self.rect.centerx + offset.x),
                round(self.rect.centery + offset.y),
            )

    def update(self, dt: float, keys: pygame.key.ScancodeWrapper, walls: list[pygame.Rect], world_size: tuple[int, int]):
        if self.invuln_timer > 0:
            self.invuln_timer = max(0.0, self.invuln_timer - dt)
        if self.attack_timer > 0:
            self.attack_timer = max(0.0, self.attack_timer - dt)
        if self.radar_timer > 0:
            self.radar_timer = max(0.0, self.radar_timer - dt)
        if self.chrono_timer > 0:
            self.chrono_timer = max(0.0, self.chrono_timer - dt)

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

        self.pos.x += direction.x * self.speed * dt
        self.pos.x = max(0, min(world_size[0] - self.rect.width, self.pos.x))
        self.rect.x = round(self.pos.x)
        for wall in walls:
            if self.rect.colliderect(wall):
                if direction.x > 0:
                    self.rect.right = wall.left
                elif direction.x < 0:
                    self.rect.left = wall.right
                self.pos.x = self.rect.x

        self.pos.y += direction.y * self.speed * dt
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
        if self.invuln_timer <= 0 or int(self.invuln_timer * 15) % 2 == 0:
            screen_rect = self.rect.move(-camera.x, -camera.y)
            pygame.draw.rect(surface, PLAYER_COLOR, screen_rect, border_radius=8)

        if self.attack_timer > 0:
            slash_rect = self.attack_rect.move(-camera.x, -camera.y)
            pygame.draw.rect(surface, (249, 226, 175), slash_rect, width=3, border_radius=12)
