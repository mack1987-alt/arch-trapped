import random
import pygame
from entities import Item, WorldLoot, Enemy, Portal, TerminalNode


def _find_clear_spawn(world_size: tuple[int, int], blocked: list[pygame.Rect], size: int = 36) -> tuple[int, int]:
    for _ in range(100):
        ex = random.randint(400, world_size[0] - 200)
        ey = random.randint(400, world_size[1] - 200)
        candidate = pygame.Rect(ex, ey, size, size).inflate(16, 16)
        if candidate.collidelist(blocked) == -1:
            return ex, ey
    return 400, 400


def build_level(level_id: str) -> dict:
    if level_id == "meadow":
        world_size = (3000, 3000)
        bg_color = (12, 16, 22)
        grid_color = (22, 34, 48)
        wall_color = (23, 147, 209)
        water_color = (180, 50, 70)
        name = "Stage 1: root@archiso (/dev/tty1)"
        walls = [
            pygame.Rect(700, 700, 240, 64),
            pygame.Rect(1400, 900, 64, 320),
            pygame.Rect(1800, 1600, 320, 80),
            pygame.Rect(500, 1900, 180, 180),
            pygame.Rect(2200, 600, 200, 120),
        ]
        ponds = [
            pygame.Rect(1500, 2100, 420, 280),
            pygame.Rect(300, 1100, 260, 260),
        ]
        terminals = [
            TerminalNode(520, 420, "TTY1 Console #1"),
            TerminalNode(1000, 800, "TTY1 Relay #1"),
            TerminalNode(2150, 1100, "TTY1 Relay #2"),
            TerminalNode(1100, 1750, "TTY1 Relay #3"),
            TerminalNode(1000, 2050, "TTY1 Relay #4"),
            TerminalNode(2550, 1500, "TTY1 Console #2"),
        ]
        portals = [
            Portal(2750, 1500, "ruins", (220, 1500), "Portal -> Stage 2 (/mnt)"),
        ]
        enemy_specs = [("404 Mirror Bug", 45, 10, 135, 35)] * 8

    elif level_id == "ruins":
        world_size = (3000, 3000)
        bg_color = (16, 22, 36)
        grid_color = (28, 42, 66)
        wall_color = (116, 199, 236)
        water_color = (203, 166, 247)
        name = "Stage 2: Base Bootstrap (/mnt)"
        walls = [
            pygame.Rect(600, 500, 400, 64),
            pygame.Rect(600, 500, 64, 400),
            pygame.Rect(1600, 1200, 450, 64),
            pygame.Rect(2000, 1200, 64, 450),
            pygame.Rect(1000, 2100, 500, 80),
        ]
        ponds = [
            pygame.Rect(1200, 600, 220, 220),
        ]
        terminals = [
            TerminalNode(420, 1500, "Bootstrap Terminal #1"),
            TerminalNode(900, 1100, "Bootstrap Relay #1"),
            TerminalNode(2000, 1750, "Bootstrap Relay #2"),
            TerminalNode(2550, 2650, "Bootstrap Terminal #2"),
        ]
        portals = [
            Portal(100, 1500, "meadow", (2620, 1500), "Back -> Stage 1 (tty1)"),
            Portal(2750, 2700, "cavern", (220, 220), "Portal -> Stage 3 (arch-chroot)"),
        ]
        enemy_specs = [("Dependency Loop", 85, 18, 155, 65)] * 10

    else:
        world_size = (3000, 3000)
        bg_color = (20, 16, 32)
        grid_color = (36, 28, 56)
        wall_color = (180, 190, 254)
        water_color = (235, 111, 146)
        name = "Stage 3: arch-chroot & Bootloader"
        walls = [
            pygame.Rect(800, 400, 64, 700),
            pygame.Rect(1500, 900, 64, 800),
            pygame.Rect(2100, 500, 64, 900),
            pygame.Rect(900, 1900, 900, 64),
        ]
        ponds = [
            pygame.Rect(1100, 1100, 260, 260),
            pygame.Rect(1800, 2200, 360, 240),
        ]
        terminals = [
            TerminalNode(420, 350, "Chroot Terminal #1"),
            TerminalNode(1300, 750, "Chroot Relay #1"),
            TerminalNode(2250, 1500, "Chroot Relay #2"),
            TerminalNode(650, 1700, "Chroot Relay #3"),
            TerminalNode(1450, 2500, "Chroot Relay #4"),
            TerminalNode(2350, 2550, "Chroot Terminal #2"),
        ]
        portals = [
            Portal(100, 220, "ruins", (2620, 2700), "Back -> Stage 2 (/mnt)"),
        ]
        enemy_specs = [("Kernel Panic", 130, 25, 185, 100)] * 12

    blocked_rects = walls + ponds + [t.rect for t in terminals]
    enemies: list[Enemy] = []
    for ename, ehp, edmg, espd, exp in enemy_specs:
        ex, ey = _find_clear_spawn(world_size, blocked_rects)
        enemies.append(Enemy(ex, ey, ename, ehp, edmg, espd, exp))

    # (step_num, title, command_to_type, ability_id, x, y)
    STAGE_STEPS = {
        "meadow": [
            ("1.4", "Live ISO Spark", "boot archiso", "", 620, 500),
            ("1.5", "Keymap Crystal", "loadkeys us", "", 1100, 650),
            ("1.6", "EFI Firmware Core", "cat /sys/firmware/efi/fw_platform_size", "", 1650, 550),
            ("1.7", "Ping Beacon", "ping archlinux.org", "ping", 2300, 900),
            ("1.8", "NTP Chronometer", "timedatectl set-ntp true", "chrono", 2000, 1400),
            ("1.9", "Partition Cleaver", "fdisk /dev/nvme0n1", "cleaver", 1200, 1500),
            ("1.10", "Filesystem Formatter", "mkfs.ext4 /dev/nvme0n1p2", "", 850, 2200),
            ("1.11", "Root Mount Anchor", "mount /dev/nvme0n1p2 /mnt", "", 2200, 2400),
        ],
        "ruins": [
            ("2.1", "Mirrorlist Compass", "reflector --save /etc/pacman.d/mirrorlist", "", 900, 900),
            ("2.2", "Pacstrap Forge", "pacstrap -K /mnt base linux linux-firmware", "pacstrap", 2100, 1900),
        ],
        "cavern": [
            ("3.1", "Fstab Scroll", "genfstab -U /mnt >> /mnt/etc/fstab", "", 600, 650),
            ("3.2", "Chroot Key", "arch-chroot /mnt", "", 1150, 700),
            ("3.3", "Zoneinfo Sundial", "hwclock --systohc", "", 1750, 650),
            ("3.4", "Locale Rune", "locale-gen", "", 2450, 850),
            ("3.5", "Hostname Seal", "systemctl enable NetworkManager", "", 2400, 1650),
            ("3.6", "Initramfs Matrix", "mkinitcpio -P", "shield", 1300, 1600),
            ("3.7", "Root Passphrase Cipher", "passwd", "sudo_blast", 650, 1500),
            ("3.8", "Bootloader Sigil", "bootctl install", "", 1350, 2450),
            ("4.0", "Reboot Catalyst", "reboot", "", 2500, 2600),
        ],

    }

    step_queue: list[WorldLoot] = []
    for step_num, title, cmd, ability, lx, ly in STAGE_STEPS[level_id]:
        item = Item(title, "step", 0, f"[Step {step_num}] {cmd}", command=cmd, ability=ability)
        step_queue.append(WorldLoot(lx, ly, item, (249, 226, 175)))

    return {
        "id": level_id,
        "name": name,
        "world_size": world_size,
        "bg_color": bg_color,
        "grid_color": grid_color,
        "wall_color": wall_color,
        "water_color": water_color,
        "walls": walls,
        "ponds": ponds,
        "terminals": terminals,
        "portals": portals,
        "enemies": enemies,
        "step_queue": step_queue,
        "drops": [],
    }
