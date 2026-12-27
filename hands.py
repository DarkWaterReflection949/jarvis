"""Closes apps and tabs, clicks things inside windows, types, presses keys and scrolls."""
import ctypes, difflib, queue, re, threading, time
from collections import namedtuple
from ctypes import wintypes as w
from pathlib import Path

from opener import ALIASES, plain, tidy

Window = namedtuple("Window", "hwnd title exe pid")
Control = namedtuple("Control", "number kind name element box")

EXES = {"word": "winword", "powerpoint": "powerpnt", "visual studio code": "code", "file explorer": "explorer", "microsoft edge": "msedge",
        "opera browser": "opera", "command prompt": "cmd", "task manager": "taskmgr", "google chrome": "chrome", "terminal": "windowsterminal"}
BROWSERS = {"msedge", "brave", "opera", "chrome", "firefox", "vivaldi"}

# Clicking anything with these words is checked with you first
RISKY = re.compile(r"\b(send|delete|remove|erase|discard|don.?t save|buy|pay|purchase|order|check ?out|submit|post|publish|tweet|uninstall|install|"
                   r"format|reset|transfer|subscribe|unsubscribe|sign out|log out|confirm|empty|permanently|shut ?down|restart)\b", re.I)
CHATS = re.compile(r"whatsapp|messenger|instagram|discord|telegram|slack|teams|gmail|outlook|mail|message|chat|snapchat|reddit|twitter|\bX\b", re.I)
SENSITIVE = {"cmd", "powershell", "pwsh", "powershell_ise", "windowsterminal", "mintty", "regedit", "sechealthui", "claude"}

KEYS = {"enter": 13, "return": 13, "escape": 27, "esc": 27, "tab": 9, "space": 32, "spacebar": 32, "backspace": 8, "delete": 46, "home": 36,
        "end": 35, "page up": 33, "page down": 34, "up": 38, "down": 40, "left": 37, "right": 39, "control": 17, "ctrl": 17, "shift": 16,
        "alt": 18, "windows": 91, "win": 91, "insert": 45, "volume up": 175, "volume down": 174, "mute": 173, "play pause": 179,
        "next track": 176, "previous track": 177} | {f"f{i}": 111 + i for i in range(1, 13)} | {c: ord(c.upper()) for c in "abcdefghijklmnopqrstuvwxyz0123456789"}
MEDIA = range(173, 180)
SHORTCUTS = {"undo": "ctrl+z", "undo that": "ctrl+z", "redo": "ctrl+y", "copy": "ctrl+c", "copy that": "ctrl+c", "paste": "ctrl+v", "cut": "ctrl+x",
             "save": "ctrl+s", "save it": "ctrl+s", "save this": "ctrl+s", "select all": "ctrl+a", "select everything": "ctrl+a", "go back": "alt+left",
             "go forward": "alt+right", "refresh": "f5", "refresh the page": "f5", "reload": "f5", "next tab": "ctrl+tab",
             "previous tab": "ctrl+shift+tab", "new line": "enter", "start slideshow": "f5", "start the slideshow": "f5", "end slideshow": "escape",
             "end the slideshow": "escape", "next slide": "right", "previous slide": "left", "volume up": "volume up", "turn it up": "volume up",
             "volume down": "volume down", "turn it down": "volume down", "mute": "mute", "unmute": "mute", "pause": "play pause", "play": "play pause",
             "pause the music": "play pause", "next song": "next track", "previous song": "previous track", "show desktop": "windows+d",
             "show the desktop": "windows+d"}
COUNTS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}

# Windows' own numbers for kinds of control
KINDS = {50000: "button", 50002: "checkbox", 50003: "dropdown", 50004: "text box", 50005: "link", 50007: "list item", 50011: "menu item",
         50013: "option", 50015: "slider", 50019: "tab", 50020: "text", 50024: "tree item", 50029: "row", 50030: "document", 50031: "button"}


class Cannot(Exception):
    """Something he couldn't do, in words he can say."""


# ---- talking to Windows ----------------------------------------------------
user, kernel, dwm = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32"), ctypes.WinDLL("dwmapi")
CALLBACK = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
for f, res, args in ((user.EnumWindows, w.BOOL, [CALLBACK, w.LPARAM]), (user.IsWindowVisible, w.BOOL, [w.HWND]), (user.IsWindow, w.BOOL, [w.HWND]),
                     (user.IsIconic, w.BOOL, [w.HWND]), (user.GetWindowTextW, ctypes.c_int, [w.HWND, w.LPWSTR, ctypes.c_int]),
                     (user.GetClassNameW, ctypes.c_int, [w.HWND, w.LPWSTR, ctypes.c_int]), (user.GetForegroundWindow, w.HWND, []),
                     (user.SetForegroundWindow, w.BOOL, [w.HWND]), (user.ShowWindow, w.BOOL, [w.HWND, ctypes.c_int]),
                     (user.GetAncestor, w.HWND, [w.HWND, w.UINT]), (user.GetWindowLongW, w.LONG, [w.HWND, ctypes.c_int]),
                     (user.PostMessageW, w.BOOL, [w.HWND, w.UINT, w.WPARAM, w.LPARAM]), (user.WindowFromPoint, w.HWND, [w.POINT]),
                     (user.GetWindowThreadProcessId, w.DWORD, [w.HWND, ctypes.POINTER(w.DWORD)]),
                     (kernel.OpenProcess, w.HANDLE, [w.DWORD, w.BOOL, w.DWORD]), (kernel.CloseHandle, w.BOOL, [w.HANDLE]),
                     (kernel.QueryFullProcessImageNameW, w.BOOL, [w.HANDLE, w.DWORD, w.LPWSTR, ctypes.POINTER(w.DWORD)]),
                     (dwm.DwmGetWindowAttribute, ctypes.c_long, [w.HWND, w.DWORD, ctypes.c_void_p, w.DWORD])):
    f.restype, f.argtypes = res, args


class Mouse(ctypes.Structure):
    _fields_ = [("x", w.LONG), ("y", w.LONG), ("data", w.LONG), ("flags", w.DWORD), ("time", w.DWORD), ("extra", ctypes.c_size_t)]


class Key(ctypes.Structure):
    _fields_ = [("code", w.WORD), ("scan", w.WORD), ("flags", w.DWORD), ("time", w.DWORD), ("extra", ctypes.c_size_t)]


class Either(ctypes.Union):
    _fields_ = [("mouse", Mouse), ("key", Key)]


class Input(ctypes.Structure):
    _fields_ = [("type", w.DWORD), ("is_", Either)]


def send(*inputs):
    batch = (Input * len(inputs))(*inputs)
    if user.SendInput(len(batch), batch, ctypes.sizeof(Input)) != len(batch):
        raise Cannot("Windows would not let me control that window")


def key(code, up=False):
    extended = 1 if code in (33, 34, 35, 36, 37, 38, 39, 40, 45, 46, 91) or code in MEDIA else 0
    return Input(1, Either(key=Key(code, user.MapVirtualKeyW(code, 0), extended | (2 if up else 0))))


def letter(unit, up=False):
    return Input(1, Either(key=Key(0, unit, 4 | (2 if up else 0))))


def mouse(flags, data=0):
    return Input(0, Either(mouse=Mouse(0, 0, data, flags)))


def press(codes):
    send(*[key(c) for c in codes], *[key(c, True) for c in reversed(codes)])


def all_windows():
    """Every visible window, front to back."""
    found = []

    def add(hwnd, _):
        if user.IsWindowVisible(hwnd):
            hidden = w.DWORD()
            dwm.DwmGetWindowAttribute(hwnd, 14, ctypes.byref(hidden), 4)
            if not hidden.value:
                found.append(hwnd)
        return True
    user.EnumWindows(CALLBACK(add), 0)
    return found


def text_of(call, hwnd):
    room = ctypes.create_unicode_buffer(512)
    call(hwnd, room, 512)
    return room.value


def owner(hwnd):
    pid = w.DWORD()
    user.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    exe, handle = "", kernel.OpenProcess(0x1000, False, pid.value)
    if handle:
        room, size = ctypes.create_unicode_buffer(1024), w.DWORD(1024)
        if kernel.QueryFullProcessImageNameW(handle, 0, room, ctypes.byref(size)):
            exe = Path(room.value).stem.lower()
        kernel.CloseHandle(handle)
    return pid.value, exe


def app_windows():
    """Windows a person would call an app, front to back, leaving out Jarvis himself and the desktop."""
    found = []
    for hwnd in all_windows():
        title, kind = text_of(user.GetWindowTextW, hwnd), text_of(user.GetClassNameW, hwnd)
        if not title or kind in ("Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd", "Windows.UI.Core.CoreWindow"):
            continue
        if user.GetWindowLongW(hwnd, -20) & 0x80 or title == "Jarvis" or title.startswith(("Jarvis - .venv", "Jarvis - Start")):
            continue
        pid, exe = owner(hwnd)
        found.append(Window(hwnd, title, exe, pid))
    return found


def key_codes(phrase):
    """'control shift s' or 'ctrl+s' -> key numbers, or None if it isn't keys."""
    words, codes = re.sub(r"\bplus\b|\+|\bkeys?\b|\bthe\b", " ", phrase.lower()).split(), []
    while words:
        for size in (2, 1):
            code = KEYS.get(" ".join(words[:size])) if len(words) >= size else None
            if code:
                codes.append(code)
                words = words[size:]
                break
        else:
            return None
    # several keys only make sense together when the first ones are held down
    return codes if codes and all(c in (16, 17, 18, 91) for c in codes[:-1]) else None


def closeness(wanted, name):
    name = plain(name)
    if not name or not wanted:
        return 0
    if name == wanted:
        return 1
    if name.startswith(wanted + " "):
        return 0.95
    if re.search(rf"(?<!\w){re.escape(wanted)}(?!\w)", name):
        return 0.9
    near = difflib.SequenceMatcher(None, wanted, name).ratio()
    return near if near >= 0.8 else 0


class Hands:
    def __init__(self):
        try:
            user.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))      # so positions are right on scaled screens
        except AttributeError:
            pass
        self.seen, self.jobs = [], queue.Queue()
        self.met = set()
        self.current = None                          # the window he is working in during one request
        threading.Thread(target=self._work, daemon=True).start()

    # Reading windows can hang if an app is frozen, so it happens on a separate thread
    def _work(self):
        import sys
        sys.coinit_flags = 0
        ctypes.windll.ole32.CoInitializeEx(None, 0)  # needed when another thread loaded comtypes first
        import comtypes.client
        self.ui = comtypes.client.GetModule("UIAutomationCore.dll")
        self.auto = comtypes.client.CreateObject("{ff48dba4-60ef-4201-aa87-54103eef594e}", interface=self.ui.IUIAutomation)
        while True:
            job, answer = self.jobs.get()
            try:
                answer.put((job(), None))
            except Exception as error:
                answer.put((None, error))

    def _ask(self, job, patience=15):
        answer = queue.Queue()
        self.jobs.put((job, answer))
        try:
            value, error = answer.get(timeout=patience)
        except queue.Empty:
            raise Cannot("that window is not responding") from None
        if error:
            raise error if isinstance(error, Cannot) else Cannot("I could not work with that window") from error
        return value

    # ---- choosing a window ------------------------------------------------
    def front(self):
        windows = app_windows()
        window = next((x for x in windows if not user.IsIconic(x.hwnd)), None)
        if not window:
            raise Cannot("there is no window open to work in")
        return window

    def target(self):
        """The window to act on: the one he started with, even if you click elsewhere meanwhile."""
        if self.current:
            windows = app_windows()
            mine = [x for x in windows if x.hwnd == self.current.hwnd or
                    (x.pid == self.current.pid and x.exe not in BROWSERS | {"applicationframehost", "explorer"})]
            if mine:                                 # its own pop-up dialogs count too, and come first
                self.current = mine[0]
                return mine[0]
        self.current = self.front()
        return self.current

    def match(self, name):
        """Returns (windows, True if the name is the app's own name rather than words in a title)."""
        wanted = plain(re.sub(r"^(the|my) | (app|application|window|program)$", "", plain(name)))
        wanted = ALIASES.get(wanted, wanted)
        exe = EXES.get(wanted, wanted.replace(" ", ""))
        windows = app_windows()
        named = [x for x in windows if x.exe == exe or plain(x.title) == wanted or
                 (x.exe not in BROWSERS and plain(re.split(r" [-–—] ", x.title)[-1]) == wanted)]
        if named:
            return named, True
        return [x for x in windows if closeness(wanted, x.title) >= 0.9], False

    def bring_forward(self, window):
        def ready():
            now = user.GetForegroundWindow()
            return now and (now == window.hwnd or user.GetAncestor(now, 3) == window.hwnd or
                            (window.exe != "applicationframehost" and owner(now)[0] == window.pid and not text_of(user.GetWindowTextW, now)))
        if user.IsIconic(window.hwnd):
            user.ShowWindow(window.hwnd, 9)
        for _ in range(3):
            if ready():
                return
            press([0xE8])                            # an unused key: Windows then lets us change the front window
            user.SetForegroundWindow(window.hwnd)
            time.sleep(0.25)
        if not ready():
            raise Cannot("I could not bring that window to the front")

    def switch(self, name):
        windows, _ = self.match(name)
        if not windows:
            raise Cannot(f"{name} is not open")
        self.bring_forward(windows[0])
        self.current = windows[0]
        return windows[0]

    def wait_for_new(self, before, patience=8):
        """After opening something, waits for its window."""
        self.current = None
        end = time.time() + patience
        while time.time() < end:
            new = [x for x in app_windows() if x.hwnd not in before]
            if new:
                time.sleep(1)
                self.current = new[0]
                return
            time.sleep(0.2)

    # ---- seeing and clicking ----------------------------------------------
    def look(self, name=""):
        """Lists the buttons, links, boxes and text in a window."""
        window = self.switch(name) if name else self.target()
        self.seen = self._ask(lambda: self._controls(window))
        if window.hwnd not in self.met:              # browsers only reveal the page a few seconds after somebody first asks
            self.met.add(window.hwnd)
            end = time.time() + (8 if window.exe in BROWSERS else 1.5)
            while time.time() < end and (len(self.seen) < 4 or (window.exe in BROWSERS and not any(c.kind == "document" for c in self.seen))):
                time.sleep(0.5)
                self.seen = self._ask(lambda: self._controls(window))
        return window

    def _controls(self, window):
        auto, ui = self.auto, self.ui
        want = auto.CreateCacheRequest()
        for number in (30005, 30003, 30001, 30019):  # name, kind, position, is-password
            want.AddProperty(number)
        rule = auto.CreateAndCondition(auto.CreatePropertyCondition(30022, False), auto.CreatePropertyCondition(30010, True))
        roots = [h for h in all_windows() if h != window.hwnd and not text_of(user.GetWindowTextW, h) and
                 (text_of(user.GetClassNameW, h) == "#32768" or (window.exe != "applicationframehost" and owner(h)[0] == window.pid))][:4]
        found, texts = [], 0
        for root in [*roots, window.hwnd]:
            try:
                items = auto.ElementFromHandle(root).FindAllBuildCache(ui.TreeScope_Descendants, rule, want)
            except Exception:
                if root == window.hwnd:
                    raise
                continue
            for i in range(min(items.Length, 4000)):
                item = items.GetElement(i)
                kind, name = KINDS.get(item.CachedControlType), re.sub(r"\s+", " ", item.CachedName or "").strip()
                box = item.CachedBoundingRectangle
                if not kind or box.right - box.left < 2 or (not name and kind != "text box"):
                    continue
                if item.CachedIsPassword:
                    kind = "password box"
                if kind == "text":
                    texts += 1
                    if texts > 80:
                        continue
                found.append(Control(len(found) + 1, kind, name, item, (box.left, box.top, box.right, box.bottom)))
                if len(found) >= 260:
                    return found
        return found

    def describe(self, window):
        """What Claude gets to read about a window."""
        lines = [f'{c.number} {c.kind} "{c.name[:90]}"' for c in self.seen]
        return f'Window "{window.title}":\n' + ("\n".join(lines) or "nothing readable")

    def find(self, wanted, again=True):
        """Finds a control by its number from the last look, or by name."""
        if re.fullmatch(r"\d{1,3}", wanted) and 0 < int(wanted) <= len(self.seen):
            return self.seen[int(wanted) - 1]
        self.look()
        kind = re.search(r" (button|link|tab|box|checkbox|menu|option|icon)$", plain(wanted))
        name = re.sub(r"^the | (button|link|tab|box|checkbox|menu|option|icon)$", "", plain(wanted))
        best, score = None, 0
        for control in self.seen:
            points = max(closeness(name, control.name), closeness(plain(wanted), control.name))
            if points:
                points -= 0.2 if control.kind in ("text", "document") else 0
                points += 0.05 if kind and kind[1] in control.kind else 0
            if points > score:
                best, score = control, points
        if (not best or score < 0.65) and again:     # the window may still be loading
            time.sleep(0.8)
            return self.find(wanted, again=False)
        if not best or score < 0.65:
            raise Cannot(f"I cannot find {wanted} in that window")
        return best

    def click(self, control, how="click"):
        window = self.target()
        self.bring_forward(window)
        if how == "click" and self._ask(lambda: self._activate(control)):
            return
        left, top, right, bottom = control.box
        x, y = (left + right) // 2, (top + bottom) // 2
        under = user.GetAncestor(user.WindowFromPoint(w.POINT(x, y)), 2)
        if owner(under)[0] != window.pid and under != window.hwnd:
            raise Cannot("something is covering it")
        user.SetCursorPos(x, y)
        down, up = (8, 16) if how == "rightclick" else (2, 4)
        for _ in range(2 if how == "doubleclick" else 1):
            send(mouse(down), mouse(up))

    def _activate(self, control):
        """Presses a control the way a screen reader would. Returns False if it needs a real mouse click."""
        ui, item = self.ui, control.element
        if control.kind in ("text box", "password box", "document"):
            item.SetFocus()
            return True
        for number, kind, act in ((10000, ui.IUIAutomationInvokePattern, "Invoke"), (10015, ui.IUIAutomationTogglePattern, "Toggle"),
                                  (10010, ui.IUIAutomationSelectionItemPattern, "Select")):
            pattern = item.GetCurrentPattern(number)
            if pattern:
                getattr(pattern.QueryInterface(kind), act)()
                return True
        pattern = item.GetCurrentPattern(10005)
        if pattern:
            pattern = pattern.QueryInterface(ui.IUIAutomationExpandCollapsePattern)
            pattern.Expand() if pattern.CurrentExpandCollapseState == 0 else pattern.Collapse()
            return True
        return False

    # ---- keyboard and wheel -----------------------------------------------
    def type(self, text):
        window = self.target()
        self.bring_forward(window)
        if self._ask(lambda: bool(self.auto.GetFocusedElement().CurrentIsPassword)):
            raise Cannot("that is a password box, so you should type that yourself")
        chat = CHATS.search(window.title)
        for line_number, line in enumerate(text.replace("\r", "").split("\n")):
            if line_number:
                press([16, 13] if chat else [13])    # in chats Enter alone would send it
            units = memoryview(line.encode("utf-16-le")).cast("H")
            for i in range(0, len(units), 40):
                if user.GetForegroundWindow() != window.hwnd and not self._same_app(window):
                    raise Cannot("another window came to the front, so I stopped typing")
                send(*[letter(u, up) for u in units[i:i + 40] for up in (False, True)])
                time.sleep(0.02)

    @staticmethod
    def _same_app(window):
        return owner(user.GetForegroundWindow())[0] == window.pid

    def press(self, keys):
        codes = key_codes(keys)
        if not codes:
            raise Cannot(f"I do not know the key {keys}")
        if codes[-1] in MEDIA:
            for _ in range(5 if codes[-1] in (174, 175) else 1):
                press(codes)
            return
        if codes[0] != 91:
            self.bring_forward(self.target())
        press(codes)

    def scroll(self, way):
        window = self.target()
        self.bring_forward(window)
        amount = 15 if re.search(r"lot|way|far|bottom|top", way) else 5
        if "bottom" in way or "top" in way:
            return press([17, 35 if "bottom" in way else 36])
        box = w.RECT()
        user.GetWindowRect(w.HWND(window.hwnd), ctypes.byref(box))
        user.SetCursorPos((box.left + box.right) // 2, (box.top + box.bottom) // 2)
        for _ in range(amount):
            send(mouse(0x800, 120 if "up" in way else -120))
            time.sleep(0.02)

    # ---- closing -----------------------------------------------------------
    def close(self, name):
        """Closes politely, so apps can still ask about unsaved work. Returns what to say."""
        name = plain(name)
        tabs = re.fullmatch(r"(?:(?:this|the|current|that) )?tab|(?:the )?(?:last )?(\d+|" + "|".join(COUNTS) + r") tabs", name)
        if tabs:
            return self._close_tabs(COUNTS.get(tabs[1]) or int(tabs[1] or 1))
        if name in ("", "this", "it", "that", "window", "this window", "the window", "that window", "this app"):
            windows = [self.target()]
        else:
            windows, own_name = self.match(name)
            by_tab = [] if own_name else [x for x in app_windows() if x.exe in BROWSERS]
            if by_tab:                               # "close YouTube" means that tab, never the whole browser
                shown = self._close_named_tab(re.sub(r"^the | tabs?$", "", name), by_tab)
                if shown:
                    return f"Closed the {shown} tab"
                windows = [x for x in windows if x.exe not in BROWSERS]
        if not windows:
            raise Cannot(f"{name} is not open")
        return self._close_windows(windows, name if name not in ("", "it", "this", "that") else windows[0].title)

    def close_all(self):
        return self._close_windows(app_windows(), "everything")

    def _close_windows(self, windows, name):
        for x in windows:
            user.PostMessageW(x.hwnd, 0x10, 0, 0)    # the same as pressing the X
        end = time.time() + 2.5
        while time.time() < end:
            left = [x for x in windows if user.IsWindow(x.hwnd) and x.hwnd in all_windows()]
            if not left:
                return f"Closed {name}"
            time.sleep(0.15)
        return f"I asked {name} to close, but it is still open. It may want to know about saving"

    def _close_tabs(self, count):
        window = self.target()
        if window.exe not in BROWSERS:
            raise Cannot("the window in front is not a browser")
        for _ in range(min(count, 30)):
            self.bring_forward(window)
            if not self._shut_tab(window):
                raise Cannot("the tab did not close. It may be asking you something")
            if not user.IsWindow(window.hwnd):
                break
        return "Closed the tab" if count == 1 else f"Closed {count} tabs"

    def _close_named_tab(self, name, windows):
        for window in windows:
            tab = self._ask(lambda: self._tab(window, name))
            if not tab:
                continue
            title = tab.CurrentName
            self.bring_forward(window)
            self._ask(lambda: tab.GetCurrentPattern(10010).QueryInterface(self.ui.IUIAutomationSelectionItemPattern).Select())
            end = time.time() + 2
            while time.time() < end:                 # only close once the right tab is really showing
                if closeness(name, text_of(user.GetWindowTextW, window.hwnd)) >= 0.9:
                    if not self._shut_tab(window):
                        raise Cannot("the tab did not close. It may be asking you something")
                    return re.split(r" [-–—|] ", title)[0][:40] if len(name) < 3 else name
                time.sleep(0.1)
        return None

    def _shut_tab(self, window):
        """Presses Ctrl+W and makes sure a tab really went away."""
        before = self._ask(lambda: len(self._tabs(window)))
        press([17, ord("W")])
        end = time.time() + 3
        while time.time() < end:
            time.sleep(0.15)
            if not user.IsWindow(window.hwnd) or not user.IsWindowVisible(window.hwnd):
                return True
            try:
                if self._ask(lambda: len(self._tabs(window))) < before:
                    return True
            except Cannot:
                pass                                 # the window vanished while we were counting
        return False

    def _tabs(self, window):
        items = self.auto.ElementFromHandle(window.hwnd).FindAll(self.ui.TreeScope_Descendants, self.auto.CreatePropertyCondition(30003, 50019))
        return [items.GetElement(i) for i in range(items.Length)]

    def _tab(self, window, name):
        for item in self._tabs(window):
            if closeness(name, item.CurrentName or "") >= 0.9 and item.GetCurrentPattern(10010):
                return item
        return None

    # ---- what needs a yes from you ------------------------------------------
    def check_first(self, verb, what, from_claude):
        """Returns the question to ask before doing something risky, or None if it is fine to go ahead."""
        if verb in ("click", "doubleclick", "rightclick"):
            if RISKY.search(what.name) or (from_claude and self.target().exe in SENSITIVE) or self.target().title == "Windows Security":
                return f"Shall I click {what.name or 'that'}"
        if verb == "close" and what == "everything":
            return "Shall I close every window"
        if from_claude and verb in ("type", "press"):
            window = self.target()
            if window.exe in SENSITIVE or window.title == "Run":
                return f"Shall I {verb} {what} in {window.title[:40]}"
            if verb == "press" and 13 in (key_codes(what) or []) and CHATS.search(window.title):
                return "Shall I press Enter, which may send it"
            if verb == "press" and (key_codes(what) or [0])[-1] == 46:
                return "Shall I press Delete"
        return None

    # ---- understanding simple commands -------------------------------------
    def understand(self, sentence):
        """Turns a plain command into [(action, details)]. Returns None if Claude should work it out."""
        said = tidy(sentence)
        text = said.lower()
        if text in SHORTCUTS:
            return [("press", SHORTCUTS[text])]
        m = re.fullmatch(r"type(?: in| out)?[,:]? (.+)", said, re.I | re.S)
        if m:
            return None if re.search(r"\b(?:and|then) (?:then )?(?:press|hit|click|send|type)\b", text) else [("type", m[1].strip("\"'“”") + (sentence.strip()[-1] if sentence.strip()[-1] in "?!" else ""))]
        if re.search(r"\b(?:and|then) (?:then )?(?:open|click|press|type|scroll|go|search|select|launch|play)\b", text):
            return None                              # several different steps: leave it to Claude
        if re.fullmatch(r"(?:close|exit) (?:everything|all(?: (?:the|my))?(?: open)? (?:windows|apps|applications))", text):
            return [("close", "everything")]
        m = re.fullmatch(r"(?:close|exit|shut)(?: down)? (.+)", text)
        if m:
            whole = m[1]
            if self.match(whole)[0]:
                return [("close", whole)]
            return [("close", p) for p in re.split(r"\s*,\s*(?:and )?|\s+and\s+(?:close )?", whole) if p]
        m = re.fullmatch(r"(double|right)[ -]?click(?: on)? (.+)", text)
        if m:
            return [(m[1] + "click", m[2])]
        m = re.fullmatch(r"(?:click|tap)(?: on)? (.+)", text)
        if m:
            return [("click", m[1])]
        m = re.fullmatch(r"(?:press|hit) (.+)", text)
        if m:
            return [("press", m[1])] if key_codes(m[1]) else [("click", m[1])]
        if re.fullmatch(r"scroll(?: (?:all the way|to the))?(?: (?:up|down|top|bottom))(?: a lot| more| please)?|scroll", text):
            return [("scroll", text if text != "scroll" else "down")]
        m = re.fullmatch(r"(?:switch|go back|change) to (.+)", text)
        if m and self.match(m[1])[0]:
            return [("switch", m[1])]
        m = re.fullmatch(r"(minimi[sz]e|maximi[sz]e)(?: (.+))?", text)
        if m:
            return [(m[1].replace("s", "z"), re.sub(r"^(?:it|this|that|the window|this window)$", "", m[2] or ""))]
        return None

    def resize(self, verb, name):
        window = self.match(name)[0][:1] if name else [self.target()]
        if not window:
            raise Cannot(f"{name} is not open")
        user.ShowWindow(window[0].hwnd, 6 if verb == "minimize" else 3)
