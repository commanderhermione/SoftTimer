import os
import time
import threading
import tkinter as tk
from tkinter import filedialog
from tooltips import Tooltip
from theme import LIGHT, DARK

ANIM_MS = 120
POPUP_DURATION_MS = 8000

def secs_to_mmss(s):
    s = max(0, int(s))
    m = s // 60
    s = s % 60
    return f"{m:02d}:{s:02d}"

class AppUI:
    def __init__(self, timer, audio, app_icon, sounds_dir):
        self.timer = timer
        self.audio = audio
        self.icon_path = app_icon
        self.sounds_dir = sounds_dir

        self.root = tk.Tk()
        self.root.title("SoftTimer")
        try:
            self.root.iconbitmap(self.icon_path)
        except:
            pass
        self.root.geometry("620x420")
        self.root.minsize(560, 360)
        self.root.configure(bg=LIGHT["bg"])

        self.theme = "dark"
        self.colors = DARK
        self.is_muted = self.audio.is_muted()
        self.hover_bindings = []
        self.popup = None
        self.splash = None
        self.hotkeys_visible = False

        self._build_splash()
        self.root.after(1200, self._init_main)

    def run(self):
        self.root.mainloop()

    def show_window(self):
        self.restore_from_tray()  # call your existing restore logic

    def maximize_window(self):
        self.show_window()
        self.root.state('zoomed')  # assuming your Tk root is self.root


    # ---------- Splash ----------
    def _build_splash(self):
        self.splash = tk.Toplevel(self.root)
        self.splash.overrideredirect(True)
        try:
            self.splash.iconbitmap(self.icon_path)
        except:
            pass
        self.splash.configure(bg=self.colors["panel"])
        self._center(self.splash, 360, 200)
        title = tk.Label(self.splash, text="SoftTimer", font=("Segoe UI Semibold", 26),
                         bg=self.colors["panel"], fg=self.colors["fg"])
        subtitle = tk.Label(self.splash, text="Lightweight timer with global hotkeys",
                            font=("Segoe UI", 11),
                            bg=self.colors["panel"], fg=self.colors["muted"])
        title.pack(pady=(38, 6))
        subtitle.pack()
        # simple progress bar animation
        self._build_progress(self.splash).pack(pady=28)

    def _build_progress(self, parent):
        frame = tk.Frame(parent, bg=self.colors["panel"])
        bar_bg = tk.Frame(frame, bg=self._mix(self.colors["panel"], self.colors["border"], 0.5), height=8, width=220)
        bar_bg.pack()
        bar_bg.pack_propagate(False)
        bar = tk.Frame(bar_bg, bg=self.colors["accent"], height=8, width=1)
        bar.pack(anchor="w")
        def anim(step=0):
            w = (step % 40) * 6
            bar.config(width=w)
            parent.after(30, anim, step+1)
        anim()
        return frame

    def _center(self, win, w, h):
        win.update_idletasks()
        sw = win.winfo_screenwidth()
        sh = win.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        win.geometry(f"{w}x{h}+{x}+{y}")

    def _init_main(self):
        if self.splash:
            self.splash.destroy()
            self.splash = None

        # Timer callbacks
        self.timer.set_callbacks(self._on_tick, self._on_finish)

        # Root layout
        self.root.grid_rowconfigure(1, weight=1)
        self.root.grid_columnconfigure(0, weight=1)

        # Top bar
        self.top = tk.Frame(self.root, bg=self.colors["bg"])
        self.top.grid(row=0, column=0, sticky="ew", padx=14, pady=(10, 0))

        self.title_label = tk.Label(self.top, text="SoftTimer", font=("Segoe UI Semibold", 18),
                                    bg=self.colors["bg"], fg=self.colors["fg"])
        self.title_label.pack(side="left")

        self.mode_btn = self._mk_button(self.top, "Night mode", self._toggle_theme, kind="accent")
        Tooltip(self.mode_btn, "Toggle light/night mode")
        self.mode_btn.pack(side="right", padx=(6, 0))

        self.hotkeys_btn = self._mk_button(self.top, "Hotkeys", self._toggle_hotkeys, kind="ghost")
        Tooltip(self.hotkeys_btn, "Show/hide hotkeys panel")
        self.hotkeys_btn.pack(side="right", padx=6)

        self.minimize_btn = self._mk_button(self.top, "Minimize to tray", self._minimize_to_tray, kind="ghost")
        Tooltip(self.minimize_btn, "Send to system tray")
        self.minimize_btn.pack(side="right", padx=6)

        # Main panel
        self.panel = tk.Frame(self.root, bg=self.colors["panel"], highlightthickness=1, highlightbackground=self.colors["border"])
        self.panel.grid(row=1, column=0, sticky="nsew", padx=14, pady=12)
        for i in range(3):
            self.panel.grid_rowconfigure(i, weight=0)
        self.panel.grid_rowconfigure(3, weight=1)
        self.panel.grid_columnconfigure(0, weight=1)
        self.panel.grid_columnconfigure(1, weight=1)

        # Timer big display
        self.time_label = tk.Label(self.panel, text="25:00", font=("Segoe UI", 48),
                                   bg=self.colors["panel"], fg=self.colors["fg"])
        self.time_label.grid(row=0, column=0, columnspan=2, pady=(20, 8))

        # Duration input
        self._rounded_box_bg = self._mix(self.colors["panel"], self.colors["border"], 0.35)
        self.duration_frame = tk.Frame(self.panel, bg=self._rounded_box_bg)
        self.duration_frame.grid(row=1, column=0, padx=16, pady=(6, 10), sticky="ew")
        self.duration_frame.grid_columnconfigure(1, weight=1)
        tk.Label(self.duration_frame, text="Set timer (mm:ss):", font=("Segoe UI", 10),
                 bg=self._rounded_box_bg, fg=self.colors["fg"]).grid(row=0, column=0, padx=10, pady=10, sticky="w")
        self.duration_var = tk.StringVar(value="25:00")
        self.duration_entry = tk.Entry(self.duration_frame, textvariable=self.duration_var,
                                       bg=self.colors["panel"], fg=self.colors["fg"],
                                       insertbackground=self.colors["fg"],
                                       relief="flat", font=("Segoe UI", 11))
        self.duration_entry.bind("<Return>", self._on_duration_change)
        self.duration_entry.bind("<FocusOut>", self._on_duration_change)
        self.duration_entry.grid(row=0, column=1, padx=10, pady=10, sticky="ew")
        Tooltip(self.duration_entry, "Type minutes:seconds, e.g., 05:00")

        # Controls
        self.controls = tk.Frame(self.panel, bg=self.colors["panel"])
        self.controls.grid(row=2, column=0, columnspan=2, pady=4)

        self.start_btn = self._mk_button(self.controls, "Start / Pause (Ctrl+T)", self._toggle_timer, kind="accent")
        Tooltip(self.start_btn, "Start or pause the timer")
        self.start_btn.grid(row=0, column=0, padx=6, pady=8)

        self.reset_btn = self._mk_button(self.controls, "Reset", self._reset_timer, kind="ghost")
        Tooltip(self.reset_btn, "Reset to the set duration")
        self.reset_btn.grid(row=0, column=1, padx=6, pady=8)

        self.mute_btn = self._mk_button(self.controls, "Mute (Ctrl+M)" if not self.audio.is_muted() else "Unmute (Ctrl+M)", self._toggle_mute, kind="ghost")
        Tooltip(self.mute_btn, "Toggle mute")
        self.mute_btn.grid(row=0, column=2, padx=6, pady=8)

        # Sounds panel
        self.sounds_frame = tk.Frame(self.panel, bg=self.colors["panel"])
        self.sounds_frame.grid(row=3, column=0, sticky="nsew", padx=(16, 8), pady=(4, 12))
        self.sounds_frame.grid_columnconfigure(0, weight=1)

        tk.Label(self.sounds_frame, text="Sound:", font=("Segoe UI", 10),
                 bg=self.colors["panel"], fg=self.colors["fg"]).grid(row=0, column=0, sticky="w", pady=(6, 2))

        self.sound_var = tk.StringVar(value="")
        self._reload_sound_list()

        self.sound_dropdown = tk.OptionMenu(self.sounds_frame, self.sound_var, *self.sounds, command=self._on_sound_changed)
        self._style_optionmenu(self.sound_dropdown)
        self.sound_dropdown.grid(row=1, column=0, sticky="ew", pady=(0, 6))

        self.sound_buttons = tk.Frame(self.sounds_frame, bg=self.colors["panel"])
        self.sound_buttons.grid(row=2, column=0, sticky="w")
        self.add_sound_btn = self._mk_button(self.sound_buttons, "Add sound", self._add_sound, kind="ghost")
        Tooltip(self.add_sound_btn, "Import an MP3/WAV/OGG into the app")
        self.add_sound_btn.pack(side="left", padx=(0, 6))
        self.preview_btn = self._mk_button(self.sound_buttons, "Preview", lambda: self.audio.play_once(self.sound_var.get(), preview=True), kind="ghost")
        Tooltip(self.preview_btn, "Play the selected sound once")
        self.preview_btn.pack(side="left")

        # Volume
        self.volume_frame = tk.Frame(self.panel, bg=self.colors["panel"])
        self.volume_frame.grid(row=3, column=1, sticky="nsew", padx=(8, 16), pady=(4, 12))
        self.volume_frame.grid_columnconfigure(0, weight=1)

        tk.Label(self.volume_frame, text="Volume:", font=("Segoe UI", 10),
                 bg=self.colors["panel"], fg=self.colors["fg"]).grid(row=0, column=0, sticky="w", pady=(6, 2))

        self.volume_var = tk.DoubleVar(value=self.audio.get_volume())
        self.volume_slider = tk.Scale(self.volume_frame, from_=0, to=1, resolution=0.01,
                                      orient="horizontal",
                                      bg=self.colors["panel"], fg=self.colors["fg"],
                                      troughcolor=self._mix(self.colors["panel"], self.colors["border"], 0.6),
                                      highlightthickness=0, length=220,
                                      command=self._on_volume_changed)
        self.volume_slider.set(self.audio.get_volume())
        self.volume_slider.grid(row=1, column=0, sticky="ew")
        Tooltip(self.volume_slider, "Adjust volume. A short sound plays to preview.")

        # Hotkeys collapsible panel
        self.hotkeys_panel = tk.Frame(self.panel, bg=self._rounded_box_bg)
        self.hotkeys_panel.grid(row=4, column=0, columnspan=2, sticky="ew", padx=16, pady=(4, 12))
        self.hotkeys_panel.grid_remove()
        self._build_hotkeys_panel()

        # Keyboard focus bindings for Space handling inside app
        self.root.bind("<space>", lambda e: self._space_action())

        # Apply initial theme properly
        self._apply_theme()

    def _on_duration_change(self, event=None):
        dur_txt = self.duration_var.get().strip()
        try:
            m, s = dur_txt.split(":")
            total = int(m) * 60 + int(s)
            if total <= 0:
                total = 1
            self.timer.set_duration(total)
            self.timer.reset()
            self._update_time_label(total)
        except:
            pass

    # ---------- Button factory with hover/press animation ----------
    def _mk_button(self, parent, text, command, kind="ghost"):
        frame = tk.Frame(parent, bg=self.colors["panel"] if parent != self.top else self.colors["bg"])
        btn_bg = {
            "ghost": self.colors["button_bg"],
            "accent": self.colors["accent"],
            "danger": self.colors["danger"]
        }[kind]
        btn_bg_hover = {
            "ghost": self.colors["button_bg_hover"],
            "accent": self.colors["accent_hover"],
            "danger": "#e65b5b"
        }[kind]
        fg = self.colors["button_fg"] if kind != "accent" else "#ffffff"
        base = tk.Label(frame, text=text, bg=btn_bg, fg=fg, font=("Segoe UI Semibold", 10), padx=14, pady=8)
        base.pack()
        base._bg_normal = btn_bg
        base._bg_hover = btn_bg_hover
        base._command = command
        base._scale = 1.0

        def on_enter(_):
            base.config(bg=base._bg_hover)

        def on_leave(_):
            base.config(bg=base._bg_normal)
            self._animate_scale(base, target=1.0)

        def on_down(_):
            self._animate_scale(base, target=0.96)

        def on_up(_):
            self._animate_scale(base, target=1.0)
            base._command()

        base.bind("<Enter>", on_enter)
        base.bind("<Leave>", on_leave)
        base.bind("<ButtonPress-1>", on_down)
        base.bind("<ButtonRelease-1>", on_up)
        return frame

    def _animate_scale(self, widget, target=1.0):
        # Simulate press by adjusting padding; smooth-ish
        try:
            current = getattr(widget, "_scale", 1.0)
            steps = max(1, ANIM_MS // 16)
            delta = (target - current) / steps
            def step(i=0, cur=current):
                cur += delta
                widget._scale = cur
                pad = int(8 * cur)
                widget.config(padx=14, pady=max(6, pad))
                if i < steps:
                    widget.after(16, step, i+1, cur)
                else:
                    widget._scale = target
            step()
        except:
            pass

    # ---------- Styles ----------
    def _style_optionmenu(self, om):
        om.config(bg=self.colors["button_bg"], fg=self.colors["button_fg"], relief="flat",
                  activebackground=self.colors["button_bg_hover"], activeforeground=self.colors["button_fg"],
                  highlightthickness=0, bd=0)
        om["menu"].config(bg=self.colors["panel"], fg=self.colors["fg"], activebackground=self.colors["button_bg_hover"])

    def _apply_theme(self):
        c = self.colors
        self.root.configure(bg=c["bg"])
        self.top.configure(bg=c["bg"])
        self.title_label.configure(bg=c["bg"], fg=c["fg"])
        for child in self.top.winfo_children():
            # buttons are frames with label
            if isinstance(child, tk.Frame):
                child.configure(bg=c["bg"])
                if child.winfo_children():
                    lbl = child.winfo_children()[0]
                    # update based on kind heuristic (by current bg)
                    self._refresh_button_colors(lbl)

        self.panel.configure(bg=c["panel"], highlightbackground=c["border"])

        self.time_label.configure(bg=c["panel"], fg=c["fg"])
        self._rounded_box_bg = self._mix(c["panel"], c["border"], 0.35)
        self.duration_frame.configure(bg=self._rounded_box_bg)
        for w in self.duration_frame.winfo_children():
            if isinstance(w, tk.Label):
                w.configure(bg=self._rounded_box_bg, fg=c["fg"])
            elif isinstance(w, tk.Entry):
                w.configure(bg=c["panel"], fg=c["fg"], insertbackground=c["fg"])

        self.controls.configure(bg=c["panel"])
        for f in self.controls.winfo_children():
            if isinstance(f, tk.Frame) and f.winfo_children():
                lbl = f.winfo_children()[0]
                self._refresh_button_colors(lbl)

        self.sounds_frame.configure(bg=c["panel"])
        for w in self.sounds_frame.winfo_children():
            if isinstance(w, tk.Label):
                w.configure(bg=c["panel"], fg=c["fg"])
        self._style_optionmenu(self.sound_dropdown)
        self.sound_buttons.configure(bg=c["panel"])
        for f in self.sound_buttons.winfo_children():
            if isinstance(f, tk.Frame) and f.winfo_children():
                self._refresh_button_colors(f.winfo_children()[0])

        self.volume_frame.configure(bg=c["panel"])
        for w in self.volume_frame.winfo_children():
            if isinstance(w, tk.Label):
                w.configure(bg=c["panel"], fg=c["fg"])
            elif isinstance(w, tk.Scale):
                w.configure(bg=c["panel"], fg=c["fg"],
                            troughcolor=self._mix(c["panel"], c["border"], 0.6),
                            highlightthickness=0)

        self.hotkeys_panel.configure(bg=self._rounded_box_bg)
        for w in self.hotkeys_panel.winfo_children():
            if isinstance(w, tk.Label):
                w.configure(bg=self._rounded_box_bg, fg=c["fg"])

    

    def _refresh_button_colors(self, lbl):
        c = self.colors
        # Determine kind by current bg
        bg = lbl.cget("bg")
        if bg in (LIGHT["accent"], DARK["accent"], LIGHT["accent_hover"], DARK["accent_hover"]):
            # accent
            lbl._bg_normal = c["accent"]
            lbl._bg_hover = c["accent_hover"]
            lbl.configure(bg=c["accent"], fg="#ffffff")
        elif bg in (LIGHT["danger"], DARK["danger"], "#e65b5b"):
            lbl._bg_normal = c["danger"]
            lbl._bg_hover = "#e65b5b"
            lbl.configure(bg=c["danger"], fg="#ffffff")
        else:
            lbl._bg_normal = c["button_bg"]
            lbl._bg_hover = c["button_bg_hover"]
            lbl.configure(bg=c["button_bg"], fg=c["button_fg"])

    # ---------- Hotkeys panel ----------
    def _build_hotkeys_panel(self):
        def add_row(text):
            tk.Label(self.hotkeys_panel, text=text, font=("Segoe UI", 10),
                     bg=self._rounded_box_bg, fg=self.colors["fg"]).pack(anchor="w", padx=12, pady=4)

        tk.Label(self.hotkeys_panel, text="Hotkeys", font=("Segoe UI Semibold", 12),
                 bg=self._rounded_box_bg, fg=self.colors["fg"]).pack(anchor="w", padx=12, pady=(10, 4))
        add_row("Ctrl+T — Start/Pause timer")
        add_row("Ctrl+M — Mute/Unmute")
        add_row("Space — Close popup and resume timer")
        add_row("Ctrl+Space — Quit the app")

    def _toggle_hotkeys(self):
        self.hotkeys_visible = not self.hotkeys_visible
        if self.hotkeys_visible:
            self.hotkeys_panel.grid()
        else:
            self.hotkeys_panel.grid_remove()

    # ---------- Actions ----------
    def _toggle_theme(self):
        self.theme = "light" if self.theme == "dark" else "dark"
        self.colors = LIGHT if self.theme == "light" else DARK
        self.mode_btn.winfo_children()[0].config(text="Night mode" if self.theme == "light" else "Light mode")
        self._apply_theme()

    def _toggle_timer(self):
        # Apply duration if changed
        dur_txt = self.duration_var.get().strip()
        try:
            m, s = dur_txt.split(":")
            total = int(m) * 60 + int(s)
            if total <= 0:
                total = 1
            self.timer.set_duration(total)
            self.timer.reset()
            self._update_time_label(total)
        except:
            pass
        self.timer.toggle()

    def _reset_timer(self):
        self.timer.reset()
        self._update_time_label(self.timer.get_remaining())

    def _toggle_mute(self):
        is_muted = self.audio.toggle_mute()
        self.mute_btn.winfo_children()[0].config(text=("Unmute (Ctrl+M)" if is_muted else "Mute (Ctrl+M)"))

    def _minimize_to_tray(self):
        self.root.withdraw()

    def restore_from_tray(self):
        self.root.deiconify()
        self.root.after(50, self.root.lift)

    # ---------- Timer events ----------
    def _on_tick(self, remaining):
        self.root.after(0, lambda: self._update_time_label(remaining))

    def _on_finish(self):
        # popup and sound
        self.root.after(0, self._show_popup)

    def _update_time_label(self, remaining):
        self.time_label.config(text=secs_to_mmss(remaining))

    # ---------- Popup ----------
    def _show_popup(self):
        if self.popup and self.popup.winfo_exists():
            try:
                self.popup.destroy()
            except:
                pass
        self.popup = tk.Toplevel(self.root)
        self.popup.overrideredirect(True)
        try:
            self.popup.iconbitmap(self.icon_path)
        except:
            pass
        self.popup.configure(bg=self.colors["popup_bg"])
        self._center(self.popup, 360, 160)

        msg = tk.Label(self.popup, text="Time’s up!", font=("Segoe UI Semibold", 20),
                   bg=self.colors["popup_bg"], fg=self.colors["popup_fg"])
        msg.pack(pady=(20, 6))
        note = tk.Label(self.popup, text="Press Space to dismiss", font=("Segoe UI", 10),
                    bg=self.colors["popup_bg"], fg=self._mix(self.colors["popup_fg"], "#777", 0.4))
        note.pack()
        sound_path = r"C:\Users\User\Documents\SoftTimer\assets\chime.mp3"

        playsound(sound_path)
        time.sleep(1)  # wait 1 second (or length of chime)
        playsound(sound_path)

        btn = self._mk_button(self.popup, "Dismiss", self._dismiss_popup, kind="accent")
        btn.pack(pady=18)

        # play chime.mp3 twice (1 second apart)
        # play chime.mp3 twice (1 second apart)
        def play_chime_twice():
            try:
                chime_path = os.path.join(self.sounds_dir, "chime.mp3")
                self.audio.play_once(chime_path)
                self.root.after(1000, lambda: self.audio.play_once(chime_path))
            except Exception as e:
                print("Error playing chime:", e)

        play_chime_twice()

    # auto close after 8 seconds
        self.popup.after(POPUP_DURATION_MS, self._dismiss_popup)

    def _dismiss_popup(self):
        try:
            self.audio.stop()
        except:
            pass
        if self.popup and self.popup.winfo_exists():
            try:
                self.popup.destroy()
            except:
                pass
        self.timer.reset()
        self.timer.start()


    # ---------- Sound handlers ----------
    def _reload_sound_list(self):
        self.sounds = self.audio.list_sounds()
        if not self.sounds:
            self.sounds = []
        cur = self.sounds[0] if self.sounds else ""
        self.sound_var.set(cur or "")
        if cur:
            self.audio.set_sound(cur)

    def _on_sound_changed(self, value):
        if value:
            self.audio.set_sound(value)
            # play preview at current volume
            self.audio.play_once(value, preview=True)

    def _add_sound(self):
        path = filedialog.askopenfilename(
            title="Select a sound file",
            filetypes=[("Audio Files", "*.mp3 *.wav *.ogg")])
        if not path:
            return
        try:
            dest = self.audio.add_sound(path)
            self._reload_sound_list()
            self.sound_dropdown["menu"].delete(0, "end")
            for s in self.sounds:
                self.sound_dropdown["menu"].add_command(label=s, command=lambda v=s: self.sound_var.set(v))
            self.sound_var.set(dest)
            self.audio.set_sound(dest)
        except Exception as e:
            # silent fail to keep UX simple
            pass

    def _on_volume_changed(self, _):
        v = self.volume_var.get()
        self.audio.set_volume(v)
        # Play a short preview ping with the current selected sound
        self.audio.play_once(self.sound_var.get() or None, preview=True)

    # ---------- Hotkey callbacks (global) ----------
    def hotkey_toggle_timer(self):
        self.root.after(0, self._toggle_timer)

    def hotkey_toggle_mute(self):
        self.root.after(0, self._toggle_mute)

    def hotkey_space_action(self):
        self.root.after(0, self._space_action)

    def hotkey_quit(self):
        self.root.after(0, self._quit_app)

    def _space_action(self):
        # Stop any playing audio immediately
        try:
            self.audio.stop()
        except:
            pass

        if self.popup and self.popup.winfo_exists():
            self._dismiss_popup()


    def _quit_app(self):
        try:
            self.root.destroy()
        except:
            pass

    # ---------- Utilities ----------
    def _mix(self, a_hex, b_hex, t):
        # linear mix of colors
        def h2rgb(h):
            h = h.lstrip("#")
            return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
        def rgb2h(r, g, b):
            return f"#{r:02x}{g:02x}{b:02x}"
        ar, ag, ab = h2rgb(a_hex)
        br, bg, bb = h2rgb(b_hex)
        r = int(ar + (br - ar) * t)
        g = int(ag + (bg - ag) * t)
        b = int(ab + (bb - ab) * t)
        return rgb2h(r, g, b)
