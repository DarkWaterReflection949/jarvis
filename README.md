# Jarvis

A movie-style voice assistant for Windows. Say "hey Jarvis", then ask him something or tell him what to do. He understands and answers in English, Hindi, Malayalam, Tamil, Telugu, Kannada, Gujarati and Marathi.

**[Download Jarvis.zip](https://github.com/DarkWaterReflection949/jarvis/releases/latest/download/Jarvis.zip)**

He can open and close apps and websites, click, type, search the web and hold a conversation.

## What you need

- A Windows 10 or 11 laptop (Intel or AMD) with a microphone and at least 8 GB of memory
- About 3 GB of free space
- Brave, Chrome or Edge
- Your own Claude account with a paid plan, because Claude is his brain

## Setting him up

1. Download the zip and extract it somewhere simple, such as `C:\Jarvis`.
2. Install [Python 3.14](https://www.python.org/downloads/) (64-bit).
3. Install [Claude Code](https://claude.com/claude-code).
4. Double-click `setup.py` and answer the questions. It downloads 0.4 to 1.6 GB of speech files, depending on the languages you pick.
5. Double-click Jarvis on your desktop. The first time, he asks you to sign in to Claude.

`README.txt` in the zip has more detail, including things to say and how to remove him.

## The code

| File | What it does |
|---|---|
| `jarvis.py` | The main program: listening, thinking, speaking |
| `languages.py` | The seven Indian languages |
| `opener.py` | Opens apps, websites and folders |
| `hands.py` | Clicks, types, scrolls and closes windows |
| `screen.py`, `dashboard.html` | The glowing dashboard |
| `app.py` | Makes him behave like a normal Windows app |
| `setup.py`, `settings.py` | Setup, and each person's own choices |

## Before you use him

- He can click and type on your laptop. He asks before risky clicks such as Send or Delete, but keep an eye on him.
- He listens only while his window is open. Your voice stays on your laptop. What you say, and the text of any window he is asked to work in, goes to Claude through your own account.
- This is a hobby project. Setup has been tried on one laptop so far, and he does mishear people.

## Sharing and credits

Free to use and share, not to sell: some of the speech files he downloads are for non-commercial use only. They come from AI4Bharat, NVIDIA, OpenAI, openWakeWord, Silero and the Piper project. `README.txt` lists the licence of each.

This is an unofficial fan project, not connected with Marvel or Anthropic.
