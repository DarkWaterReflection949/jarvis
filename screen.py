"""Serves the dashboard to this laptop only and feeds it live updates."""
import ctypes, json, queue, shutil, subprocess, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PAGE = Path(__file__).resolve().parent / "dashboard.html"


def laptop():
    class Memory(ctypes.Structure):
        _fields_ = [("size", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(f"x{i}", ctypes.c_ulonglong) for i in range(7)]

    class Power(ctypes.Structure):
        _fields_ = [("plugged", ctypes.c_ubyte), ("flag", ctypes.c_ubyte), ("percent", ctypes.c_ubyte), ("saver", ctypes.c_ubyte),
                    ("left", ctypes.c_ulong), ("full", ctypes.c_ulong)]
    memory, power = Memory(), Power()
    memory.size = ctypes.sizeof(memory)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory))
    ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(power))
    disk = shutil.disk_usage("C:\\")
    return {"Battery": power.percent if power.percent <= 100 else None, "Memory": memory.load,
            "Storage": round(disk.used / disk.total * 100)}


class Screen:
    def __init__(self):
        self.viewers, self.lock = [], threading.Lock()
        self.now = {"state": "wake", "opened": [], "asked": 0, "count": 0}
        self.talk_pressed = threading.Event()
        screen = self

        class Handler(BaseHTTPRequestHandler):
            def ours(self):                          # refuse other websites trying to reach in
                return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

            def do_GET(self):
                if not self.ours() or self.path not in ("/", "/live", "/jarvis.ico"):
                    return self.send_error(404)
                self.send_response(200)
                self.send_header("Cache-Control", "no-store")
                if self.path != "/live":
                    page = PAGE.read_bytes() if self.path == "/" else (PAGE.parent / "jarvis.ico").read_bytes()
                    self.send_header("Content-Type", "text/html; charset=utf-8" if self.path == "/" else "image/x-icon")
                    self.send_header("Content-Length", str(len(page)))
                    self.end_headers()
                    return self.wfile.write(page)
                self.send_header("Content-Type", "text/event-stream")
                self.end_headers()
                mine = queue.Queue()
                with screen.lock:
                    mine.put({**screen.now, "stats": laptop()})
                    screen.viewers.append(mine)
                try:
                    while True:
                        try:
                            news = mine.get(timeout=10)
                        except queue.Empty:
                            news = {"stats": laptop()}
                        self.wfile.write(f"data: {json.dumps(news)}\n\n".encode())
                        self.wfile.flush()
                except OSError:
                    pass
                finally:
                    with screen.lock:
                        screen.viewers.remove(mine)

            def do_POST(self):                       # the Talk button; other sites cannot send this header
                if not self.ours() or self.path != "/talk" or self.headers.get("X-Jarvis") != "1":
                    return self.send_error(404)
                screen.talk_pressed.set()
                self.send_response(204)
                self.end_headers()

            def log_message(self, *args):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        self.address = f"http://127.0.0.1:{self.server.server_port}/"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def send(self, **news):
        with self.lock:
            self.now.update({k: v for k, v in news.items() if k in self.now or k in ("who", "text")})
            for viewer in self.viewers:
                viewer.put(news)

    def level(self, sound):
        """How loud a piece of sound is, for the voice bars."""
        self.send(level=round(min(1.0, float(abs(sound.astype("float32")).mean()) / 2600), 3))

    def opened(self, names):
        self.send(opened=(names + self.now["opened"])[:4], count=self.now["count"] + len(names))

    def show(self, browser):
        """Opens the dashboard in its own window, without browser bars."""
        if browser:
            subprocess.Popen([browser, f"--app={self.address}", "--start-maximized"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            import webbrowser
            webbrowser.open(self.address)
