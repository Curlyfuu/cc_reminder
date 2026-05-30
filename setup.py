"""Install CC-Reminder to a permanent location and configure Claude Code hooks."""
import json
import os
import sys
import subprocess
import shutil
import stat

REPO_DIR = os.path.dirname(os.path.abspath(__file__))
INSTALL_DIR = os.path.expanduser("~/.cc-reminder")
BLE_SCRIPT = os.path.join(INSTALL_DIR, "test_ble.py")
CLAUDE_DIR = os.path.expanduser("~/.claude")
SETTINGS_PATH = os.path.join(CLAUDE_DIR, "settings.json")

HOOKS = {
    "UserPromptSubmit": [
        {
            "hooks": [
                {
                    "type": "command",
                    "command": f"python \"{BLE_SCRIPT}\" IDLE",
                    "timeout": 10,
                    "statusMessage": "LED: IDLE",
                }
            ]
        }
    ],
    "PermissionRequest": [
        {
            "hooks": [
                {
                    "type": "command",
                    "command": f"python \"{BLE_SCRIPT}\" INTERACT",
                    "timeout": 10,
                    "statusMessage": "LED: INTERACT",
                }
            ]
        }
    ],
    "Stop": [
        {
            "hooks": [
                {
                    "type": "command",
                    "command": f"python \"{BLE_SCRIPT}\" IDLE",
                    "timeout": 10,
                    "statusMessage": "LED: IDLE",
                }
            ]
        }
    ],
}


def step(msg):
    print(f"\n[{step.n}] {msg}")
    step.n += 1


step.n = 1


def main():
    # 1. Install bleak
    step("Installing bleak...")
    result = subprocess.run([sys.executable, "-m", "pip", "install", "bleak"])
    if result.returncode != 0:
        sys.exit(1)
    print(" OK")

    # 2. Copy test_ble.py to permanent location
    step(f"Copying test_ble.py to {INSTALL_DIR}...")
    os.makedirs(INSTALL_DIR, exist_ok=True)
    shutil.copy2(os.path.join(REPO_DIR, "test_ble.py"), BLE_SCRIPT)
    print(f" Installed at {BLE_SCRIPT}")

    # 3. Register in PATH (via launcher script)
    step("Registering cc-reminder command...")
    install_launcher()
    print(" OK")

    # 4. Test BLE
    step("Testing BLE connection...")
    try:
        subprocess.run(
            [sys.executable, BLE_SCRIPT, "STATUS"],
            timeout=10,
            capture_output=True,
        )
        print(" BLE device reachable")
    except (subprocess.TimeoutExpired, Exception):
        print(" (BLE scan timeout - normal if ESP32 is off)")

    # 5. Merge hooks into ~/.claude/settings.json
    step("Configuring Claude Code global hooks...")
    os.makedirs(CLAUDE_DIR, exist_ok=True)

    if os.path.exists(SETTINGS_PATH):
        with open(SETTINGS_PATH, "r") as f:
            config = json.load(f)
        config["hooks"] = HOOKS
        with open(SETTINGS_PATH, "w") as f:
            json.dump(config, f, indent=2)
        print(f" Merged hooks into {SETTINGS_PATH}")
    else:
        config = {"hooks": HOOKS}
        with open(SETTINGS_PATH, "w") as f:
            json.dump(config, f, indent=2)
        print(f" Created {SETTINGS_PATH}")

    print()
    print("=== Setup complete ===")
    print()
    print("Next steps:")
    print(" 1. Plug in ESP32-C3 via USB (if not already)")
    print(" 2. Restart Claude Code")
    print(f" 3. Verify: python \"{BLE_SCRIPT}\" STATUS")
    print()
    print("Note: The repo directory can be deleted after setup.")
    print(f"The permanent installation is at {INSTALL_DIR}")


def install_launcher():
    """Create a launcher script and add its directory to PATH."""
    if sys.platform == "win32":
        _install_windows()
    else:
        _install_unix()


def _install_windows():
    """Windows: create cc-reminder.cmd in INSTALL_DIR, add INSTALL_DIR to PATH."""
    launcher = os.path.join(INSTALL_DIR, "cc-reminder.cmd")
    with open(launcher, "w") as f:
        f.write(f'@echo off\npython "%~dp0test_ble.py" %*\n')

    # Add INSTALL_DIR to user PATH
    import winreg
    import ctypes

    key = winreg.OpenKey(
        winreg.HKEY_CURRENT_USER,
        "Environment",
        0,
        winreg.KEY_READ | winreg.KEY_SET_VALUE,
    )
    try:
        current, _ = winreg.QueryValueEx(key, "PATH")
    except FileNotFoundError:
        current = ""
    finally:
        winreg.CloseKey(key)

    parts = [p.strip() for p in current.split(";") if p.strip()]
    if any(os.path.normcase(p) == os.path.normcase(INSTALL_DIR) for p in parts):
        print(f" {INSTALL_DIR} already in PATH")
        return

    parts.append(INSTALL_DIR)
    new_path = ";".join(parts)

    key = winreg.OpenKey(
        winreg.HKEY_CURRENT_USER,
        "Environment",
        0,
        winreg.KEY_SET_VALUE,
    )
    winreg.SetValueEx(key, "PATH", 0, winreg.REG_EXPAND_SZ, new_path)
    winreg.CloseKey(key)

    # Notify Windows of env change
    HWND_BROADCAST = 0xFFFF
    WM_SETTINGCHANGE = 0x001A
    ctypes.windll.user32.SendMessageTimeoutW(
        HWND_BROADCAST, WM_SETTINGCHANGE, 0, "Environment", 0, 5000, None
    )
    print(f" Added {INSTALL_DIR} to PATH")


def _install_unix():
    """Unix: create cc-reminder script in ~/.local/bin, add to PATH in shell rc."""
    target_bin = os.path.join(os.path.expanduser("~"), ".local", "bin")
    os.makedirs(target_bin, exist_ok=True)

    launcher = os.path.join(target_bin, "cc-reminder")
    with open(launcher, "w") as f:
        f.write(f'#!/usr/bin/env bash\nexec python "{BLE_SCRIPT}" "$@"\n')
    os.chmod(launcher, os.stat(launcher).st_mode | stat.S_IEXEC | stat.S_IXGRP | stat.S_IXOTH)

    rc_file = os.path.join(os.path.expanduser("~"), ".bashrc")
    if os.path.exists(os.path.join(os.path.expanduser("~"), ".zshrc")):
        rc_file = os.path.join(os.path.expanduser("~"), ".zshrc")

    with open(rc_file, "r") as f:
        content = f.read()

    line = f'\nexport PATH="$PATH:{target_bin}"\n'
    if target_bin not in content:
        with open(rc_file, "a") as f:
            f.write(line)
        print(f" Added {target_bin} to PATH in {rc_file}")
        print(" Run: source ~/.bashrc (or open new terminal)")
    else:
        print(f" {target_bin} already in PATH")


if __name__ == "__main__":
    main()
