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

```powershell
.\build\windows-msvc\Debug\faxanadu_tests.exe
```

Expected output ends with `37 tests, 0 failed` and exit code 0.

## Run the game

```powershell
.\build\windows-msvc\Debug\faxanadu.exe
```

The post-build step copies `SDL3.dll` and `config/` next to the executable.

Controls (Milestone 1 test scenes):

| Action | Keys |
|---|---|
| Move (box scene) | Arrow keys or W A S D |
| Jump / Attack / Magic / Item | Z / X / C / V (alternatives: Space, J, K, L) |
| Start | Enter (pattern scene: quit; box scene: quit) |
| Select | Tab: switch between the pattern and box scenes |
| Fullscreen | F11 |
| Quit | Escape, or close the window |

## Command-line options

| Option | Meaning |
|---|---|
| `--config <path>` | Engine config file. Default `config/engine.json` (relative to the working directory). |
| `--screenshot <file.png>` | Save the internal framebuffer as a PNG when the run ends. |
| `--frames <n>` | Stop after `n` displayed frames. Use with `--screenshot` to run without watching the window. |

Example, headless render check:

```powershell
.\build\windows-msvc\Debug\faxanadu.exe --frames 120 --screenshot out.png
```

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
