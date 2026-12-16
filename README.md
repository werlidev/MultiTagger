<p align="center">
  <img src="./assets/readme/hero.svg" width="100%" alt="MultiTagger: Tag it. Caption it. Keep it. Locally.">
</p>

Built MultiTagger because tagging a folder of images should not mean uploading it to five different websites. It is a Windows desktop app that runs local models: taggers, a captioner, a caption grounder, two clothing parsers, an upscaler, and a reader for whatever metadata a generator baked into the file.

The models download from Hugging Face the first time a tab needs them and stay in `models\` after that. Images, captions, tags, and boxes live in your own folders. No account, no telemetry.

## One window, nine tabs

Every model tab shares the same layout: a gallery (Add images, Paste, Link, Clear), a result area, and a bottom bar with Save zip, Folder, and one big run button. The button's label changes with the tab: Start on PixAI and WD, Caption on Caption, Ground all on Grounding, Segment all on Clothes, and Upscale all on Upscale. Add up to 40 images, or a short video (it gets split into up to 30 frames, one per second). Pick a model and press the button. Progress, Stop, and per-image warnings sit in the bottom bar, and each run lands in `outputs\<tab>-<timestamp>\` with a copy of the source image, its text sidecars, and a zip. Tagging, Clothes, and Upscale runs add a detailed JSON. Save zip packs the whole run into one file.

### PixAI

![PixAI tab after tagging four anime images: the gallery on the left, rating bars and categorized tags on the right](assets/readme/pixai.webp)

PixAI Tagger v1.0 splits its output into general, character, copyright, style, meta, and IP detection, each in its own box. v0.9 is the simpler model: general, character, and IP detection. General and character tags get separate thresholds either way. That matters more than it sounds: you want the character's name without forty low-confidence tags riding along. Create a prompt turns the combined tags into a prompt in the style you picked, using the same Qwen model the Caption tab uses.

### WD

Twelve WD models live on this tab: SmilingWolf's v2 and v3 families plus deepghs' IdolSankaku EVA02 and SwinV2 taggers. Each one can return a plain tag string, a categorized list, or both. There is room for a second model, MCut thresholds if you would rather let the scores pick the cut, prepend and append fields, and a switch for keeping characters in their own field or merging them into the string.

### Caption

The captioner is Qwen3.5 0.8B Picture Captioner, in two fine-tunes. Pick a prompt category (detailed caption, short caption, alt text, Stable Diffusion prompt, product description, OCR and text, and about twenty more), add a free-form request when the category is too broad, and set temperature and output length. It runs on the GPU when there is room and on the CPU when there is not.

### Grounding

Ostris Caption Grounding 2B reads an image and a caption together and answers with a box for every phrase it can point at. The app draws each box with its label and colors the matching words in the caption, so you can see which part of the picture "a green dress" or "long brown hair" refers to. Hover a word to light up its box, or hover a box to light up its words. Boxes and Labels toggle independently, edits to the caption can be grounded again, and the Qwen captioner can write a fresh caption first if you do not have one.

### Clothes

Two SegFormer human parsers split a photo into categories. Tick the ones you want to keep and everything else goes transparent, or lands on white, black, or green. The viewer switches between cut-out, mask, and a colored overlay, and the chips under the image name each category with its share of the photo. Changing the ticks after a run re-renders from the saved label map without running the network again. Both parsers are trained on human photos, so anime makes them guess.

### Upscale

Kandinsky ImageSR 2.0, Q8_0 GGUF, at ×1, ×2, or ×4. No prompt, no text encoder, one pass. Presets cover faithful, balanced, portrait, text safe, texture, and max, with controls for creativity, detail polish, tile overlap, output format, and a maximum side of up to 8192 px. Big images are processed in overlapping tiles. In the Studio view you get a before/after Compare slider; the Workflow tab lays the same run out as a node graph (Source, Recipe, Kandinsky ImageSR, Result) you can rearrange and run from. This one needs an NVIDIA GPU with CUDA; there is no CPU path for it.

### Metadata

No model and no download here. Metadata reads PNG and WebP files and shows what the generator left inside: ComfyUI canvas graphs and API prompts, A1111 parameters, NovelAI comments, InvokeAI metadata. You get the checkpoint and base models, LoRAs with their weights (active ones only, if you like), sampling settings, both prompts, and every node in the graph, filterable by id, class, title, or group. Save .json hands you the full canvas graph to load straight back into ComfyUI.

### History

Every finished run shows up in History as an image card. Search across file names, tags, and captions, filter by tab, and pick a result to read its output or copy its tags. Save image, Save zip, and Folder are one click away. History only reads `outputs\`, so nothing you click on this tab can change an old run.

### Settings

Settings is where the app stops looking like mine. There are twenty color themes plus a custom hex or RGB picker, light, dark, and system modes, a wallpaper with fit, blur, dim, and optional accent sampling, panel and tab transparency, a custom UI font, and a page animation (or reduced motion). Panels can be moved, resized, pinned, and collapsed. Tabs can be dragged between the main sidebar and the right rail, and you can choose which tab opens on start or reload. The local server section turns on browser and phone access, with a checkbox for opening the browser automatically.

## Every tab at a glance

| Tab | What it does | Model |
| --- | --- | --- |
| **PixAI** | Tags images in six categories, with an optional prompt writer | PixAI Tagger v0.9 or v1.0 (ONNX) |
| **WD** | Tags images, alone or with a second model, as a string or a categorized list | Twelve WD and IdolSankaku taggers |
| **Caption** | Writes a caption in the style and length you ask for | Qwen3.5 0.8B Picture Captioner |
| **Grounding** | Draws a box for every phrase in a caption and colors the words to match | Ostris Caption Grounding 2B |
| **Clothes** | Keeps the clothing categories you tick and cuts out the rest of the photo | FASHN Human Parser, SegFormer-B2 Clothes |
| **Upscale** | ×1, ×2, ×4 upscaling with presets, tiling, and a before/after slider | Kandinsky ImageSR 2.0 Q8_0 |
| **Metadata** | Reads ComfyUI, A1111, NovelAI, and InvokeAI metadata, no model needed | none |
| **History** | Read-only browser for every image in previous runs | none |
| **Settings** | Themes, layout, wallpaper, fonts, motion, default tab, local server | none |

## What you need

- Windows 10 or 11, 64-bit.
- Microsoft Edge WebView2 for the desktop window. It ships with Windows 11 and current Windows 10. If the window stays blank, install the [Evergreen WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/). Browser mode does not need it.
- Python 3.11, 64-bit, to run from source. A release build does not need Python.
- An NVIDIA GPU and a current driver for the fast path. Everything except Upscale has a CPU fallback, and Caption and Grounding crawl there.
- Disk space: taggers run from about 0.3 GB to 1.3 GB each, and the two clothing parsers are smaller still (0.1 GB and 0.3 GB). The captioner is 1.7 GB, the grounding checkpoint 4.6 GB, and the upscaler 4.4 GB including its FLUX.1 VAE (the transformer alone is 4.2 GB). All twenty checkpoints together come to about 22 GB, and you only download what you use.
- 16 GB of RAM helps when a model has to sit partly on the CPU.

## Run it from source

There is no build step. Python runs the app directly.

```bat
git clone https://github.com/Werlidev/MultiTagger.git
cd MultiTagger
py -3.11 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip wheel
pip install torch==2.7.0+cu118 --index-url https://download.pytorch.org/whl/cu118
pip install -r requirements.txt
python app.py
```

If you don't have the `py` launcher, use `python -m venv .venv` with a Python 3.11 install. In PowerShell, activate with `.venv\Scripts\Activate.ps1` instead of the `.bat` file.

Install the torch wheel first, on purpose. `requirements.txt` pulls `onnxruntime-gpu==1.17.1` and `nvidia-cudnn-cu11==8.9.5.29`, and that ONNX Runtime build wants CUDA 11.8 with cuDNN 8. The `torch==2.7.0+cu118` wheel brings the matching CUDA runtime DLLs. Pair it with a CUDA 12 torch build and you will spend the evening reading DLL errors.

No NVIDIA card? Use the CPU torch wheel and the app falls back to CPU:

```bat
pip install torch==2.7.0+cpu --index-url https://download.pytorch.org/whl/cpu
```

The CUDA packages in `requirements.txt` just sit there unused. After the first setup, `start.bat` is enough; it calls `.venv\Scripts\python.exe` directly.

## Build a portable folder (very optional)

Skip this unless you want an `.exe` that runs on a machine without Python. From the repo root, with `.venv` in place:

```bat
.venv\Scripts\activate
pyinstaller --clean --noconfirm MultiTagger.spec
```

PyInstaller writes `dist\MultiTagger\`. Keep the whole folder together, `_internal` included. `MultiTagger.exe` is the app. The spec reads packages from `.venv\Lib\site-packages`, so build from the repo root rather than moving the spec elsewhere.

The build is onedir on purpose. Model weights are not baked into the executable; they download into `models\` beside the exe the first time a tab needs them. If you already have the models, copy `models\` next to the exe, and copy `.settings\` too if you want your preferences.

The exe is unsigned, so SmartScreen may complain about a build you downloaded from a stranger. Fair enough. Build it yourself if that bothers you. The PyInstaller window has no console, so run `MultiTagger.exe --check` for a GPU report and read `.settings\logs\` when something fails at startup.

## First run and model downloads

Nothing is fetched when the window opens. A tab downloads its model the first time you press Start, and the progress bar names the file that is moving. After that the files stay in `models\<kind>\`.

The first upscale takes the longest: the Q8_0 transformer is 4.2 GB, plus the FLUX.1 VAE. Captioning pulls the 0.8B captioner, and the prompt buttons on the PixAI and WD tabs use that same captioner, so they trigger the same download. Grounding pulls the 2B checkpoint. Taggers and clothing parsers are much smaller.

If a download dies halfway, delete the half-written folder under `models\` and run the tab again. The app keeps plain weights in `models\` (with a small Hugging Face cache folder beside them), so they are easy to find and move. A proxy or VPN can also break Hugging Face downloads; the log names the file that failed.

## GPU and memory

The app prefers CUDA. Without it, it runs on the CPU, which is fine for a few tagger images and not much fun for anything else.

Grounding has a precision selector: Auto, FP16 on the GPU, FP16 split with the CPU, and CPU only. Auto looks at free VRAM and picks one. On a small card, the split option keeps part of the model on the CPU instead of failing with an out-of-memory error. Captioning also unloads its model before grounding takes over when you tick "Write a fresh caption first".

The upscaler tiles large images to keep peak memory down, but it still has to hold a 4.2 GB transformer on the card. More VRAM means fewer compromises. The memory note under the Recipe panel tells you what the app sees on your GPU.

## Command line

The same flags work for `python app.py` and `MultiTagger.exe`.

| Command | What it does |
| --- | --- |
| `python app.py` | Normal desktop window. |
| `python app.py --browser` | Starts the local server in browser mode and opens your default browser, unless auto-open is off in Settings. |
| `python app.py --serve --port 8765` | Serves the UI without opening a browser. Handy for a phone on the same network or another PC. |
| `python app.py --no-browser` | Browser mode without launching anything: starts the server quietly and prints the address. |
| `python app.py --window` | Forces the desktop window even if the saved preference says browser. |
| `python app.py --check` | Prints app paths, GPU details, CUDA and ONNX Runtime versions, then exits. |
| `python app.py --debug-ui` | Opens the WebView devtools. |

The default tab for launch and reload lives in Settings under Tabs & panels. The browser auto-open checkbox lives under Local server; turn it off and browser mode stops opening a window, leaving you to open the printed address yourself or use `--serve` / `--no-browser` for a single quiet run.

For phone mode, allow MultiTagger through Windows Firewall on private networks and use the LAN address shown in Settings, not `localhost`. The server only runs while the app is open, and anyone who can reach the port can use it. Keep it off networks you don't trust.

## Where everything lives

| Path | What is in it |
| --- | --- |
| `.settings\` | `preferences.json`, logs, custom fonts, wallpapers. |
| `models\` | Downloaded checkpoints, sorted by tab. |
| `outputs\` | One folder per run: source copies, `.txt` sidecars, and a zip, plus detailed JSON for the tabs that write one. |
| `imports\` | Images saved from links or the clipboard. |
| `desktop_ui\` | The HTML, CSS, and JavaScript window. |
| `modules\` | The Python side: taggers, captioner, grounding, segmentation, upscale, metadata, history, server. |
| `vendor\kandinsky_image_sr\` | The vendored Kandinsky ImageSR loader, with its own MIT license. |
| `hooks\` | PyInstaller hooks. |
| `app.py` | Desktop shell, Python API, and entry point. |

Everything writable stays beside the app. Move the folder and your models, outputs, and settings move with it. That is also why MultiTagger should not live in a protected folder such as `Program Files`, unless you enjoy permission problems.

## Troubleshooting

**The window is blank or closes right away.** Install the WebView2 Runtime, or run `python app.py --browser` to skip the native window. Startup errors go to `.settings\logs\`.

**CUDA is listed but the model still runs on CPU.** Run `python app.py --check`. The tested stack is torch 2.7.0+cu118, ONNX Runtime GPU 1.17.1, CUDA 11.8, and cuDNN 8. A different CUDA major version usually makes the CUDA provider fail to load instead of crashing the app, so the CPU fallback takes over silently.

**An out-of-memory error on the GPU.** Close whatever else is holding VRAM, then retry. For grounding, switch Precision to "FP16, split with the CPU" or "CPU only"; for Upscale there is no CPU fallback, so the card has to fit the transformer.

**A download stops halfway.** Delete the matching folder under `models\` and try again. Check the log for the file that failed.

**The server will not start.** Another process is using the port. Pick another one with `--port 8766`, or change it in Settings.

**The phone cannot connect.** Allow the app through Windows Firewall on private networks, check that the phone is on the same network, and use the LAN address from Settings.

**Paths are too long on Windows.** Keep the app in a short folder such as `C:\AI\MultiTagger`. Windows still has a 260-character default path limit unless long paths are enabled.

## Privacy

No telemetry, no analytics, no account. The app talks to Hugging Face to download models and to whatever image URLs you paste into the Link dialog. Everything else stays on your machine.

## License & Credits

See [LICENSE](LICENSE).

The models do the real work, and they were built by other people. Every model, library, font, and tool behind the app is listed in [CREDITS.md](CREDITS.md).

The [LICENSE](LICENSE) covers the app code, not the weights. Each model has its own license on its model card; check it before using outputs commercially.