# FiveM Natives — Flow Launcher plugin
Instantly search FiveM/GTA V natives (name, namespace, hash,
description keyword) directly from Flow Launcher, with their
signature (parameters, return value) and description as
published on https://docs.fivem.net/natives/

The data comes from the official JSON file used by the site
(`https://runtime.fivem.net/doc/natives.json`), cached locally
for 7 days and then automatically refreshed in the background.

## Installation
1. Copy the `FlowLauncher.Plugin.FiveMNatives` folder into:
   `%APPDATA%\FlowLauncher\Plugins\`
2. Restart Flow Launcher (right-click the icon in the notification
   area → **Restart**, or `Win+R` → search for "restart" within
   Flow Launcher itself).

The plugin has **no external dependencies**: it only uses Python's
standard library (`json`, `urllib`, `ctypes`, etc.), so there's nothing
to install via pip. Flow Launcher does not automatically install a
plugin's `requirements.txt`, so this plugin doesn't need one.
Only a Python environment needs to be configured in Flow Launcher
(Settings → Plugins → let Flow Launcher download the embedded Python
environment if prompted).

## Usage
Type the keyword `fx` followed by your search:

| Search                          | Result                                        |
|----------------------------------|------------------------------------------------|
| `fx get entity coords`           | Search by native name                          |
| `fx PLAYER`                      | Search by namespace                            |
| `fx routing bucket`              | Search within descriptions                     |
| `fx 0x1647F1CB0304C980`          | Search by hash                                 |
| `fx refresh`                     | Force an update of the local database          |

- **Enter** on a result → opens the native's official documentation
  page in your browser.
- **Context menu** (right-click or `Shift+Enter` depending on your
  config) → copy the name, the hash, a sample Lua call, or open the
  docs.

You can change the activation keyword (`fx`) in Flow Launcher:
**Settings → Plugins → FiveM Natives → Action Keyword**.

## Customization
- `CACHE_MAX_AGE_SECONDS` (in `main.py`): duration before the local
  cache automatically refreshes (7 days by default).
- `MAX_RESULTS`: maximum number of results displayed (40 by default).
