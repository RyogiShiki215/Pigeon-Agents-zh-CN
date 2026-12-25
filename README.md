<div align="center">

![Pigeon Agents 简体中文汉化](./src/banner.svg)

![Steam 1.015 · Build 3354](https://img.shields.io/badge/Steam-1.015_%C2%B7_Build_3354-3B6287?style=flat-square&logo=steam&logoColor=white)
![Windows x64](https://img.shields.io/badge/Windows-x64-297493?style=flat-square)
![语言 简体中文](https://img.shields.io/badge/%E8%AF%AD%E8%A8%80-%E7%AE%80%E4%BD%93%E4%B8%AD%E6%96%87-1E7E71?style=flat-square)
![作者 Ha.](https://img.shields.io/badge/%E4%BD%9C%E8%80%85-Ha.-B85A22?style=flat-square)

**[⬇ 下载 pigeon.exe](../../releases/latest/download/pigeon.exe)**　[所有版本](../../releases)　[反馈](../../issues/new)　[翻译表](./Pigeon_Agents_汉化与修改汇总.tsv)

</div>

## 🎮 安装汉化

**只需替换一个文件。** 适用于 Windows 64 位版 Pigeon Agents **1.015（Build 3354）**。

1. **下载**　从 [Releases](../../releases) 的 **Assets** 下载 `pigeon.exe`，无需下载源码。
2. **备份**　退出游戏。在 Steam 库右键点击游戏 → **管理 → 浏览本地文件**，将原版 `pigeon.exe` 备份到别处。
3. **替换**　把下载的 `pigeon.exe` 复制到游戏目录，覆盖同名文件，从 Steam 启动游戏。

<details>
<summary><strong>如何恢复原版？游戏更新后怎么办？</strong></summary>

退出游戏，将备份的 `pigeon.exe` 复制回游戏目录，覆盖同名文件即可。

如果 Steam 已更新游戏，请在游戏的 **属性 → 已安装文件** 中选择 **验证游戏文件的完整性**，恢复当前版本的原始文件。等 [Releases](../../releases) 发布对应版本的汉化后再替换。

</details>

<details>
<summary><strong>这版汉化改了哪些内容？</strong></summary>

汉化覆盖主菜单、设置、联机大厅、对局提示、计分板和回放等界面。针对中文显示，还调整了大厅按钮间距，修复了 Tab 计分板延迟列显示空白、快捷栏缺少数字 7 等问题。

主页左上角的版本号旁会显示汉化署名、免费禁售声明和仓库名。进入其他页面后声明隐藏。

[查看完整译文和界面修改对照](./Pigeon_Agents_汉化与修改汇总.tsv)

</details>

## 💬 问题反馈

遇到漏译、错译、文字重叠等问题，欢迎在 [Issues 提交反馈](../../issues/new)。

- **截图或照片**　尽量保留完整界面，记得遮住个人信息。
- **问题描述**　写明游戏版本、问题出现的位置和当时的操作。排版问题请附上分辨率和界面缩放比例。
- **建议（可选）**　可以写下更合适的译文或排版建议。

## 🛠️ 开发者指南

<details>
<summary><strong>查看源码与修改译文</strong></summary>

[源码目录](./src/) 包含文字替换、字体适配、界面布局和验证代码。[构建脚本](./rebuild.py) 负责从原版游戏生成汉化版并运行检查。

用支持 TSV 的编辑器打开[翻译与修改汇总表](./Pigeon_Agents_汉化与修改汇总.tsv)。按 UTF-8 读取，以制表符分列，各列按文本导入，以保留编号开头的零。

| 编号 | 内容 | 修改方式 |
| :--- | :--- | :--- |
| 0001–2836 | 英文原文与中文译文 | 编辑“中文译文”列，保留 `{}` 的数量和顺序、空格及 `\n` |
| M01–M15 | 界面修改前后对照 | 由脚本生成 |
| D001–D326 | 复用、组合和动态文案 | 按“来源或关联 ID”找到对应的数字词条进行修改 |

保存为 UTF-8 制表符分隔文件，保留原文件名，再按下方步骤构建。

</details>

<details>
<summary><strong>本地构建与离线验证</strong></summary>

### 准备环境

- Windows 64 位，已安装微软雅黑常规和粗体。
- [Python 3.11](https://www.python.org/downloads/windows/) 64 位版，安装时保留 Python Launcher 和 Tcl/Tk。
- [MinGW-w64](https://www.mingw-w64.org/downloads/)，目标为 `x86_64-w64-mingw32`。将工具链的 `bin` 目录加入 `PATH`。已测试 GCC 8.3.0 和 GNU ld 2.32。
- 未经修改的原版 `pigeon.exe`，版本为 1.015（Build 3354）。

### 构建

克隆仓库，或通过 **Code → Download ZIP** 下载并解压源码。在 `rebuild.py` 所在目录打开 PowerShell，首次构建前安装依赖。

```powershell
py -3.11 -m pip install pefile==2023.2.7 Pillow==12.3.0 fonttools==4.69.1 unicorn==2.1.4
```

运行构建脚本，依次选择原版 `pigeon.exe` 和用于保存汉化版的空文件夹。

```powershell
py -3.11 .\rebuild.py
```

脚本会核对原版文件、编入译文并运行离线检查。显示“构建完成”后，即可在输出目录找到汉化版 `pigeon.exe`。原游戏文件保持不变。

如果提示“文件校验不符”，请确认选择的是对应版本的原版文件。Steam 更新后的版本可能需要重新适配。

### 仅验证

运行以下命令后选择原版文件。脚本会在临时目录构建并验证，完成后不导出文件。

```powershell
py -3.11 .\rebuild.py --check
```

</details>

---

**Ha.** · 非官方玩家汉化 · 免费、非营利 · [非商业许可](./LICENSE)

欢迎免费使用和修改。分享时请保留署名和许可，修改版请注明改动。**禁止售卖、付费打包或通过分发获利。**

本项目使用 AI 辅助制作。游戏及原有素材的权利归原权利人所有。

因安装或使用本汉化对电脑造成的任何损害，作者不承担责任。
