中文 | [English](README_EN.md)

# TICK / BEAT 连点器 `v1.0.2`

极简温润纸白风格 Windows 桌面连点器与轨迹录制回放工具（Python + PySide6）。

- 界面尺寸：`280 × 430 px` 紧凑竖版无边框小窗口，支持拖动与全局置顶
- 视觉风格：温润纸白 `#F7F6F2` · 深炭黑 1px 细线 `#181818` · 薄荷绿点缀 `#3BB273`
- 双语发布：同时提供中文版与英文版免安装单文件 Release `.exe`

> 界面截图占位：`docs/screenshot_zh.png`（后续可替换）

## 核心功能
- **基础连点**：支持左键 / 中键 / 右键切换，点击间隔 `10 ms` – `1000 ms` 滑块无级调节（支持滚轮微调，按住 `Shift` 步进 `1 ms`）
- **视觉反馈**：极简几何鼠标图标 + 从选中按键中心向外扩散的薄荷绿同心圆波纹（与图标风格一致）+ 状态胶囊呼吸动效
- **录制回放**：记录全局鼠标移动轨迹、点击与滚轮事件，自带迷你事件密度时间轴
- **全局热键与自定义**：无需聚焦窗口，使用 Windows 原生 `RegisterHotKey`（被占用时自动降级为 `pynput`）；支持在「高级设置」中自定义连点 / 录制 / 回放热键并实时生效
- **高级设置抽屉**：防检测随机延迟（`±ms`）、点击次数上限、坐标锁定（含 3 秒倒计时捕获）、回放循环次数（`0` 为无限）、自定义快捷键（配置自动保存至 `%APPDATA%\TickBeatClicker\settings.json`，不污染桌面）
- **系统托盘**：点击托盘图标可快速显示/隐藏窗口，右键菜单支持一键启停与退出

## 快捷键说明（默认）
可在右上角齿轮 **高级设置** 中随时修改，支持单键（如 `F1`–`F12`）或组合键（如 `Ctrl+F6`），修改后实时生效并同步更新按钮提示。

| 默认快捷键 | 功能 |
| :--- | :--- |
| **F6** | 开始 / 停止基础连点 |
| **F7** | 开始 / 停止鼠标轨迹录制 |
| **F8** | 开始 / 停止轨迹回放 |

### 点击间隔参考（ms 与 CPS 换算）
| 界面显示（间隔） | 换算成秒 | 每秒点击次数 (CPS) | 适合场景 |
| :--- | :--- | :--- | :--- |
| **1000 ms** | 1 秒 | 1 次/秒 | 慢速挂机、翻页、自动确认 |
| **500 ms** | 0.5 秒 | 2 次/秒 | 轻度重复点击 |
| **100 ms** | 0.1 秒 | 10 次/秒 | 默认推荐，手速快的人也就差不多这个速度 |
| **50 ms** | 0.05 秒 | 20 次/秒 | 比较猛的狂点（抢东西、快速跳过剧情） |
| **10 ms** | 0.01 秒 | 100 次/秒（理论） | 极速狂点 |

## 使用方式

### 方式一：直接运行免安装 Release（推荐）
前往本仓库的 **Releases** 页面下载对应版本，双击即可运行：
- 中文版：`TickBeatClicker_v1.0.2_CN.exe`
- 英文版：`TickBeatClicker_v1.0.2_EN.exe`

### 方式二：从源码运行
```powershell
pip install -r requirements.txt
python main.py
```
启动英文界面：
```powershell
python entry_en.py
```
或直接双击 `启动连点器.bat` 无控制台启动。

### 自行打包
```powershell
build_exe.bat
```
打包完成后会在 `release_output/` 中生成中英文两份单文件 `.exe`。

## 项目结构
```text
.
├── main.py                  # 中文版入口
├── entry_en.py              # 英文版入口
├── core/
│   ├── config.py            # 配置与资源路径解析
│   ├── i18n.py              # 中英文双语词表
│   ├── click_engine.py      # Windows SendInput 连点引擎
│   ├── recorder.py          # 鼠标轨迹录制与回放引擎
│   └── hotkeys.py           # 全局热键监听
├── ui/
│   ├── theme.py             # 色彩与字体 Token
│   ├── icons.py             # 1px 矢量图标按钮
│   ├── widgets.py           # 自定义几何组件与动效
│   └── main_window.py       # 主窗口与系统托盘
├── assets/
│   ├── icon.svg             # 纯矢量源图标
│   ├── icon.png             # 1024×1024 透明 PNG
│   └── icon.ico             # 多尺寸透明 Windows 图标 (256/128/64/48/32/16)
├── scripts/
│   └── generate_icon.py     # 矢量图标生成脚本
├── TickBeat连点器.spec      # 中文版 PyInstaller 配置
├── TickBeatClicker.spec     # 英文版 PyInstaller 配置
├── build_exe.bat            # 一键双语打包脚本
├── 启动连点器.bat            # 双击无控制台启动
└── requirements.txt
```

## 版本
- 当前版本：**v1.0.2**
  - 新增自定义快捷键（连点 / 录制 / 回放），实时生效并持久化到 `%APPDATA%\TickBeatClicker\settings.json`
  - 重做鼠标波纹动效为按键中心向外扩散的薄荷绿同心圆涟漪，严格对齐应用图标样式
  - 统一打包文件名规范为纯英文 `_CN.exe` / `_EN.exe`
