import threading
import keyboard

class GlobalHotkeys:
    def __init__(self, on_toggle_timer, on_toggle_mute, on_space, on_quit):
        self.on_toggle_timer = on_toggle_timer
        self.on_toggle_mute = on_toggle_mute
        self.on_space = on_space
        self.on_quit = on_quit
        self._running = False
        self._thread = None

    def start(self):
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._worker, daemon=True)
        self._thread.start()

    def _worker(self):
        keyboard.add_hotkey('ctrl+t', self.on_toggle_timer, suppress=False, trigger_on_release=False)
        keyboard.add_hotkey('ctrl+m', self.on_toggle_mute, suppress=False, trigger_on_release=False)
        keyboard.add_hotkey('space', self.on_space, suppress=False, trigger_on_release=False)
        keyboard.add_hotkey('ctrl+space', self.on_quit, suppress=False, trigger_on_release=False)
        keyboard.wait()  # block until stop

    def stop(self):
        if not self._running:
            return
        self._running = False
        keyboard.unhook_all_hotkeys()
        keyboard.unhook_all()
