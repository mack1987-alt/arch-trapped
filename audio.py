import array
import math
import pygame


class SoundFX:
    """Synthesizes retro terminal & chiptune SFX in memory with zero external files."""

    def __init__(self):
        self.enabled = False
        self.sounds: dict[str, pygame.mixer.Sound] = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            self.enabled = True
            self._build_bank()
        except pygame.error:
            self.enabled = False

    def _tone(self, freq_start: float, freq_end: float, duration: float, wave: str = "square", volume: float = 0.22) -> pygame.mixer.Sound:
        sample_rate = 22050
        n_samples = int(sample_rate * duration)
        buf = array.array("h")
        phase = 0.0

        for i in range(n_samples):
            t = i / max(1, n_samples)
            freq = freq_start + (freq_end - freq_start) * t
            phase += (2.0 * math.pi * freq) / sample_rate
            env = (1.0 - t) ** 1.4  # Smooth decay envelope

            if wave == "square":
                raw = 1.0 if math.sin(phase) >= 0 else -1.0
            elif wave == "saw":
                raw = 2.0 * ((phase / (2.0 * math.pi)) % 1.0) - 1.0
            else:
                raw = math.sin(phase)

            buf.append(int(raw * env * volume * 32767))

        return pygame.mixer.Sound(buffer=buf.tobytes())

    def _build_bank(self):
        self.sounds["slash"] = self._tone(420, 140, 0.11, wave="saw", volume=0.18)
        self.sounds["hit"] = self._tone(210, 75, 0.13, wave="square", volume=0.22)
        self.sounds["kill"] = self._tone(330, 660, 0.18, wave="square", volume=0.22)
        self.sounds["hurt"] = self._tone(160, 55, 0.22, wave="saw", volume=0.26)
        self.sounds["pickup"] = self._tone(520, 880, 0.14, wave="sine", volume=0.22)
        self.sounds["term_ok"] = self._tone(440, 980, 0.24, wave="square", volume=0.20)
        self.sounds["segfault"] = self._tone(190, 65, 0.32, wave="saw", volume=0.28)
        self.sounds["blast"] = self._tone(280, 45, 0.38, wave="saw", volume=0.30)

    def play(self, name: str):
        if self.enabled and name in self.sounds:
            self.sounds[name].play()
