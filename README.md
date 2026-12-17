Arch: Trapped in TTY1

A top-down 2D RPG built with Python and pygame-ce. The player starts inside an Arch Linux tty1 environment and progresses through sequential ArchWiki installation steps across three stages to reach a working desktop.

Gameplay

• Three Stages: Progress from root@archiso (/dev/tty1) through Base Bootstrap (/mnt) to arch-chroot & Bootloader.
• ArchWiki Progression: Collect glowing step artifacts (Steps 1.4 through 4.0) in order and execute their corresponding commands at green TTY terminals.
• Interactive Terminal: Type commands directly into the root@archiso ~ # prompt or press Tab to autocomplete.
• Combat & Leveling: Fight 404 Mirror Bug, Dependency Loop, and Kernel Panic enemies using melee attacks (Rusty USB Stick, Partition Cleaver) and unlocked abilities (Ping Radar, Chrono-Slow) to gain XP and level up.

Project Files

• main.py — Game loop, state handling, combat, terminal prompt, and rendering
• levels.py — Stage maps, obstacles, terminals, portals, enemies, and ArchWiki step items
• entities.py — Player, Enemy, Item, WorldLoot, TerminalNode, and Portal classes
• settings.py — Window dimensions, frame rate, and color palette
• requirements.txt — Python package dependencies

Setup & Run

bash
git clone git@github.com:mack1987-alt/arch-trapped.git
cd arch-trapped
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
Use code with caution.

Controls


Key	Action
W A S D / Arrow Keys
	Move
Space
	Attack
E
	Collect item / Open terminal / Enter portal
1
	Activate Ping Radar (once unlocked)
2
	Activate NTP Chrono-Slow (once unlocked)
I / Tab
	Open inventory and install log
M
	Open stage map
P / Esc
	Pause / Close menu
U / Enter
	Use or equip selected item in inventory


Terminal Controls


Key	Action
Enter
	Run typed command
Tab
	Autocomplete command
Esc
	Exit terminal
