# Build Instructions

## Requirements

| Tool | Version used | Notes |
|---|---|---|
| Windows 10/11 x64 | Windows 11 Pro | Only PC target so far |
| Visual Studio 2026 (Community) with the "Desktop development with C++" workload | MSVC 14.51 | Provides `cl.exe` |
| CMake | 4.5.1 | 3.28 or newer. Installed here with `pip install --user cmake`. Not on PATH on this machine. |

Dependencies are vendored under `third_party/` (no package manager needed):

- SDL3 3.4.22 (`third_party/SDL3`, x64 import library and DLL)
- nlohmann/json 3.11.3 (`third_party/json`)
- stb_image and stb_image_write (`third_party/stb`)

See the `VERSION.txt` file in each folder.

## Configure and build

From the repository root, in PowerShell:

```powershell
cmake --preset windows-msvc
cmake --build --preset debug
```

Release build:

```powershell
cmake --build --preset release
```

If `cmake` is not on PATH, use the full path to the executable.

## Run the unit tests

The content tests read `content/test/`, which the build copies next to the test executable.
Run the tests from that folder:

```powershell
Set-Location .\build\windows-msvc\Debug
.\faxanadu_tests.exe
```

Expected output ends with `153 tests, 0 failed` and exit code 0.

## Run the game

```powershell
.\build\windows-msvc\Debug\faxanadu.exe
```

The game starts in the combat test room (Milestone 4). The post-build step copies `SDL3.dll`,
`config/` and `content/` next to the executable. If you change the content files, copy the
`content` folder again or relink the game.

Controls:

| Action | Keys |
|---|---|
| Move | Left / Right (or A / D) |
| Jump | Z or Space (hold for a higher jump; release to shorten it) |
| Drop through a one-way platform | Down + Jump while standing on it |
| Climb a ladder | Up while touching a ladder (or Down while in the air beside one). Up / Down to climb; Jump to leave |
| Melee attack | X or J (in the combat room) |
| Magic | C or K (in the combat room; uses mana) |
| Item | V or L (in the combat room: use the first potion) |
| Status screen | Enter (in the combat room) |
| Shop | Up while standing at the shop door |
| Menus | Up / Down choose, Z or X confirm, Left / Right buy or sell, C or Enter close |
| Debug overlay | F1 (or the ` key) |
| Scene switch | Tab (platformer -> scroll -> pattern -> box -> pattern) |
| Start | Enter: quit (in the platformer and scroll scenes) |
| Fullscreen | F11 |
| Quit | Escape, or close the window |

Scenes: `combat` (default: the combat room with three enemy types and a boss),
`platformer` (jumping, ladders, one-way platforms, hazards with respawn),
`scroll` (Milestone 2: free movement, map, parallax, camera), `pattern` (colour bars), `box` (box movement).

## Command-line options

| Option | Meaning |
|---|---|
| `--config <path>` | Engine config file. Default `config/engine.json` (relative to the working directory). |
| `--scene <name>` | Start scene: `scroll` (default), `pattern` or `box`. |
| `--debug` | Start with the debug overlay on. |
| `--screenshot <file.png>` | Save the internal framebuffer as a PNG when the run ends. |
| `--frames <n>` | Stop after `n` displayed frames. Use with `--screenshot` to run without watching the window. |

Example, headless render check of the scroll scene with the overlay:

```powershell
.\build\windows-msvc\Debug\faxanadu.exe --debug --frames 150 --screenshot out.png
```

## Regenerate the test content

```powershell
python tools/content/gen_test_assets.py
```

Needs Pillow (`pip install pillow`). After regenerating, copy `content` into the build folder or relink.
The content format is described in [docs/CONTENT_FORMAT.md](docs/CONTENT_FORMAT.md).

## Configuration

`config/engine.json` controls the window, the internal resolution, and the logic rate. An invalid
file stops the program at startup with a message naming the field, for example:

```
config/engine.json: window.width: expected an integer
```

## Troubleshooting

- **`cmake` not found:** run it by full path or add its folder to PATH.
- **`SDL3.dll` not found at run time:** run the executable from its build folder, or run the build again so the post-build step copies the DLL.
- **Window shows black bars:** this is the integer-scaling letterbox. Resize the window to a larger multiple of 384x216 to fill it.

## Browser build (Emscripten)

The game also runs in a web page. Only the engine and game are built; the screenshot tool and unit tests stay desktop-only.

1. Install the Emscripten SDK once (`git clone https://github.com/emscripten-core/emsdk`, then `emsdk install latest` and `emsdk activate latest`; about 2 GB). Ninja and CMake must be on PATH.
2. In a shell where `EMSDK` is set (run `emsdk_env`), build:

```
cmake --preset web
cmake --build --preset web
```

3. Serve `build/web` over HTTP (browsers do not load it from a file path), for example `python -m http.server 8765 --directory build/web`, then open `http://127.0.0.1:8765/faxanadu.html`. Click the game once so it receives the keys.

Notes:
- The page bundles `config/engine.json` and the `content` folder only. Nothing else from `config/` is packed (it holds local files such as the Discord webhook).
- The saved game and key bindings live in a `saves` folder kept in the browser's storage (IndexedDB), written every few seconds and when the page closes.
- The main loop runs under Emscripten's ASYNCIFY, so the engine loop is unchanged. A native browser loop would be a little faster.
- Escape does not quit on the web. There is no audio yet (the engine has none).
- Emscripten downloads its own SDL3 port on first build.
