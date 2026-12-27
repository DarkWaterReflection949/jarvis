JARVIS
A voice assistant for Windows. Say "hey Jarvis", then talk to him in English, Hindi, Malayalam,
Tamil, Telugu, Kannada, Gujarati or Marathi. He answers in the same language.

WHAT YOU NEED
  * A Windows 10 or 11 laptop (Intel or AMD), a microphone, and 8 GB of memory or more.
    16 GB is better if you use the Indian languages.
  * About 3 GB of free space.
  * Brave, Chrome or Edge. He can use Firefox too, but reads its pages less well.
  * Your own Claude account with a paid plan. That is his brain. Don't share your sign-in with anyone.

SETTING HIM UP (once)
  1. Extract the zip first. Put the folder somewhere simple, such as C:\Jarvis.
  2. Install Python 3.14 (64-bit) from https://www.python.org/downloads/
  3. Install Claude Code from https://claude.com/claude-code
  4. Double-click setup.py and answer the questions. If it opens in an editor instead, open a terminal
     in this folder and type:   py setup.py
  5. Double-click Jarvis on your desktop. The first time, he asks you to sign in to Claude.
  To keep him on the taskbar, start him, right-click his icon there and choose "Pin to taskbar".

THINGS TO SAY
  "Hey Jarvis..."
    open YouTube and Gmail             close this tab
    type good morning                  click Send
    what's the weather tomorrow?       goodbye
    യൂട്യൂബ് തുറക്കൂ                        यूट्यूब खोलो
    யூடியூப் திற                         యూట్యూబ్ తెరువు
    ಯೂಟ್ಯೂಬ್ ತೆರೆಯಿರಿ                      યુટ્યુબ ખોલો
    यूट्यूब उघडा
  His name is always "hey Jarvis", whichever language comes after it.

GOOD TO KNOW
  * He listens only while his window is open. Close it and he stops completely.
  * Your voice stays on your laptop. The words you say to him, and the text of any window he is asked
    to work in, go to Claude through your own account.
  * He can open, close, click and type on your laptop. He asks before risky clicks such as Send or
    Delete, but keep an eye on him.
  * He makes mistakes, mostly with noise, very short phrases, or languages mixed in one sentence.
  * To change your name, browser or languages, run setup.py again and answer "no" to keeping your
    last choices.
  * To remove him, delete this folder and the desktop shortcut.

PASSING HIM ON
  Share the original zip, not your own set-up folder. Share him for free only: some of the speech
  files below may not be used commercially.

CREDITS
  Setup downloads these from their makers' pages.
  Claude, by Anthropic                          your own plan's terms
  IndicConformer, by AI4Bharat                  MIT (smaller copy by yashwork-byte)
  Parakeet, by NVIDIA                           CC BY 4.0 (converted by sherpa-onnx)
  Whisper, by OpenAI                            MIT (converted by onnx-community)
  "Hey Jarvis" detector, by openWakeWord        CC BY-NC-SA 4.0 (non-commercial)
  Silero voice detector                         MIT
  Piper voices, by the Piper project:
    English, Tamil, Kannada, Gujarati, Marathi  CC BY-SA 4.0 (OpenSLR recordings)
    Telugu                                      CC BY 4.0 (AI4Bharat)
    Hindi                                       CC BY-NC-SA 4.0 (non-commercial)
    Malayalam                                   see the voice's own page; terms not stated clearly
