"""Sets Jarvis up on your laptop. Double-click this file, or run:  py setup.py"""
import hashlib, json, os, platform, shutil, subprocess, sys, tarfile, threading, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODELS = HERE / "models"
PIPER = "https://huggingface.co/rhasspy/piper-voices/resolve/6992629d6fdfcf57cbf19cae34e747a532a390f6/"
INDIC = "https://huggingface.co/yashwork-byte/indic-conformer-600m-int8-onnx/resolve/9c590ef62f537c30de47df62e525539938549f13/assets/"
WHISPER = "https://huggingface.co/onnx-community/whisper-small.en/resolve/482fb8ba081b6e906f92efe103622316b2a0cc69/"
WAKE = "https://github.com/dscripka/openWakeWord/releases/download/v0.5.1/"
PARAKEET = "sherpa-onnx-nemo-parakeet_tdt_ctc_110m-en-36000-int8"
LANGUAGES = {"hi": "Hindi", "ml": "Malayalam", "ta": "Tamil", "te": "Telugu", "kn": "Kannada", "gu": "Gujarati", "mr": "Marathi"}
BROWSERS = ("brave", "chrome", "edge", "firefox", "opera", "vivaldi")

# (where it goes, where it comes from, size in bytes, fingerprint). A file with the wrong fingerprint is never used.
BASE = [
    ("wake/embedding_model.onnx", WAKE + "embedding_model.onnx", 1326578, "70d164290c1d095d1d4ee149bc5e00543250a7316b59f31d056cff7bd3075c1f"),
    ("wake/hey_jarvis_v0.1.onnx", WAKE + "hey_jarvis_v0.1.onnx", 1271370, "94a13cfe60075b132f6a472e7e462e8123ee70861bc3fb58434a73712ee0d2cb"),
    ("wake/melspectrogram.onnx", WAKE + "melspectrogram.onnx", 1087958, "ba2b0e0f8b7b875369a2c89cb13360ff53bac436f2895cced9f479fa65eb176f"),
    ("wake/silero_vad.onnx", WAKE + "silero_vad.onnx", 1807522, "a35ebf52fd3ce5f1469b2a36158dba761bc47b973ea3382b3186ca15b1f5af28"),
    ("parakeet.tar.bz2", f"https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/{PARAKEET}.tar.bz2", 104337827, "17f945007b52ccd8b7200ffc7c5652e9e8e961dfdf479cefcabd06cf5703630b"),
    ("speech-careful/added_tokens.json", WHISPER + "added_tokens.json", 34604, "560be47bea388757f8d4cc185c5d82067426cbb6361e38016dd90ddc01ab203a"),
    ("speech-careful/config.json", WHISPER + "config.json", 2203, "8825c4174cb86f94d9fa67614942f8aa17bfbbdf2fae5426d4adfd0bc5893c43"),
    ("speech-careful/generation_config.json", WHISPER + "generation_config.json", 1956, "5490747ca976d6b3765280a0697d66489020c2afa6e754244d9cd093e1639331"),
    ("speech-careful/vocab.json", WHISPER + "vocab.json", 999186, "f6bd25a65e4e63ca31360e9fb11c7e4f9a391a78385d640acd814092dd6eee4f"),
    ("speech-careful/onnx/encoder_model_int8.onnx", WHISPER + "onnx/encoder_model_int8.onnx", 92326127, "0a143c26b5aa5f549bef89a9363a56a5610a00985afe1e56443a71852bd642d4"),
    ("speech-careful/onnx/decoder_model_merged_int8.onnx", WHISPER + "onnx/decoder_model_merged_int8.onnx", 156750076, "29132c41903c252d0f2b9e59ee1e7d75f7d0b64d37f3e36d1ecc4a1a1af62953"),
    ("voice/en.onnx", PIPER + "en/en_GB/northern_english_male/medium/en_GB-northern_english_male-medium.onnx", 63221984, "41199d55776c142c151e018cf77bea80ca5f01b7b834f81cd781df5b751bf2fb"),
    ("voice/en.onnx.json", PIPER + "en/en_GB/northern_english_male/medium/en_GB-northern_english_male-medium.onnx.json", 6267, "0159d481609238e47e31114496d004b86d7b49d1f95a81adfb6e5ff758d99013"),
]
INDIAN = [
    ("indic/encoder.onnx", INDIC + "encoder.onnx", 652623111, "2c6804fa6bc7c8b7326f0aefa78fd26699412032d882a898542f95a51b52dfa0"),
    ("indic/ctc_decoder.onnx", INDIC + "ctc_decoder.onnx", 23095918, "9b79abea81daf271e77fcc0e24c9fb76f79e50323d771e1bb6049c972c18f6ea"),
    ("indic/Constant_1970_attr__value", INDIC + "Constant_1970_attr__value", 36503552, "b4c3ea59eaadb8952605be45b1b92a7f547c423640ff7ab5a9682bc03c1d1d46"),
    ("indic/language_masks.json", INDIC + "language_masks.json", 862011, "de02a9384ef897b7f97cd416d7f27238e0cb9bf252c56e4a34db562eccf75a63"),
    ("indic/vocab.json", INDIC + "vocab.json", 96743, "eda380b3ba4507cb0850b6d0666298babe07eaf3f299b2d08f91db4b491a59bf"),
]
VOICES = {  # language: (voice, size, fingerprint, size of its details file, fingerprint)
    "hi": ("hi/hi_IN/pratham/medium/hi_IN-pratham-medium", 63516050, "169964b0871667f6793416d4b35e97357a68ba1ad01df8580c28048989ee7693", 4970, "b68edd2cd7950dd436314013b7cd12e9699e5a3f6fe5af5af94294cf6aa7b9fd"),
    "ml": ("ml/ml_IN/arjun/medium/ml_IN-arjun-medium", 63221984, "c8757f68de367318b550f9aaf792fda42c38fb818e6969ca6698d7e6fe6f783e", 6243, "c75f0ad795462f6ac30a4461b46e0dce355794a329b19735ea57f270ef556a4b"),
    "ta": ("ta/ta_IN/google/medium/ta_IN-google-medium", 76831667, "1a2c7e0e2aa79dc5992dd4c09a49e780d6604faa71b9e2219d0ea863c760f523", 7036, "f6eea46edf7d9b055b4630baa0f6b1ad86c09d858a981815780c61f906404846"),
    "te": ("te/te_IN/venkatesh/medium/te_IN-venkatesh-medium", 63516050, "dfaa5b7833cd48d946f3fe18c9c934aaa4e8590aac6922fddf34783a694c3c87", 4973, "59bad556763d1f24b3434201d7bdee275bb1a70db3e1c65d38e6c3d39b224343"),
    "kn": ("kn/kn_IN/google/medium/kn_IN-google-medium", 76841907, "f64afb21c0545537f03606f86ea9870235184da53947b4f7c3d4286fb5a9a7b3", 7148, "f9f94a32811703e658f19fa0d7cfa3a11301be6d145922fcecc0427b38bfc7b4"),
    "gu": ("gu/gu_IN/google/medium/gu_IN-google-medium", 76821427, "3286099de6e8850145f4a0fc8e4b294b7f3120af77e756e4fa71b4329bbb04d7", 7060, "056138f67848530afde5aa781c5a8df655574a1d86710b380cfe62f81ebd3de2"),
    "mr": ("mr/mr_IN/google/medium/mr_IN-google-medium", 76768179, "c6a6e32a2e0791e0651a2df6758c46d06f1edf7c7041a0c2671657836343ccf0", 6467, "69f67397abae6715d0f44366437817d7cbf8b3d72fe293be07d712f5979b05cc"),
}


def files_for(languages):
    wanted = list(BASE)
    chosen = [x for x in languages if x in VOICES]
    if chosen:
        wanted += INDIAN
    for x in chosen:
        name, size, mark, small, small_mark = VOICES[x]
        wanted += [(f"voices/{x}.onnx", PIPER + name + ".onnx", size, mark), (f"voices/{x}.onnx.json", PIPER + name + ".onnx.json", small, small_mark)]
    return wanted


def fingerprint(path):
    with open(path, "rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def ready(item):
    place, _, size, mark = item
    if place == "parakeet.tar.bz2" and all((MODELS / "speech" / x).exists() for x in ("model.int8.onnx", "vocab.txt")):
        return True
    path = MODELS / place
    return path.exists() and path.stat().st_size == size and fingerprint(path) == mark


class Progress:
    def __init__(self, total):
        self.total, self.done, self.lock, self.shown = total, 0, threading.Lock(), 0

    def add(self, amount):
        with self.lock:
            self.done += amount
            if time.time() - self.shown > 0.5 or self.done >= self.total:
                self.shown = time.time()
                print(f"\r   {self.done / 1e6:,.0f} of {self.total / 1e6:,.0f} MB ", end="", flush=True)


def fetch(item, progress):
    """Downloads one file, carrying on where it stopped if the connection drops."""
    place, address, size, mark = item
    path = MODELS / place
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    have = part.stat().st_size if part.exists() else 0
    progress.add(have)
    for attempt in range(12):
        try:
            if have < size:
                request = urllib.request.Request(address, headers={"User-Agent": "jarvis-setup", **({"Range": f"bytes={have}-"} if have else {})})
                with urllib.request.urlopen(request, timeout=60) as answer, open(part, "ab" if answer.status == 206 else "wb") as file:
                    if answer.status != 206:
                        progress.add(-have)
                        have = 0
                    while piece := answer.read(1 << 18):
                        file.write(piece)
                        have += len(piece)
                        progress.add(len(piece))
            if have == size and fingerprint(part) == mark:
                part.replace(path)
                return
            if have >= size:                         # damaged, so start this file again
                part.unlink()
                progress.add(-have)
                have = 0
        except (OSError, urllib.error.URLError):
            time.sleep(min(20, 2 + attempt * 2))
    raise RuntimeError(f"Could not download {place}. Check the internet and run setup again; it carries on where it stopped.")


def unpack():
    """Takes the two needed files out of the English speech model's archive."""
    archive, speech = MODELS / "parakeet.tar.bz2", MODELS / "speech"
    if not archive.exists():
        return
    speech.mkdir(exist_ok=True)
    names = {"tokens.txt": "vocab.txt", "model.int8.onnx": "model.int8.onnx"}
    with tarfile.open(archive) as tar:
        for member in tar:
            outside = names.pop(member.name.split("/")[-1], None)
            if outside:
                with tar.extractfile(member) as source, open(speech / (outside + ".part"), "wb") as target:
                    shutil.copyfileobj(source, target)
                (speech / (outside + ".part")).replace(speech / outside)
    if names:
        raise RuntimeError("The English speech file is not what was expected, so setup can't go on.")
    archive.unlink()


def ask(question, normal):
    return input(f"{question} [{normal}]: ").strip() or normal


def choose():
    print("\nPress Enter to accept the answer in [brackets].\n")
    name = ask("What should Jarvis call you?", "boss")[:40]
    browser = ask(f"Which browser should he use? ({', '.join(BROWSERS)}, or default)", "default").lower()
    if browser not in BROWSERS:
        browser = ""
    print("\nEnglish is always included. Which others do you speak?")
    print("  " + ", ".join(f"{code} = {name}" for code, name in LANGUAGES.items()))
    print("  Pick only the ones you use: he mixes them up less, and the download is smaller.")
    answer = ask("Type the codes, or all, or none", "all").lower()
    codes = list(LANGUAGES) if answer == "all" else [x for x in answer.replace(",", " ").split() if x in LANGUAGES]
    print("  You chose: English" + "".join(f", {LANGUAGES[x]}" for x in codes))
    return {"name": name, "browser": browser, "model": "sonnet", "languages": ["en", *codes]}


def shortcut(place):
    """Makes the Jarvis shortcut in this folder and on the desktop."""
    script = ("$p=$env:JARVIS_AT; foreach($to in @($p,[Environment]::GetFolderPath('Desktop'))){"
              "$s=(New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $to 'Jarvis.lnk'));"
              "$s.TargetPath=Join-Path $p '.venv\\Scripts\\pythonw.exe'; $s.Arguments='\"'+(Join-Path $p 'jarvis.py')+'\"';"
              "$s.WorkingDirectory=$p; $s.IconLocation=(Join-Path $p 'jarvis.ico')+',0'; $s.Description='Your voice assistant'; $s.Save()}")
    subprocess.run(["powershell", "-NoProfile", "-Command", script], check=True, env={**os.environ, "JARVIS_AT": str(place)})


def main():
    print("Setting up Jarvis\n=================")
    if os.name != "nt" or platform.machine().upper() != "AMD64":
        raise RuntimeError("Jarvis needs a normal (Intel or AMD) Windows 10 or 11 laptop.")
    if sys.version_info[:2] != (3, 14):
        raise RuntimeError(f"Jarvis needs Python 3.14, and this is {platform.python_version()}. Get 3.14 from python.org, then run setup again.")
    if not str(HERE).isascii():
        raise RuntimeError("Please move this folder somewhere with only English letters in its path, such as C:\\Jarvis, and run setup again.")
    settings = HERE / "settings.json"
    if settings.exists() and ask("Keep the choices you made last time? (yes/no)", "yes").lower().startswith("y"):
        chosen = json.loads(settings.read_text(encoding="utf-8-sig"))
    else:
        chosen = choose()
        settings.write_text(json.dumps(chosen, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\nChecking what is already here...")
    needed = [x for x in files_for(chosen["languages"]) if not ready(x)]
    total = sum(x[2] for x in needed)
    print(f"This downloads about {total / 1e6 + 90:,.0f} MB of free speech files and Python packages from huggingface.co, github.com and pypi.org.")
    if not ask("Go ahead? (yes/no)", "yes").lower().startswith("y"):
        return print("Nothing was downloaded.")
    if shutil.disk_usage(HERE).free < total + 2e9:
        raise RuntimeError("There isn't enough free disk space. Free up a few gigabytes first.")

    print("\n1. Python packages (this can take a few minutes)")
    python = HERE / ".venv" / "Scripts" / "python.exe"
    if not python.exists():
        subprocess.run([sys.executable, "-m", "venv", str(HERE / ".venv")], check=True)
    subprocess.run([str(python), "-m", "pip", "install", "--disable-pip-version-check", "--only-binary", ":all:", "-q", "-r", str(HERE / "requirements.txt")], check=True)

    print("2. Speech files")
    if needed:
        progress = Progress(total)
        with ThreadPoolExecutor(4) as pool:
            for job in [pool.submit(fetch, item, progress) for item in needed]:
                job.result()
        print()
    unpack()
    print("3. Shortcut")
    shortcut(HERE)
    print("\nJarvis is ready. Double-click the Jarvis shortcut on your desktop and say \"hey Jarvis\".")
    if not (Path.home() / ".local" / "bin" / "claude.exe").exists() and not shutil.which("claude"):
        print("\nOne thing is missing: his brain. Install Claude Code from https://claude.com/claude-code first.")
    print("The first time, he asks you to sign in with your own Claude account. It needs a paid plan.")


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, OSError, subprocess.CalledProcessError, KeyboardInterrupt) as problem:
        print("\n\nSetup stopped:", problem or "you cancelled it.")
    input("\nPress Enter to close this window.")
