import time
import threading

class TimerCore:
    def __init__(self):
        self._duration_sec = 25 * 60
        self._remaining_sec = self._duration_sec
        self._running = False
        self._lock = threading.Lock()
        self._tick_cb = None
        self._finish_cb = None
        self._thread = None
        self._stop_event = threading.Event()

    def set_callbacks(self, on_tick, on_finish):
        self._tick_cb = on_tick
        self._finish_cb = on_finish

    def set_duration(self, seconds: int):
        with self._lock:
            self._duration_sec = max(1, int(seconds))
            if not self._running:
                self._remaining_sec = self._duration_sec

    def reset(self):
        with self._lock:
            self._remaining_sec = self._duration_sec
        if self._tick_cb:
            self._tick_cb(self._remaining_sec)

    def get_remaining(self):
        with self._lock:
            return self._remaining_sec

    def is_running(self):
        with self._lock:
            return self._running

    def start(self):
        with self._lock:
            if self._running:
                return
            self._running = True
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

    def pause(self):
        with self._lock:
            self._running = False
        self._stop_event.set()

    def toggle(self):
        if self.is_running():
            self.pause()
        else:
            self.start()

    def _run_loop(self):
        last = time.time()
        while not self._stop_event.is_set():
            time.sleep(0.05)
            now = time.time()
            dt = now - last
            last = now
            with self._lock:
                if not self._running:
                    break
                self._remaining_sec -= dt
                rem = self._remaining_sec
            if self._tick_cb:
                self._tick_cb(max(0, rem))
            if rem <= 0:
                with self._lock:
                    self._running = False
                    self._remaining_sec = 0
                if self._finish_cb:
                    self._finish_cb()
                break
