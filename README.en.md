# CC-Reminder: ESP32-C3 RGB LED Status Indicator for Claude Code

Real-time RGB LED status indicator for Claude Code using ESP32-C3 + BLE.
**Works globally** — no matter which directory you launch Claude Code from.

## LED States

| Color  | Claude Code State | Trigger |
|--------|------------------|---------|
| Red    | Needs input      | Claude requests permission |
| Green  | Idle             | User submits message / Claude stops |

## Requirements

### Hardware

- ESP32-C3 board × 1
- RGB LED (common cathode) × 1, or use a built-in RGB LED
- USB cable × 1

Wiring (external LED):

| LED Pin | ESP32-C3 GPIO |
|---------|---------------|
| R       | GPIO 3 |
| G       | GPIO 4 |
| B       | GPIO 5 |

For common anode LEDs, set `COMMON_ANODE true` in `esp32c3_rgb_reminder.ino`.

### Flash Firmware

Open `esp32c3_rgb_reminder.ino` in Arduino IDE:

1. Install ESP32 board support (Board Manager → search `esp32` by Espressif Systems)
2. Select board: `ESP32C3 Dev Module`
3. Install library: `BLE` (ESP32 BLE Arduino)
4. Compile and upload

### Install Python

Python 3.8+ required. Make sure `python` and `pip` are available.

## One-command Setup

Plug in the ESP32-C3 and run:

**Windows:**
```
setup.bat
```

**macOS / Linux:**
```bash
./setup.sh
```

This will:
1. Install Python dependency (`bleak`)
2. Register `cc-reminder` command in PATH
3. Write Claude Code global hooks to `~/.claude/settings.json`
4. Verify BLE connectivity

After setup, LED status works **from any directory** when using Claude Code.

## Manual Setup

### 1. Install Python Dependency

```bash
pip install bleak
```

### 2. Configure Global Hooks

Add this to `~/.claude/settings.json`:

```json
{
  "hooks": {
    "UserPromptSubmit": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python /path/to/cc-reminder/test_ble.py IDLE",
            "timeout": 10,
            "statusMessage": "LED: IDLE"
          }
        ]
      }
    ],
    "PermissionRequest": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python /path/to/cc-reminder/test_ble.py INTERACT",
            "timeout": 10,
            "statusMessage": "LED: INTERACT"
          }
        ]
      }
    ],
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python /path/to/cc-reminder/test_ble.py IDLE",
            "timeout": 10,
            "statusMessage": "LED: IDLE"
          }
        ]
      }
    ]
  }
}
```

Make sure the path to `test_ble.py` is correct for your system.

### 3. Verify

```bash
python /path/to/cc-reminder/test_ble.py STATUS     # Query current state
python /path/to/cc-reminder/test_ble.py INTERACT   # Red LED (manual test)
python /path/to/cc-reminder/test_ble.py IDLE       # Green LED
```

## Project Files

| File | Description |
|------|-------------|
| `esp32c3_rgb_reminder.ino` | ESP32-C3 BLE firmware |
| `test_ble.py` | BLE control script |
| `setup.py` | Cross-platform setup script (Python) |
| `setup.bat` | Windows launcher for setup |
| `setup.sh` | Unix/Mac launcher for setup |

## BLE Parameters

- Device name: `CC-Reminder`
- Service UUID: `4f5e6d28-6d0c-4d16-a621-45a7d8d4f001`
- Command Char UUID: `4f5e6d28-6d0c-4d16-a621-45a7d8d4f002`
- Supported commands: `IDLE`, `WORKING`, `INTERACT`, `STATUS`

## How It Works

1. Claude Code fires a hook event → runs `python test_ble.py <STATE>`
2. `test_ble.py` scans for and connects to the ESP32-C3 over BLE
3. ESP32-C3 firmware parses the command and sets the RGB LED color via PWM
4. Full cycle takes ~1-3 seconds, non-blocking via `async: true` hooks

## Troubleshooting

- **BLE connection drops**: Try a different USB cable or port. Some ESP32-C3 boards have flaky BLE hardware.
- **Characteristic not found**: Make sure the firmware is properly flashed and the device is advertising.
- **Hooks not firing**: Restart Claude Code after changing settings, or run `/hooks` to reload config.
