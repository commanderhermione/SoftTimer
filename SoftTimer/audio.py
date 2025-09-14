import os
import threading
import pygame

class AudioEngine:
    def __init__(self, default_sound, sounds_dir):
        self.sounds_dir = sounds_dir
        self.default_sound_path = default_sound
        self.current_sound_path = default_sound
        self._muted = False
        self._volume = 0.7
        self._lock = threading.Lock()
        pygame.mixer.init()

    def list_sounds(self):
        out = []
        # include default sound
        if os.path.isfile(self.default_sound_path):
            out.append(self.default_sound_path)
        # additional sounds
        if os.path.isdir(self.sounds_dir):
            for fn in os.listdir(self.sounds_dir):
                if fn.lower().endswith((".mp3", ".wav", ".ogg")):
                    out.append(os.path.join(self.sounds_dir, fn))
        # remove duplicates while preserving order
        seen = set()
        uniq = []
        for p in out:
            if p not in seen:
                seen.add(p)
                uniq.append(p)
        return uniq

    def set_sound(self, path):
        if os.path.isfile(path):
            with self._lock:
                self.current_sound_path = path

    def add_sound(self, src_path):
        # Copy to sounds dir
        base = os.path.basename(src_path)
        dest = os.path.join(self.sounds_dir, base)
        if os.path.abspath(src_path) != os.path.abspath(dest):
            with open(src_path, "rb") as fsrc, open(dest, "wb") as fdst:
                fdst.write(fsrc.read())
        return dest

    def set_volume(self, vol):
        v = max(0.0, min(1.0, float(vol)))
        with self._lock:
            self._volume = v
        # If something is playing, apply immediately
        pygame.mixer.music.set_volume(self._volume if not self._muted else 0.0)

    def get_volume(self):
        with self._lock:
            return self._volume

    def toggle_mute(self):
        with self._lock:
            self._muted = not self._muted
        pygame.mixer.music.set_volume(0.0 if self._muted else self._volume)
        return self._muted

    def is_muted(self):
        with self._lock:
            return self._muted

    def play_once(self, path=None, preview=False):
        with self._lock:
            p = path or self.current_sound_path
            vol = 0.0 if self._muted else self._volume
        # pygame.mixer.music is single channel; stop first if preview to avoid overlaps
        if preview:
            pygame.mixer.music.stop()
        try:
            pygame.mixer.music.load(p)
            pygame.mixer.music.set_volume(vol)
            pygame.mixer.music.play(loops=0)
        except Exception:
            # ignore audio errors silently to keep app resilient
            pass

    def shutdown(self):
        try:
            pygame.mixer.music.stop()
            pygame.mixer.quit()
        except:
            pass
