<div align="center">

<img src="https://cdn.jsdelivr.net/gh/yijuecun/PortProcessManager@main/assets/icon.png" width="110" alt="logo">

# 进程端口管家 · Port Process Manager

**输入端口号或程序名 → 定位 PID → 一键结束进程**

一个不到 30 MB 的 Windows 小工具，不用装 Python、不用装依赖，双击就能用。

[![Platform](https://img.shields.io/badge/Platform-Windows%2010%20%7C%2011-0078D6?logo=windows&logoColor=white)](#)
[![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB?logo=python&logoColor=white)](#)
[![GUI](https://img.shields.io/badge/GUI-tkinter-4B8BBE?logo=python&logoColor=white)](#)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Stars](https://img.shields.io/github/stars/yijuecun/PortProcessManager?style=flat&logo=github)](https://github.com/yijuecun/PortProcessManager/stargazers)

[功能特性](#-功能特性) · [界面预览](#-界面预览) · [快速开始](#-快速开始) · [使用说明](#-使用说明) · [工作原理](#-工作原理) · [常见问题](#-常见问题)

</div>

---

## 📖 这是什么

排查问题时经常遇到这种情况：**"8080 端口被谁占了？"**、**"这个卡死的程序到底是哪个进程？"**
然后你打开 cmd，敲 `netstat -ano | findstr :8080`，记下 PID，再敲 `tasklist | findstr 12345`，
最后 `taskkill /PID 12345 /F` —— 三条命令、来回翻。

这个工具把这一串操作变成一个界面：**输入 → 查询 → 点「停止」**。

和前两类常见做法相比：

| 方案 | 能不能做按钮 | 依赖 | 结论 |
|---|---|---|---|
| 纯 BAT 脚本 | ❌ 只能 `choice` 菜单 | 无 | 做不出"每行一个按钮" |
| BAT + 内嵌 PowerShell WinForms | 勉强 | 无 | 引号转义地狱，难维护 |
| **Python + tkinter（本项目）** | ✅ | 标准库自带 | 代码干净、界面可控、可打包成 exe |

---

## ✨ 功能特性

- **三种查法，一个输入框**
  - 端口号：`3306` → 谁在监听这个端口
  - 程序名：`chrome`、`微信`、`java`、`node` → 模糊匹配
  - PID：`9428` → 直接定位
- **每行一个「停止」按钮**，点击后 `taskkill /T /F` 结束进程树（连同子进程）
- **信息足够排查问题**：程序名、PID、占用端口、内存、完整路径
- **管理员提权**：普通权限杀不掉的进程，一键「以管理员身份重启」
- **防手滑保护**：系统关键进程直接拒杀，结束前必须二次确认
- **结果实时刷新**：停止成功后列表自动重查
- **细节到位**：高 DPI 自适应、鼠标悬停高亮、滚轮滚动、F5 刷新、路径过长自动省略

---

## 📸 界面预览

### 按端口查询

输入 `3306`，直接找到占用该端口的 `mysqld.exe`，同时列出它监听的多个端口：

![按端口查询](https://cdn.jsdelivr.net/gh/yijuecun/PortProcessManager@main/assets/preview-port.png)

### 按程序名查询

输入 `node`，会把进程名、安装路径、**命令行**、窗口标题里命中的进程全部列出来——
所以 `java`、`python`、`node` 这类"命令行启动"的程序也能查到：

![按程序名查询](https://cdn.jsdelivr.net/gh/yijuecun/PortProcessManager@main/assets/preview-list.png)

---

## 🚀 快速开始

### 方式一：直接用（推荐）

1. 到 [Releases](https://github.com/yijuecun/PortProcessManager/releases) 下载 `进程端口管家.exe`
2. 双击运行，无需安装、无需 Python

> Releases 里暂时还没有 exe 的话，用方式三从源码运行，或用方式四一键打包（约 1 分钟）。

### 方式二：安装到本机

把 `进程端口管家.exe` 和 `packaging/` 里的脚本放一起，双击 `一键安装.bat`：

- 安装到 `%LOCALAPPDATA%\Programs\ProcPortManager`
- 自动创建**桌面**和**开始菜单**快捷方式
- 不需要管理员权限，卸载同样干净（安装目录里的 `卸载.bat`）

### 方式三：从源码运行

```bash
git clone https://github.com/yijuecun/PortProcessManager.git
cd PortProcessManager
python src/ProcPortManager.py
```

只用到标准库 `tkinter`、`subprocess`、`json`、`re`，**不需要 pip install 任何东西**。
（Python 3.8+，Windows 自带 tkinter）

### 方式四：自己打包 exe

```bash
cd packaging
build.bat
```

产物在 `dist\ProcPortManager.exe`（单文件，约 29 MB，PyInstaller `--onefile --windowed`）。

---

## 🕹 使用说明

| 输入 | 含义 | 匹配方式 |
|---|---|---|
| `3306` | 端口号 | 优先匹配 TCP `LISTENING`；没有则退化为"任意连接涉及该端口"；再没有则当 PID 查 |
| `9428` | PID | 直接定位该进程 |
| `chrome` | 程序名 | 进程名 / 完整路径 / 命令行 / 窗口标题，不区分大小写，支持子串 |
| `微信.exe` | 程序名（带后缀） | 自动去掉 `.exe` 后缀再匹配 |

**键盘**：`Enter` 查询 · `F5` 刷新

**操作**：列表每行右侧的红色「停止」按钮 → 弹确认框 → 确认后结束进程并自动刷新

---

## 🔬 工作原理

```mermaid
flowchart LR
    A["输入：端口 / 程序名 / PID"] --> B{"纯数字？"}
    B -- 是 --> C["netstat -ano<br/>优先 LISTENING"]
    B -- 否 --> D["WMI 枚举进程<br/>名称/路径/命令行/窗口标题"]
    C --> E["聚合结果"]
    D --> E
    E --> F["列表展示<br/>每行一个停止按钮"]
    F --> G{"二次确认"}
    G -- 确认 --> H["taskkill /PID x /T /F"]
    G -- 取消 --> F
    H --> F
```

几个实现上的选择：

| 环节 | 做法 | 为什么 |
|---|---|---|
| 进程枚举 | `Get-CimInstance Win32_Process` | 比 `tasklist` 多出**命令行**和**可执行路径**，能匹配 `java -jar xx.jar` 这类进程 |
| 端口枚举 | 解析 `netstat -ano` | 快、无依赖；区分 TCP `LISTENING` 与已建立连接，避免搜 443 时刷出一堆浏览器进程 |
| 进程结束 | `taskkill /PID x /T /F` | `/T` 连带子进程，避免"杀不干净" |
| 界面 | tkinter + Canvas 自绘列表 | 标准库自带，打包体积可控；用 Canvas 内嵌 Frame 实现"每行一个按钮 + 滚动" |
| 提权 | `ShellExecuteW(..., "runas", ...)` | 触发标准 UAC 流程，不需要常驻服务 |

---

## 🛡 安全设计

结束进程是不可逆操作，所以工具做了几道防线：

- **黑名单硬拦截**：`System`、`csrss.exe`、`winlogon.exe`、`lsass.exe`、`services.exe` 等系统核心进程直接拒绝
- **不能杀自己**：拒绝结束本工具自身进程
- **关键进程额外警告**：如结束当前 AI 助手主程序会提示"会话将中断"
- **每次都要确认**：不提供"静默结束"开关
- **不做静默自动化**：没有命令行批处理接口，避免被脚本误用

> ⚠️ 请仍然注意：结束数据库、编译、下载等进程可能导致数据丢失。确认框里的提示不是摆设。

---

## 📁 目录结构

```
PortProcessManager/
├── src/
│   └── ProcPortManager.py     # 主程序（约 500 行，单文件）
├── packaging/
│   ├── build.bat              # PyInstaller 打包脚本
│   ├── install.ps1            # 安装逻辑（复制 + 建快捷方式）
│   ├── uninstall.ps1          # 卸载逻辑
│   ├── 一键安装.bat            # 双击安装（纯 ASCII，调用 install.ps1）
│   └── 卸载.bat                # 双击卸载
├── assets/
│   ├── app.ico                # 应用图标
│   ├── icon.png
│   ├── preview-port.png
│   └── preview-list.png
├── README.md
└── LICENSE
```

> 为什么 `.bat` 是纯 ASCII 的？因为 cmd 解析 UTF-8 批处理时会出现**字节偏移错位**
> （典型症状：`'st' 不是内部或外部命令`）。所以中文提示全部放在 `.ps1` 里，bat 只负责调用。

---

## ❓ 常见问题

<details>
<summary><b>查询有点慢？</b></summary>

首次查询要启动 PowerShell 枚举全部进程（约 1–3 秒），属于正常现象。
工具刻意不做后台常驻，用完即走，不占内存。
</details>

<details>
<summary><b>路径显示"无法读取路径"？</b></summary>

该进程属于系统或其他用户，读取 `ExecutablePath` 需要管理员权限。
这不影响停止操作，点「以管理员身份重启」即可看到完整路径。
</details>

<details>
<summary><b>提示"拒绝访问"杀不掉？</b></summary>

该进程受保护（Windows 服务、驱动、安全软件）。
换管理员权限再试；若仍失败，说明它带反篡改保护，需要在对应软件里关闭。
</details>

<details>
<summary><b>搜 443 出来一堆进程？</b></summary>

`443` 会有大量"已建立连接"。工具优先只返回 `LISTENING` 的进程；
只有在没有任何监听时才退化为列出所有相关连接。
</details>

<details>
<summary><b>支持 macOS / Linux 吗？</b></summary>

不支持。核心依赖 `netstat -ano`、`taskkill`、`WMI`、`tkinter` 的 Windows 行为。
Linux 下 `lsof -i:端口` / `ss -lptn` 已经够用了。
</details>

<details>
<summary><b>会不会被杀毒软件报毒？</b></summary>

PyInstaller 单文件打包的通用误报，加上"结束进程"这个行为本身敏感。
源码完全公开（500 行，无网络请求、无注册表写入），可自行审阅或从源码运行。
</details>

---

## 🗺 Roadmap

- [ ] 常驻托盘，监控指定端口被占用时弹出提醒
- [ ] 显示 CPU 占用、启动时间、父进程
- [ ] 记住上次查询 / 历史记录下拉
- [ ] 深色模式
- [ ] 内核驱动级进程结束（部分反篡改进程）

---

## 🤝 贡献

欢迎提 Issue 和 PR：

```bash
git clone https://github.com/yijuecun/PortProcessManager.git
cd PortProcessManager
python src/ProcPortManager.py     # 直接跑，改完就能看效果
```

代码风格：单文件、无第三方依赖、中文注释。改动前请先开 Issue 说明场景。

---

## 📄 License

[MIT](LICENSE) © 2026 yijuecun

第三方组件：图形界面使用 Python 标准库 `tkinter`；打包工具为 [PyInstaller](https://pyinstaller.org/)（GPL with exception，允许打包闭源程序）。
