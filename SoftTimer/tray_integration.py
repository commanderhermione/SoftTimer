import threading
import tkinter as tk
from pystray import Icon, Menu, MenuItem
from PIL import Image

class TrayController:
    def __init__(self, app_ref, icon_path):
        self.app_ref = app_ref
        self.icon_path = icon_path
        self._icon = None

    def _menu(self):
        return Menu(
            MenuItem('Show', self._on_show),
            MenuItem('Maximize', self._on_maximize),
            MenuItem('Toggle timer (Ctrl+T)', self._on_toggle),
            MenuItem('Mute/Unmute (Ctrl+M)', self._on_mute),
            MenuItem('Quit (Ctrl+Space)', self._on_quit)
        )

    def run(self):
        try:
            img = Image.open(self.icon_path)
        except:
            img = Image.new('RGBA', (64, 64), (90, 90, 90, 255))

        self._icon = Icon("TimerApp", img, "Timer", self._menu())
        self._icon.run_detached()

    def stop(self):
        if self._icon:
            self._icon.stop()

    # Menu callbacks
    def _on_show(self, icon, item):
        self.app_ref.show_window()

    def _on_maximize(self, icon, item):
        self.app_ref.maximize_window()

    def _on_toggle(self, icon, item):
        self.app_ref.hotkey_toggle_timer()

    def _on_mute(self, icon, item):
        self.app_ref.hotkey_toggle_mute()

    def _on_quit(self, icon, item):
        self.app_ref.hotkey_quit()


# --- Example Tkinter app integration ---
class MyApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Timer App")
        self.iconbitmap("app_icon.ico")  # Taskbar icon
        self.protocol("WM_DELETE_WINDOW", self.minimize_to_tray)

        # Tray icon
        self.tray = TrayController(self, "app_icon.ico")
        threading.Thread(target=self.tray.run, daemon=True).start()

        # Example GUI
        self.label = tk.Label(self, text="Timer running...")
        self.label.pack(padx=20, pady=20)

    def minimize_to_tray(self):
        self.withdraw()  # Hide window
        print("Minimized to tray")

    def show_window(self):
        self.deiconify()  # Restore window
        self.lift()
        self.focus_force()

    def maximize_window(self):
        self.show_window()      # Ensure window is visible
        self.state('zoomed')    # Maximize window

    # Hotkey stubs
    def hotkey_toggle_timer(self):
        print("Timer toggled")

    def hotkey_toggle_mute(self):
        print("Mute toggled")

    def hotkey_quit(self):
        self.tray.stop()
        self.destroy()


if __name__ == "__main__":
    app = MyApp()
    app.mainloop()
