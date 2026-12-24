<div align="center">

<img src="docs/media/banner.png" alt="Evil Agent: an AI agent that runs on your own PC" width="100%">

<h3>Say what you want. It opens the app, finds the button and does it, on your own PC.</h3>

<a href="README.md"><img alt="English" height="28" src="https://img.shields.io/badge/English-a33bb0?style=for-the-badge"></a> <a href="docs/README.tr.md"><img alt="Türkçe" height="28" src="https://img.shields.io/badge/T%C3%BCrk%C3%A7e-30363d?style=for-the-badge"></a>

![Windows 10 / 11](https://img.shields.io/badge/Windows-10%20%2F%2011-6366f1?style=flat-square) ![Runs locally](https://img.shields.io/badge/AI-runs%20on%20your%20PC-a33bb0?style=flat-square) ![10 languages](https://img.shields.io/badge/languages-10-f59e0b?style=flat-square) [![MIT licence](https://img.shields.io/badge/licence-MIT-22c55e?style=flat-square)](LICENSE) [![Website](https://img.shields.io/badge/jeaxtech.org-website-10b981?style=flat-square)](https://jeaxtech.org/apps/evilagent)

<a href="https://github.com/jeaxwdd/EvilAgent/releases/latest/download/EvilAgentSetup.exe"><img alt="Download for Windows" height="46" src="https://img.shields.io/badge/Download%20for%20Windows-0078d4?style=for-the-badge"></a>

</div>

Evil Agent is a local AI agent for Windows. It chats, controls your apps with the mouse and keyboard, works with files and looks things up. No account, no API key, no message limit.

<p align="center"><img src="docs/media/desk.webp" alt="The Evil Agent window" width="85%"></p>

## See it work

<img src="docs/media/demo.webp" width="100%" alt="Evil Agent answering what it can do, checking the weather and the euro rate, and writing a Python function">

<table>
<tr>
<td width="33%" valign="top"><img src="docs/media/chat.webp" alt="A chat with Evil Agent"><br><b>Ask anything</b><br>Short answers, code and explanations from the model on your PC.</td>
<td width="33%" valign="top"><img src="docs/media/web.webp" alt="Evil Agent answering with a source from the web"><br><b>Looks it up</b><br>It searches by itself when a question needs fresh facts.</td>
<td width="33%" valign="top"><img src="docs/media/mic.webp" alt="The microphone button while listening"><br><b>Talk to it</b><br>Press, speak, press again. Your words land in the message box.</td>
</tr>
<tr>
<td width="33%" valign="top"><img src="docs/media/commands.webp" alt="The list of instant commands"><br><b>Ready commands</b><br>Over 150 run at once, without the model.</td>
<td width="33%" valign="top"><img src="docs/media/memory.webp" alt="The memory list"><br><b>Your memory list</b><br>One line each, with a delete button.</td>
<td width="33%" valign="top"><img src="docs/media/control.webp" alt="Permission, web search and browser settings"><br><b>Your rules</b><br>Set how often it asks before it acts.</td>
</tr>
</table>

## What it does

- **Uses your apps**: [clicks, types, scrolls and drags](#mouse-keyboard-and-desktop-control) in real windows. Short guides for more than 200 apps and sites (Discord, WhatsApp, Spotify, YouTube, Steam, OBS, Office and more) tell it where things are.
- **Fewer refusals**: an optional [Heretic](#heretic) add-on, on or off in Settings.
- **Instant commands**: open or close apps, volume, timers, window layout, file tidy-up, unit conversion and maths.
- **Several jobs in one message**: "Open Steam, set the volume to 40, then tell me the dollar rate."
- **Speech to text**: the model writes down what you say. The recording never leaves your PC.
- **Files and code**: reads text, PDF, Word, Excel and pictures, writes and runs code, and keeps a copy of a file before it overwrites it.
- **Web search without a key**: news, weather, exchange rates and match results, with the source.
- **Memory**: what it knows about you is one local list that you can edit. Type `/memory`.
- **10 languages**: English, Türkçe, Deutsch, Français, Español, Italiano, Português, Русский, 中文, 日本語.

## Mouse, keyboard and desktop control

You do not have to ask for it: when a job happens inside a window, Evil Agent takes the mouse and keyboard by itself, through [DeskDive](https://github.com/lymvista/DeskDive).

<p align="center"><img src="docs/media/character.webp" alt="The Evil Agent character on the desktop: waiting, working, listening, thinking, done and angry" width="85%"></p>

| It can | How |
|---|---|
| See the screen | Takes a screenshot and makes a numbered list of the real buttons, fields and texts |
| Click | Left, right and double click on an item from that list, so it does not guess positions |
| Type | Finds the text field, clicks it and writes |
| Press keys | Shortcuts such as `Ctrl+S`, `Tab`, `Enter` and `Win+D` |
| Scroll and drag | Scrolls inside a list or page, drags one item onto another |
| Open things | Apps, games, desktop icons, folders, Windows settings and websites, in the browser you name |
| Arrange windows | Left, right, four at a time, on top, minimise, show the desktop |

- **It checks its work**: after each step it looks at the new screen. If the right window is not in front, it does not click.
- **It looks for the right person**: it writes a message only when the chat with that exact name is open. If the name is missing or there are two, it asks you.
- **Any screen**: works with every resolution and scale, and with several monitors.
- **Any language**: common button names are matched in 10 languages, so "Save" also finds "Speichern" and "Kaydet".
- **You can take over**: move the mouse or press a key and it stops. `Esc` twice ends the job.
- **A character shows what it is doing** in the corner of the desktop. Double-click its head and it gets angry.

## Heretic

Language models often refuse requests, sometimes for no good reason. Evil Agent comes with an add-on made with [Heretic](https://github.com/p-e-w/heretic) that makes the model refuse less often.

| Measured on Gemma 4 E4B | Before | With the add-on |
|---|---|---|
| Refusals in 32 prompts chosen to trigger a refusal | 32 | 9 |
| Change to normal answers (KL divergence) | 0 | 0.026 |

- The add-on is a separate 4 MB file. The original model is not changed.
- Switch it on or off in **Settings > Model**.
- You can make your own there. That needs an NVIDIA card with 9 GB of memory, or 16 GB of RAM and several hours on the processor.
- It answers more, so check what it says, and use it within the law.

## Install

1. Download [EvilAgentSetup.exe](https://github.com/jeaxwdd/EvilAgent/releases/latest/download/EvilAgentSetup.exe) and open it. The file has no paid certificate, so if SmartScreen warns you choose **More info**, then **Run anyway**.
2. Choose your language and start the setup. It downloads the model and its parts (about 6 GB for the model). If the connection drops, run it again and it continues.
3. Open **Evil Agent** from the desktop. `Win+Shift+E` shows and hides it.

| | |
|---|---|
| Windows | 10 (1809) or 11, 64-bit |
| Memory | 8 GB RAM or more |
| Graphics | A card with 6 GB or more is recommended. It works without one, but slowly |
| Storage | About 15 GB free, 20 GB with an NVIDIA card |
| Internet | For the setup and for web search |

### Updates

When a new version is on jeaxtech.org, a yellow **Update ready** button appears above Settings. Click it: Evil Agent downloads the setup file, checks it, replaces its own files and opens again. Your chats, memory and the AI model stay.

## Things to say

| Job | Example |
|---|---|
| Apps | `open spotify` · `open steam and discord` · `close chrome` |
| Inside an app | `mute my microphone in Discord` · `start recording in OBS` |
| Sound | `set volume to 30` · `next song` |
| Reminders | `remind me in 5 minutes to turn off the stove` |
| Maths and units | `20% of 350` · `5 miles in km` |
| Files | `what is on my desktop?` · `write a calculator in Python and save it to my desktop` |
| Fresh facts | `what is the weather in London` · `dollar to euro` |

## How it works

```mermaid
flowchart LR
    A[Your message] --> B{Instant command?}
    B -- yes --> C[Runs at once]
    B -- no --> D[Gemma 4 E4B on your PC]
    D --> E[Chat]
    D --> F[Files, code, web search]
    D --> G[Reads the screen and plans the steps]
    G --> H[DeskDive: mouse and keyboard]
    H --> G
```

The model does not guess where to click. `app/scan.ps1` lists the real buttons and texts on the screen with their positions, and the model picks one from the list.

| Folder | Content |
|---|---|
| `app` | The program: server, tools, app guides, web interface |
| `app/web` | The interface, in plain HTML, CSS and JavaScript |
| `build` | Builds `EvilAgentSetup.exe` from `app` with the compiler that comes with Windows |

Build the setup file: `powershell -ExecutionPolicy Bypass -File build/build.ps1`. Run the tests after an installation: `runtime\env\Scripts\python.exe app\test_agent.py`.

## Safety and privacy

> [!IMPORTANT]
> Evil Agent can make mistakes, and text on a web page or in a file can mislead it. By default it asks before commands it recognises as risky, but that list cannot catch everything. Leave full access off unless you need it, and try sending messages in a chat with yourself first.

- Chats, recordings, screenshots and memory stay in the `data` folder on your PC. Do not share that folder.
- A web search sends only the search words, to public sources. You can turn it off in Settings.
- It asks jeaxtech.org if there is a new version. An update installs only when you click it.
- The first scan looks at app, folder and project names, file types and hardware. It does not open your files, browser history or passwords, and you can skip it.
- Move the mouse or press a key to pause it, press `Esc` twice to stop.

## Known limits

- Two opposite jobs in one sentence, such as "open Chrome and close it", can fail. Write them separately.
- Web search uses free sources, not the whole web, so product questions often find nothing.
- App names in speech can be misspelled. Read the text before you send it.

## Licence

The code of Evil Agent is under the [MIT licence](LICENSE): use it, change it and share it. The model and the other parts below keep their own licences.

## Credits

Gemma 4 E4B by Google (Apache 2.0), [llama.cpp](https://github.com/ggml-org/llama.cpp) (MIT), [DeskDive](https://github.com/lymvista/DeskDive) (MIT or Apache 2.0). The optional add-on that reduces refusals was made with [Heretic](https://github.com/p-e-w/heretic) (AGPL-3.0), which runs unchanged in its own process.

Developed by **JeaxTech**, made by **jeaxwd**. [jeaxtech.org](https://jeaxtech.org) · [Instagram](https://www.instagram.com/jeaxwd/)
