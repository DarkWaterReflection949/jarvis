"""Makes Jarvis behave like a normal Windows app: one copy, own icon, message boxes, and closing the window quits."""
import ctypes, os, sys, threading, time, traceback
from ctypes import wintypes as w
from pathlib import Path

sys.coinit_flags = 0                                 # one Windows mode for every thread, whichever starts first
HERE = Path(__file__).resolve().parent
APP_ID = "Jarvis.Assistant"                          # ties the window to the taskbar icon
user, kernel, shell = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32", use_last_error=True), ctypes.WinDLL("shell32")
user.MessageBoxW.argtypes = [w.HWND, w.LPCWSTR, w.LPCWSTR, w.UINT]
kernel.CreateMutexW.restype, kernel.CreateMutexW.argtypes = w.HANDLE, [w.LPVOID, w.BOOL, w.LPCWSTR]


def note(what):
    """Keeps a short diary of starts and stops in last-run.txt. Nothing you say is ever written there."""
    try:
        file = HERE / "last-run.txt"
        old = file.read_text(encoding="utf-8").splitlines()[-60:] if file.exists() else []
        file.write_text("\n".join([*old, f"{time.strftime('%d %b %H:%M:%S')}  {what}"]) + "\n", encoding="utf-8")
    except OSError:
        pass


def windowless():
    return sys.stdout is None


def tell(text, ask=False):
    """A message box when there is no console. With ask=True returns True for OK and False for Cancel."""
    if windowless():
        return user.MessageBoxW(None, text, "Jarvis", (0x1 if ask else 0) | 0x40 | 0x10000) == 1
    if ask:
        input(text + "\nPress Enter to continue...")
    else:
        print(text)
    return True


def dashboard():
    """The dashboard's window, or None."""
    from hands import BROWSERS, all_windows, owner, text_of
    return next((h for h in all_windows() if text_of(user.GetWindowTextW, h) == "Jarvis" and owner(h)[1] in BROWSERS), None)


def already_running():
    """Only one Jarvis at a time. A second start just brings the first one's window forward."""
    global lock
    lock = kernel.CreateMutexW(None, False, "Local\\JarvisAssistant")
    if ctypes.get_last_error() != 183:
        note("started")
        return False
    window = dashboard()
    if window:
        user.ShowWindow(window, 9 if user.IsIconic(window) else 5)
        user.SetForegroundWindow(window)
    os._exit(0)


def set_app_id(store):
    """Writes the app id and icon into a window's or shortcut's properties."""
    from comtypes import GUID

    class Name(ctypes.Structure):
        _fields_ = [("group", GUID), ("number", w.DWORD)]

    class Value(ctypes.Structure):
        _fields_ = [("kind", ctypes.c_ushort), ("a", ctypes.c_ushort * 3), ("text", ctypes.c_wchar_p), ("b", ctypes.c_void_p)]
    group = GUID("{9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3}")
    method = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(Name), ctypes.POINTER(Value))
    table = ctypes.cast(ctypes.cast(store, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
    launch = f'"{HERE / ".venv" / "Scripts" / "pythonw.exe"}" "{HERE / "jarvis.py"}"'
    # relaunch command, name and icon must be there before the id itself
    for number, text in ((2, launch), (4, "Jarvis"), (3, f"{HERE / 'jarvis.ico'},0"), (5, APP_ID)):
        result = method(table[6])(store, Name(group, number), Value(31, (ctypes.c_ushort * 3)(), text, None))
        if result < 0:
            raise OSError(f"property {number}: {result & 0xffffffff:#x}")
    ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p)(table[7])(store)
    ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(table[2])(store)


def own_window(window):
    """Gives the dashboard Jarvis's icon on the taskbar instead of the browser's."""
    from comtypes import GUID
    store, kind = ctypes.c_void_p(), GUID("{886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99}")
    shell.SHGetPropertyStoreForWindow.argtypes = [w.HWND, ctypes.c_void_p, ctypes.c_void_p]
    if shell.SHGetPropertyStoreForWindow(window, ctypes.byref(kind), ctypes.byref(store)) == 0 and store:
        set_app_id(store)


def watch(quit_now):
    """Waits for the dashboard to appear, then quits Jarvis when you close it, so he never listens unseen."""
    def run():
        ctypes.windll.ole32.CoInitializeEx(None, 0)
        end, window = time.time() + 30, None
        while not window and time.time() < end:
            time.sleep(0.2)
            window = dashboard()
        if not window:
            note("stopped: his window never appeared")
            tell("Jarvis could not open his window, so he has stopped.")
            return quit_now()
        checks = 0
        while True:
            if not user.IsWindow(window):            # closed, or did the browser swap it for a new one?
                time.sleep(1)
                window, checks = dashboard(), 0
                if not window:
                    break
                note("his window was replaced, carrying on")
            if checks in (0, 1, 3, 6, 12, 25):       # the browser sets its own icon while loading, so ours goes on again
                try:
                    own_window(window)
                except OSError:
                    pass                             # only the taskbar icon would look different
            checks += 1
            time.sleep(0.7)
        note("stopped: his window was closed")
        quit_now()
    threading.Thread(target=run, daemon=True).start()


def close_dashboard():
    window = dashboard()
    if window:
        user.PostMessageW(w.HWND(window), 0x10, 0, 0)


def run(main):
    """Runs the program and shows any crash instead of vanishing silently."""
    try:
        main()
        note("stopped: you said goodbye")
    except SystemExit as stop:
        if stop.code:
            note(f"stopped: {stop.code}")
            tell(str(stop.code))
    except Exception:
        details = traceback.format_exc()
        note("stopped: something went wrong, see last-error.txt")
        (HERE / "last-error.txt").write_text(details, encoding="utf-8")
        tell("Something went wrong and Jarvis had to stop.\n\n" + details.strip().splitlines()[-1] + "\n\nThe details are in last-error.txt in the Jarvis folder.")
    close_dashboard()
    os._exit(0)
