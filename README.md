# CC-Reminder: ESP32-C3 RGB LED Status Indicator for Claude Code

通过 ESP32-C3 的 RGB LED 实时显示 Claude Code 的工作状态。
**全局生效**，无论在哪个目录启动 Claude Code 都能自动控制 LED。

## 状态指示

| LED 颜色 | Claude Code 状态 | 触发时机 |
|---------|-----------------|---------|
| 红灯 | 需要交互 | Claude 请求权限确认时 |
| 绿灯 | 空闲 | 用户发送消息 / Claude 停止工作时 |

## 准备工作

### 硬件

- ESP32-C3 开发板 × 1
- RGB LED（共阴）× 1，或使用板载 RGB LED
- USB 数据线 × 1

接线（使用外置 LED 时）：

| LED 引脚 | ESP32-C3 GPIO |
|---------|---------------|
| R | GPIO 3 |
| G | GPIO 4 |
| B | GPIO 5 |

如果使用共阳 LED，修改固件 `esp32c3_rgb_reminder.ino` 中 `COMMON_ANODE` 为 `true`。

### 烧录固件

用 Arduino IDE 打开 `esp32c3_rgb_reminder.ino`：

1. 安装 ESP32 开发板支持（包管理器搜索 `esp32` by Espressif Systems）
2. 选择开发板：`ESP32C3 Dev Module`
3. 编译并上传

### 安装 Python

需要 Python 3.8+，确保 `python` 和 `pip` 可用。

## 一键设置

把 ESP32-C3 插上电脑，运行：

**Windows：**
```bash
python setup.bat
```

**macOS / Linux：**
```bash
python setup.sh
```

脚本会自动完成以下工作：

1. 安装 Python 依赖（`bleak`）
2. 将 `cc-reminder` 命令注册到 PATH
3. 写入 Claude Code 全局配置 `~/.claude/settings.json`
4. 验证连接

设置完成后，**在任何目录下启动 Claude Code**，LED 都会自动指示状态。

## 手动设置

如果不想用脚本，也可以一步步来：

### 1. 安装 Python 依赖

```bash
pip install bleak
```

### 2. 配置 Claude Code 全局 Hooks

将以下配置写入 `~/.claude/settings.json`：

```json
{
  "hooks": {
    "UserPromptSubmit": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "cc-reminder IDLE",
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
            "command": "cc-reminder INTERACT",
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
            "command": "cc-reminder IDLE",
            "timeout": 10,
            "statusMessage": "LED: IDLE"
          }
        ]
      }
    ]
  }
}
```

### 3. 确保 `cc-reminder` 命令可用

将仓库目录加入 PATH，或创建符号链接：

```bash
# macOS / Linux
ln -s /path/to/cc-reminder/test_ble.py /usr/local/bin/cc-reminder

# Windows：将仓库目录添加到系统 PATH 环境变量
```

或者直接用 Python 调用完整路径：

```json
{
  "type": "command",
  "command": "python /path/to/cc-reminder/test_ble.py IDLE"
}
```

## 验证

```bash
cc-reminder STATUS          # 查询当前 LED 状态
cc-reminder INTERACT        # 亮红灯（手动测试）
cc-reminder IDLE            # 亮绿灯
```

## 项目中包含的文件

| 文件 | 说明 |
|------|------|
| `esp32c3_rgb_reminder.ino` | ESP32-C3 BLE 固件 |
| `test_ble.py` | BLE 控制脚本 |
| `setup.sh` | macOS/Linux 一键设置脚本 |
| `setup.bat` | Windows 一键设置脚本 |
| `cc-reminder` | Unix 命令包装器 |
| `cc-reminder.cmd` | Windows 命令包装器 |

## BLE 参数

- 设备名：`CC-Reminder`
- Service UUID：`4f5e6d28-6d0c-4d16-a621-45a7d8d4f001`
- Command Char UUID：`4f5e6d28-6d0c-4d16-a621-45a7d8d4f002`
- 支持指令：`IDLE`、`WORKING`、`INTERACT`、`STATUS`

## 如何工作

1. Claude Code 触发 hook 事件 → 执行 `cc-reminder <STATE>`
2. `test_ble.py` 通过 BLE 扫描并连接 ESP32-C3
3. ESP32-C3 解析指令，PWM 控制 RGB LED 显示对应颜色
4. 整个过程约 1-3 秒，不阻塞 Claude Code 执行
