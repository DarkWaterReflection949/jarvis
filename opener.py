"""Opens apps, folders, websites and groups of browser tabs by name."""
import difflib, json, os, re, subprocess, winreg
from urllib.parse import quote_plus

from settings import CHOSEN

BROWSER = CHOSEN["browser"]        # used for every tab, search and the dashboard
MAX_AT_ONCE = 30         # so a misheard "open 500 tabs" can't freeze the laptop

# Extra sites are easy to add. Any address such as "example.com" works without being listed.
SITES = {
    "youtube": "youtube.com", "gmail": "mail.google.com", "google": "google.com", "google drive": "drive.google.com",
    "google docs": "docs.google.com", "google slides": "slides.google.com", "google maps": "maps.google.com",
    "google classroom": "classroom.google.com", "google calendar": "calendar.google.com", "google translate": "translate.google.com",
    "chatgpt": "chatgpt.com", "claude": "claude.ai", "gemini": "gemini.google.com", "whatsapp": "web.whatsapp.com",
    "instagram": "instagram.com", "facebook": "facebook.com", "twitter": "x.com", "x": "x.com", "reddit": "reddit.com",
    "netflix": "netflix.com", "prime video": "primevideo.com", "spotify": "open.spotify.com", "twitch": "twitch.tv",
    "discord": "discord.com/app", "telegram": "web.telegram.org", "linkedin": "linkedin.com", "pinterest": "pinterest.com",
    "tiktok": "tiktok.com", "snapchat": "web.snapchat.com", "amazon": "amazon.com", "ebay": "ebay.com", "flipkart": "flipkart.com",
    "wikipedia": "wikipedia.org", "github": "github.com", "stack overflow": "stackoverflow.com", "khan academy": "khanacademy.org",
    "desmos": "desmos.com/calculator", "wolfram alpha": "wolframalpha.com", "canva": "canva.com", "notion": "notion.so",
}
SEARCH = {
    "google": "https://www.google.com/search?q=", "youtube": "https://www.youtube.com/results?search_query=",
    "amazon": "https://www.amazon.com/s?k=", "wikipedia": "https://en.wikipedia.org/w/index.php?search=",
    "reddit": "https://www.reddit.com/search/?q=", "github": "https://github.com/search?q=", "bing": "https://www.bing.com/search?q=",
}
FOLDERS = {"downloads": "shell:Downloads", "documents": "shell:Personal", "desktop": "shell:Desktop", "pictures": "shell:My Pictures",
           "music": "shell:My Music", "videos": "shell:My Video", "recycle bin": "shell:RecycleBinFolder"}
ALIASES = {"vs code": "visual studio code", "vscode": "visual studio code", "edge": "microsoft edge", "opera": "opera browser",
           "teams": "microsoft teams", "store": "microsoft store", "files": "file explorer", "explorer": "file explorer",
           "my files": "file explorer", "cmd": "command prompt", "power point": "powerpoint", "whiteboard": "microsoft whiteboard",
           "clipchamp": "microsoft clipchamp", "acrobat": "adobe acrobat", "news": "microsoft news", "calc": "calculator"}
SHOWN = {"youtube": "YouTube", "github": "GitHub", "chatgpt": "ChatGPT", "linkedin": "LinkedIn", "tiktok": "TikTok", "whatsapp": "WhatsApp", "x": "X"}
NUMBERS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())} | {
    "a": 1, "an": 1, "another": 1, "a couple of": 2, "a few": 3, "fifteen": 15, "twenty": 20}
# What the speech model sometimes writes, and what was meant
SLIPS = [(r"^(?:op|oen|oben|openp|opens|opened|hopen|upen|opan)\b", "open"), (r"^(?:tpe|typ|tipe|tape|types|typed)\b", "type"), (r"^(?:bress|pres|brest|dress)\b", "press"), (r"^(?:clothes|closed|clothe)\b", "close"), (r"\b(?:crol+|c?trol+|ctrol+|cntrl|controls?|contro|ctrl)\b(?=[ +]\w+$)", "control"),
         (r"(?<=control )(?:as|ass|es|yes|less)$", "s"), (r"(?<=control )(?:see|sea)$", "c"), (r"(?<=control )(?:vee|we)$", "v"), (r"(?<=control )(?:zed|zee)$", "z"),
         (r"^close this (?:time|type|tap|tub|tabs)$", "close this tab"), (r"(?<=[ ,])what'?s ?(?:up|app)\b", "whatsapp"),
         (r"(?<=open )(?:grave|braid|brade|braves|bray|brief)$", "brave"), (r"\b(?:braid|brade|braves)\b", "brave"), (r"\bg ?mail\b", "gmail"), (r"\byou ?tube\b", "youtube")]
VERB = r"(?:open(?: up)?|launch|start(?: up)?|go to|pull up|bring up|run|visit)"
BROWSER_WORDS = {"browser", "my browser", "web browser", "the browser", "internet"}


def plain(name):
    return re.sub(r"\s+", " ", re.sub(r"[^\w.+/ ]|_", " ", name.lower())).strip(" .")


def tidy(sentence):
    """Drops the politeness around a command: 'Could you open Word, please?' -> 'open Word'"""
    text = sentence.strip().rstrip(".?!")
    text = re.sub(r"^(?:(?:hey|ok|okay|jarvis|please|and|now|can you|could you|would you|will you|i want you to|i need you to)[, ]+)+", "", text, flags=re.I)
    text = re.sub(r"(?:[, ]+(?:please|for me|right now|now|jarvis|sir))+$", "", text, flags=re.I)
    if not text.lower().startswith("type"):
        for slip, meant in SLIPS:
            text = re.sub(slip, meant, text, flags=re.I)
    return text


def web_address(text):
    text = re.sub(r"\s+dot\s+", ".", text.strip().rstrip(".?!,").lower() if "/" not in text else text.strip())
    if re.match(r"https?://[^\s\"]+$", text, re.I):
        return text
    if re.match(r"[\w-]+(\.[\w-]+)*\.[a-z]{2,}(/[^\s\"]*)?$", text, re.I):
        return "https://" + text
    return None


class Opener:
    def __init__(self):
        script = "[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-StartApps | ConvertTo-Json -Compress"
        found = subprocess.run(["powershell", "-NoProfile", "-Command", script], capture_output=True, text=True, encoding="utf-8",
                               creationflags=subprocess.CREATE_NO_WINDOW).stdout
        listed = json.loads(found or "[]")
        self.apps = {}                               # spoken name -> (shown name, Windows id)
        for app in listed if isinstance(listed, list) else [listed]:
            if "uninstall" not in app["Name"].lower():
                self.apps.setdefault(plain(app["Name"]), (app["Name"], app["AppID"]))
        self.browsers = self._browsers()
        self.default = BROWSER if BROWSER in self.browsers else self._default_browser()

    @staticmethod
    def _read(root, path, value=""):
        try:
            with winreg.OpenKey(root, path) as key:
                return winreg.QueryValueEx(key, value)[0]
        except OSError:
            return ""

    def _browsers(self):
        found = {}
        for root in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
            base = r"SOFTWARE\Clients\StartMenuInternet"
            try:
                with winreg.OpenKey(root, base) as key:
                    names = [winreg.EnumKey(key, i) for i in range(winreg.QueryInfoKey(key)[0])]
            except OSError:
                continue
            for name in names:
                exe = self._read(root, rf"{base}\{name}\shell\open\command").strip('"')
                for word in ("edge", "chrome", "brave", "opera", "firefox", "vivaldi"):
                    if word in name.lower() and os.path.exists(exe):
                        found[word] = exe
        return found

    def _default_browser(self):
        choice = self._read(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\Shell\Associations\UrlAssociations\https\UserChoice", "ProgId").lower()
        return next((b for b in self.browsers if b in choice), next(iter(self.browsers), ""))

    def window_browser(self):
        """The browser that draws the dashboard. Firefox cannot open a page as a plain window, so another one does it then."""
        order = [self.default, "edge", *self.browsers]
        return next((self.browsers[b] for b in order if b in self.browsers and b != "firefox"), None)

    # ---- turning words into things to open ---------------------------------
    def _browser(self, name):
        if name in BROWSER_WORDS:
            return self.default
        name = re.sub(r"^(microsoft|google|mozilla) | browser$", "", name)
        return name if name in self.browsers else None

    def _app(self, name):
        name = ALIASES.get(name, name)
        if name in self.apps:
            return self.apps[name]
        if len(name) >= 3:
            inside = [k for k in self.apps if re.search(rf"\b{re.escape(name)}\b", k)]
            if inside:
                return self.apps[min(inside, key=len)]
            near = difflib.get_close_matches(name, self.apps, 1, 0.84)
            if near:
                return self.apps[near[0]]
        return None

    def find(self, spoken, web_first=False):
        """Returns [(kind, shown name, target)], or None if there is no such thing."""
        address = web_address(spoken)
        if address:
            return [("web", re.sub(r"^https?://(www\.)?|/.*$", "", address), address)]
        name = re.sub(r"^(the|my|a|an) (?=\w)", "", plain(spoken))
        only_web = re.search(r" (website|site|web ?page|page|tab|tabs)$", name)
        name = re.sub(r" (app|application|program|website|site|web ?page|page|folder|tab|tabs)$", "", name)
        site = SITES.get(name)
        shown = SHOWN.get(name, name.title())
        if site and (web_first or only_web):
            return [("web", shown, "https://" + site)]
        if self._browser(name):
            return [("browser", self._browser(name).title(), self._browser(name))]
        folder = difflib.get_close_matches(name, FOLDERS, 1, 0.84)
        if folder:
            name = folder[0]
        if name in FOLDERS:
            return [("folder", name.title(), FOLDERS[name])]
        exact = ALIASES.get(name, name)
        app = self.apps.get(exact) or (None if site else self._app(name))
        if app:
            return [("app", *app)]
        if site:
            return [("web", shown, "https://" + site)]
        squeezed = name.replace(" ", "")             # last try: something that sounds much like a name he knows
        if len(squeezed) >= 6:
            known = {k.replace(" ", ""): k for k in (*self.apps, *SITES)}
            near = difflib.get_close_matches(squeezed, known, 1, 0.8)
            if near and known[near[0]] != name:
                return self.find(known[near[0]], web_first)
        return None

    def _run_together(self, phrase, web):
        """'youtube gmail spotify' said without pauses -> each one, if every word belongs to a known name."""
        words, plan = phrase.split(), []
        while words:
            for size in range(len(words), 0, -1):
                name = " ".join(words[:size])
                if name in SITES or name in ALIASES or name in self.apps or self._browser(name):
                    plan += self.find(name, web) or []
                    words = words[size:]
                    break
            else:
                return None
        return plan

    def _count(self, phrase):
        """'three youtube tabs' -> (3, 'youtube'); 'five new tabs' -> (5, '')"""
        words = "|".join(sorted(map(re.escape, NUMBERS), key=len, reverse=True))
        m = re.fullmatch(rf"(\d+|{words}) (?:(?:new|blank|empty|more) )*(?:(.+?) )?(?:tabs?|windows?)(?: (?:of|for|with) (.+))?", phrase)
        if not m:
            m = re.fullmatch(r"()new tab()()", phrase)
            return (1, "") if m else None
        number = int(m[1]) if m[1].isdigit() else NUMBERS[m[1]]
        return min(number, MAX_AT_ONCE), m[2] or m[3] or ""

    def understand(self, sentence):
        """Handles plain 'open this, that and the other' instantly. Returns None if Claude should work it out."""
        text = tidy(sentence).lower()

        m = (re.fullmatch(r"(?:search|look up|look) (?:on )?(\w+) for (.+)", text) or
             re.fullmatch(r"(google|youtube) (.+)", text))
        site, words = (m[1], m[2]) if m else (None, None)
        if not m:
            m = re.fullmatch(r"(?:search(?: for)?|look up) (.+) on (\w+)", text)
            site, words = (m[2], m[1]) if m else (None, None)
        if site in SEARCH:
            return [("web", f"{SHOWN.get(site, site.title())} results for {words}", SEARCH[site] + quote_plus(words))]

        m = re.fullmatch(rf"{VERB} (.+)", text)
        if not m:
            return None
        rest, browser = m[1], None
        whole = self.find(rest)
        if whole and " and " in rest:
            return whole
        # "youtube and gmail in brave" or "brave with youtube and gmail"
        m = re.fullmatch(r"(.+?) (?:in|on|using) (?:the |my )?([\w ]+)", rest)
        if m and self._browser(m[2]):
            rest, browser = m[1], self._browser(m[2])
        else:
            m = re.fullmatch(r"(?:the |my )?([\w ]+?) (?:with|and (?:open|go to)|to) (.+)", rest)
            if m and self._browser(m[1]):
                rest, browser = m[2], self._browser(m[1])
        rest = re.sub(r" (?:in|on|as) (?:(?:new|different|separate|multiple|\w+) )?tabs?$", "", rest)

        plan = [("browser", browser, browser)] if browser else []
        for part in re.split(r"\s*,\s*(?:and\s+|then\s+)?|\s+(?:and|then|plus|also|and then|and also)\s+", rest):
            part = re.sub(rf"^(?:{VERB}|also|then|and) ", "", part.strip())
            if not part:
                continue
            count = self._count(part)
            if count and not count[1]:
                plan += [("web", "new tab", "about:blank")] * count[0]
                continue
            web = bool(browser or count)
            found = self.find(count[1] if count else part, web) or (None if count else self._run_together(part, web))
            if not found:                            # "YouTube in Gmail" is usually a misheard "and"
                return self.understand(sentence.replace(" in ", " and ", 1)) if " in " in part and " and " not in sentence else None
            plan += found * (count[0] if count else 1)
        return plan[:MAX_AT_ONCE] or None

    # ---- opening -----------------------------------------------------------
    def open(self, plan):
        """Opens everything in the plan. All web pages go to one browser window as separate tabs."""
        plan = [("web", name, t) if kind == "app" and t.startswith("http") else (kind, name, t) for kind, name, t in plan]
        browser = next((t for kind, _, t in plan if kind == "browser"), None)
        pages = [t for kind, _, t in plan if kind == "web"]
        if pages:
            exe = self.browsers.get(browser or self.default)
            if exe:
                self._start([exe, *pages])
            else:
                for page in pages:
                    os.startfile(page)
        for i, (kind, _, target) in enumerate(plan):
            if kind == "browser" and not (pages and target == browser):
                self._start([self.browsers[target]])
            elif kind == "app" and "://" in target:      # Steam games and web shortcuts
                os.startfile(target)
            elif kind == "app":
                os.startfile("shell:AppsFolder\\" + target)
            elif kind == "folder":
                os.startfile(target)

    @staticmethod
    def _start(command):
        subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)

    @staticmethod
    def describe(plan):
        """'YouTube, Gmail and 3 new tabs'"""
        names = [name for kind, name, _ in plan if not (kind == "browser" and any(k == "web" for k, *_ in plan))]
        parts = [f"{names.count(n)} {n}{'s' if n == 'new tab' else ' tabs'}" if names.count(n) > 1 else ("a new tab" if n == "new tab" else n)
                 for n in dict.fromkeys(names)]
        return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]
