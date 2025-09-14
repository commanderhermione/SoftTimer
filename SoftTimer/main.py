import os
import sys
import threading
from ui import AppUI
from hotkeys import GlobalHotkeys
from tray_integration import TrayController
from audio import AudioEngine
from timer_core import TimerCore

# Ensure relative paths work when bundled
def resource_path(rel_path):
    if hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, rel_path)
    return os.path.join(os.path.abspath(os.path.dirname(__file__)), rel_path)

ASSETS_DIR = resource_path("assets")
SOUNDS_DIR = resource_path("sounds")
DEFAULT_ICON = os.path.join(ASSETS_DIR, "app_icon.ico")
DEFAULT_CHIME = os.path.join(ASSETS_DIR, "chime.mp3")

def main():
    # Ensure dirs
    os.makedirs(SOUNDS_DIR, exist_ok=True)

    # Core pieces
    audio = AudioEngine(default_sound=DEFAULT_CHIME, sounds_dir=SOUNDS_DIR)
    timer = TimerCore()
    app = AppUI(timer=timer, audio=audio, app_icon=DEFAULT_ICON, sounds_dir=SOUNDS_DIR)

    # Global hotkeys
    hotkeys = GlobalHotkeys(
        on_toggle_timer=app.hotkey_toggle_timer,
        on_toggle_mute=app.hotkey_toggle_mute,
        on_space=app.hotkey_space_action,
        on_quit=app.hotkey_quit
    )
    hotkeys.start()

    # System tray
    tray = TrayController(app_ref=app, icon_path=DEFAULT_ICON)
    tray_thread = threading.Thread(target=tray.run, daemon=True)
    tray_thread.start()

    # Start UI loop
    try:
        app.run()
    finally:
        try:
            tray.stop()
        except:
            pass
        try:
            hotkeys.stop()
        except:
            pass
        try:
            audio.shutdown()
        except:
            pass

if __name__ == "__main__":
    main()
