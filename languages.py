"""Hindi, Malayalam, Tamil, Telugu, Kannada, Gujarati and Marathi: hearing them, simple commands in them, and short replies."""
import json, re
from pathlib import Path

import numpy as np

NAMES = {"en": "English", "hi": "Hindi", "ml": "Malayalam", "ta": "Tamil", "te": "Telugu", "kn": "Kannada", "gu": "Gujarati", "mr": "Marathi"}
SCRIPTS = {"hi": (0x900, 0x97F), "gu": (0xA80, 0xAFF), "ta": (0xB80, 0xBFF), "te": (0xC00, 0xC7F), "kn": (0xC80, 0xCFF), "ml": (0xD00, 0xD7F)}

# What he says himself, without asking Claude
SAY = {
    "opening": {"hi": "ठीक है, खोल रहा हूँ।", "ml": "ശരി, തുറക്കുന്നു.", "ta": "சரி, திறக்கிறேன்.", "te": "సరే, తెరుస్తున్నాను.",
                "kn": "ಸರಿ, ತೆರೆಯುತ್ತಿದ್ದೇನೆ.", "gu": "ઠીક છે, ખોલું છું.", "mr": "ठीक आहे, उघडत आहे."},
    "closed": {"hi": "बंद कर दिया।", "ml": "അടച്ചു.", "ta": "மூடிவிட்டேன்.", "te": "మూసేశాను.", "kn": "ಮುಚ್ಚಿದ್ದೇನೆ.", "gu": "બંધ કર્યું.", "mr": "बंद केले."},
    "bye": {"hi": "फिर मिलेंगे।", "ml": "വീണ്ടും കാണാം.", "ta": "மீண்டும் சந்திப்போம்.", "te": "మళ్ళీ కలుద్దాం.", "kn": "ಮತ್ತೆ ಸಿಗೋಣ.", "gu": "ફરી મળીશું.", "mr": "पुन्हा भेटू."},
    "left": {"hi": "ठीक है, रहने देता हूँ।", "ml": "ശരി, ഞാൻ അത് ചെയ്യുന്നില്ല.", "ta": "சரி, அதைச் செய்யவில்லை.", "te": "సరే, అది చేయడం లేదు.",
             "kn": "ಸರಿ, ಅದನ್ನು ಮಾಡುವುದಿಲ್ಲ.", "gu": "ઠીક છે, હું તે નથી કરતો.", "mr": "ठीक आहे, मी ते करत नाही."},
    "sorry": {"hi": "माफ़ कीजिए, यह नहीं हो पाया।", "ml": "ക്ഷമിക്കണം, അതു ചെയ്യാൻ കഴിഞ്ഞില്ല.", "ta": "மன்னிக்கவும், அதைச் செய்ய முடியவில்லை.",
              "te": "క్షమించండి, అది చేయలేకపోయాను.", "kn": "ಕ್ಷಮಿಸಿ, ಅದನ್ನು ಮಾಡಲು ಆಗಲಿಲ್ಲ.", "gu": "માફ કરશો, તે થઈ શક્યું નહીં.", "mr": "माफ करा, ते होऊ शकले नाही."},
    "sure": {"hi": "क्या मैं यह करूँ? स्क्रीन पर देखिए।", "ml": "ഞാൻ ഇതു ചെയ്യട്ടെ? സ്ക്രീനിൽ നോക്കൂ.", "ta": "இதைச் செய்யட்டுமா? திரையைப் பாருங்கள்.",
             "te": "ఇది చేయమంటారా? తెర మీద చూడండి.", "kn": "ಇದನ್ನು ಮಾಡಲೇ? ಪರದೆಯನ್ನು ನೋಡಿ.", "gu": "શું હું આ કરું? સ્ક્રીન પર જુઓ.", "mr": "मी हे करू का? पडद्यावर पाहा."},
}
YES = {"hi": "हाँ हां हा जी ठीक करो कीजिए बिल्कुल", "ml": "അതെ ശരി ചെയ്യൂ ചെയ്തോ വേണം ഉവ്വ് ആയിക്കോട്ടെ", "ta": "ஆம் ஆமா ஆமாம் சரி செய் செய்யுங்கள்", "te": "అవును ఔను సరే చెయ్యి చేయండి",
       "kn": "ಹೌದು ಸರಿ ಮಾಡಿ ಮಾಡು", "gu": "હા ઠીક કરો ભલે", "mr": "हो होय ठीक कर करा चालेल"}
NO = {"hi": "नहीं नही मत ना रुको", "ml": "വേണ്ട േണ്ട അല്ല ഇല്ല രുത്", "ta": "வேண்டாம் வேணாம் இல்லை யாதே", "te": "వద్దు ొద్దు కాదు లేదు", "kn": "ಬೇಡ ಇಲ್ಲ", "gu": "ના નહીં નહિ નથી", "mr": "नको नाही नका"}

OPEN = {"hi": "खोलो खोल खोलिए खोलिये खोलें खोलना खोलदो ओपन", "ml": "തുറക്കൂ തുറക്കു തുറക്കുക തുറക്ക് തുറക്കണം തുറക്കാമോ തുറക്കുമോ തുറന്നേ തുറന്ന് ഓപ്പൺ ഓപ്പൻ ഓപ്പണാക്കൂ",
        "ta": "திற திறக்கவும் திறங்கள் திறந்து திறக்க திறங்க ஓபன் ஓப்பன்", "te": "తెరువు తెరు తేరు తెరవండి తెరవు తెరిచి తెరవాలి ఓపెన్", "kn": "ತೆರೆ ತೆರೆಯಿರಿ ತೆರೆಯಿ ತೆಗೆ ಓಪನ್",
        "gu": "ખોલો ખોલ ખોલી ખોલજો ઓપન", "mr": "उघड उघडा उघडून खोल खोला ओपन"}
CLOSE = {"hi": "बंद बन्द क्लोज", "ml": "അടയ്ക്കൂ അടക്കൂ അടയ്ക്കുക അടയ്ക്ക് അടക്ക് അടച്ചേ അടയ്ക്കണം ക്ലോസ്", "ta": "மூடு மூடவும் மூடுங்கள் மூடுங்க க்ளோஸ் க்ளோஸ்",
         "te": "మూసివేయి మూసివ మూసి మూసివేయండి మూసేయి మూసెయ్ మూసేయండి క్లోజ్", "kn": "ಮುಚ್ಚು ಮುಚ್ಚಿ ಮುಚ್ಚಿರಿ ಕ್ಲೋಸ್", "gu": "બંધ ક્લોઝ", "mr": "बंद क्लोज"}
FILLER = {"hi": "और एवं को ज़रा जरा प्लीज प्लीज़ कृपया करो कर करें कीजिए दो दे दीजिए दीजिये मेरे लिए भी", "ml": "ഉം ഒന്ന് ഒന്നു ചെയ്യൂ ചെയ്യു ചെയ്യ് ചെയ്യുക ആക്കൂ പിന്നെ ദയവായി പ്ലീസ് എനിക്ക് തരൂ തരാമോ",
          "ta": "மற்றும் செய் செய்யுங்கள் செய்யவும் பண்ணு பண்ணுங்க தயவுசெய்து ப்ளீஸ் ஐ விடு", "te": "మరియు చెయ్ చెయ్యి చేయి చేయండి చెయ్యండి దయచేసి ప్లీజ్ ని ను కొంచెం",
          "kn": "ಮತ್ತು ಮಾಡಿ ಮಾಡು ದಯವಿಟ್ಟು ಪ್ಲೀಸ್ ಅನ್ನು ಸ್ವಲ್ಪ", "gu": "અને કરો કર કરી દો ને કૃપા કરીને પ્લીઝ જરા આપો", "mr": "आणि कर करा ला कृपया प्लीज जरा दे द्या"}
HEY = set("हे हाय है ഹേ ഹായ് ஹே ஹாய் హే హాయ్ ಹೇ ಹಾಯ್ હે હાય अरे ഏയ് എടാ".split())

# Popular apps and sites as they sound; one spelling covers every script (see sound_of)
KNOWN = {"यूट्यूब": "youtube", "जीमेल": "gmail", "व्हाट्सएप": "whatsapp", "इंस्टाग्राम": "instagram", "फेसबुक": "facebook", "टेलीग्राम": "telegram",
         "स्पॉटिफाई": "spotify", "नेटफ्लिक्स": "netflix", "कैलकुलेटर": "calculator", "नोटपैड": "notepad", "सेटिंग्स": "settings", "कैमरा": "camera",
         "ब्राउज़र": "browser", "क्रोम": "chrome", "फ़ोटोज़": "photos", "एक्सेल": "excel", "पावरपॉइंट": "powerpoint", "डाउनलोड्स": "downloads",
         "डाउनलोड": "downloads", "अमेज़न": "amazon", "फ्लिपकार्ट": "flipkart", "विकिपीडिया": "wikipedia", "चैटजीपीटी": "chatgpt", "रेडिट": "reddit",
         "गूगल मैप्स": "google maps", "हॉटस्टार": "hotstar.com", "फाइल एक्सप्लोरर": "file explorer", "डिस्कॉर्ड": "discord", "ट्विटर": "twitter", "लिंक्डइन": "linkedin"}
HINDI = set("और है हैं हूँ हूं था थी थे में मैं मेरा मेरी मेरे मुझे तुम आप को का की के से क्या कैसा कैसे कैसी कौन कहाँ कहां खोलो खोल खोलिए करो कीजिए दो बताओ बताइए नहीं यह ये वह अभी कितना कितने".split())
MARATHI = set("आणि आहे आहेत आहेस होता होती मध्ये मी माझा माझी माझे मला तू तुम्ही ला चा ची चे काय कसा कसे कशी कोण कुठे उघडा उघड करा द्या सांग सांगा नाही हा ही हे ते आता किती".split())
GOOGLE = set("गूगल ഗൂഗിൾ ഗൂഗ്ൾ கூகுள் గూగుల్ ಗೂಗಲ್ ಗೂಗಲ್‌ ગૂગલ ગુગલ".split())
FAMILIES = {c: k for k, group in {"k": "कखगघ", "c": "चछजझशषस", "t": "टठडढतथदध", "n": "ङञणनऩंँ", "m": "म", "p": "पफबभ", "y": "य", "r": "रऱ", "l": "लळऴ", "v": "व"}.items() for c in group}


def words_of(text):
    return re.sub(r"[^\w\s\u0900-\u0d7f]|[\u200b-\u200d]", " ", re.sub(r"[\u200c\u200d]", "", text)).split()


def sound_of(word):
    """The consonants of a word in rough groups, the same for every Indian script: 'യൂട്യൂബ്' and 'यूट्यूब' both give 'ytp'."""
    word = word.replace("ന്റ", "ന്ട").replace("റ്റ", "ട്ട")
    for chillu, full in zip("ൺൻർൽൾൿ", "ണനരലളക"):
        word = word.replace(chillu, full)
    if word[-1:] in ("ം", "ం", "ಂ"):                 # at the end of a word this sign is an m
        word = word[:-1] + "म"
    out = ""
    for c in word:
        code = ord(c)
        for low, high in SCRIPTS.values():
            if low <= code <= high:
                c = chr(code - low + 0x900)
        family = FAMILIES.get(c, "")
        if family and not (family == "y" and out) and family != out[-1:]:
            out += family
    return out


SOUNDS = {sound_of(k.replace(" ", "")): v for k, v in KNOWN.items() if len(sound_of(k)) > 2}
JARVIS = {sound_of(x) for x in ("जार्विस", "जारविस", "चार्विस", "जार्वीस")} | {"crvc", "crpc"}


def drop_name(text, named=False):
    """Removes a leading 'hey Jarvis' written in an Indian script. named means the wake word detector heard it too,
    so rougher spellings count."""
    words = text.split()
    if named:
        ends = [i + size for i in range(3) for size in (1, 2)     # he may be written as one word or split in two
                if len(words) >= i + size and re.fullmatch(r"c[rl]?[vp]+c", sound_of("".join(words[i:i + size])))]
        words = words[min(ends):] if ends else words
    while words and (words[0] in HEY and len(words) > 1 and sound_of(words[1]) in JARVIS or sound_of(words[0]) in JARVIS):
        words = words[1:]
    return " ".join(words)


def settle(language, text, allowed):
    """Hindi and Marathi share a script and many sounds, so everyday little words decide between them."""
    words = set(words_of(text))
    if language in ("hi", "mr") and "hi" in allowed and "mr" in allowed:
        hindi, marathi = len(words & HINDI), len(words & MARATHI)
        if hindi != marathi:
            return "hi" if hindi > marathi else "mr"
    return language


def language_of(text, current):
    """Which voice a sentence needs, judged by its script. Hindi and Marathi share one, so the conversation decides."""
    counts = {k: sum(low <= ord(c) <= high for c in text) for k, (low, high) in SCRIPTS.items()}
    best = max(counts, key=counts.get)
    if not counts[best]:
        return "en"
    return current if best == "hi" and current == "mr" else best


def understand(text, language):
    """'യൂട്യൂബ് തുറക്കൂ' -> ('open', ['youtube']). None means Claude should work it out."""
    words = words_of(drop_name(text))
    if language not in OPEN or len(words) < 2 or any(no in w for w in words for no in NO[language].split()):
        return None
    opens, closes, filler = (set(words_of(group[language])) for group in (OPEN, CLOSE, FILLER))
    action = "open" if any(x in opens for x in words) else "close" if any(x in closes for x in words) else None
    if not action:
        return None
    rest, names = [x for x in words if x not in opens and x not in closes and x not in filler], []
    while rest:
        for size in (3, 2, 1):
            piece = rest[:size]
            if len(piece) < size:
                continue
            sound = sound_of("".join(piece))
            name = "google" if size == 1 and piece[0] in GOOGLE else SOUNDS.get(sound)
            if not name and len(sound) > 3 and sound[-1] in "ntm":         # an ending such as "-ഉം" or "-ని"
                name = SOUNDS.get(sound[:-1])
            if name:
                names.append(name)
                rest = rest[size:]
                break
        else:
            return None
    return (action, names) if names else None


def agrees(text, language):
    """True for a clear yes in that language."""
    words = words_of(text)
    if language not in YES or any(no in w for w in words for no in NO[language].split()):
        return False
    return any(w in YES[language].split() for w in words)


def log_softmax(x):
    x = x - x.max(-1, keepdims=True)
    return x - np.log(np.exp(x).sum(-1, keepdims=True))


class IndianEars:
    """AI4Bharat's IndicConformer: one pass through the sound, then the best-fitting language is chosen."""

    def __init__(self, folder, model, allowed):
        import onnx_asr
        spectrum = Path(onnx_asr.__file__).parent / "preprocessors" / "data" / "nemo80.onnx"
        self.languages = [x for x in NAMES if x != "en" and x in allowed]
        self.spectrum, self.encoder, self.letters = model(spectrum), model(folder / "encoder.onnx", 6), model(folder / "ctc_decoder.onnx", 2)
        vocab = json.loads((folder / "vocab.json").read_text(encoding="utf-8"))
        masks = json.loads((folder / "language_masks.json").read_text(encoding="utf-8"))
        self.vocab = {x: vocab[x] for x in self.languages}
        self.columns = {x: np.where(np.array(masks[x], bool))[0] for x in self.languages}

    def hear(self, sound):
        """Returns {language: (how well it fits, words)}. The weights were worked out from real recordings."""
        sound = sound.astype(np.float32)
        sound = sound / max(1.0, float(abs(sound).max())) * 0.5
        shape, length = self.spectrum.run(None, {"waveforms": sound[None], "waveforms_lens": np.array([len(sound)])})
        inner = self.encoder.run(["outputs"], {"audio_signal": shape, "length": length})[0]
        scores = self.letters.run(["logprobs"], {"encoder_output": inner})[0][0]
        overall, found = log_softmax(scores), {}
        for language, columns in self.columns.items():
            guess = log_softmax(scores[:, columns])
            path = guess.argmax(-1)
            letters = path != 256                    # 256 means "nothing here"
            if not letters.any():
                continue
            share = np.log(np.exp(overall[:, columns[:256]]).sum(-1) + 1e-9)[letters].mean()
            keep = np.r_[True, path[1:] != path[:-1]] & letters
            words = "".join(self.vocab[language][i] for i in path[keep]).replace("▁", " ").strip()
            found[language] = 11.7 * float(guess.max(-1).mean()) + 2.5 * max(float(share), -6.0), words
        return found


def english_fit(everywhere, letters, density):
    """The same kind of score for the English model, so the two can be compared."""
    return 9.2 * max(everywhere, -3) + 12.6 * max(letters, -3) + 8.75 * density - 7.7
