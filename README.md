# IMG Tool 2.0 简体中文本地化

本项目是 **IMG Tool 2.0** 的简体中文本地化源码仓库，包含界面翻译、中文说明文件以及可复现的构建脚本。

> **重要说明**
> - 本仓库**只包含汉化相关源码与文本**，不包含原版程序源代码、原版 `IMGTool.exe`，也不包含从原版程序中提取的资源文件。
> - 仓库**不提供可直接运行的成品**。构建前请自备合法取得的原版 IMG Tool 2.0（`IMGTool.exe`）。
> - 原版程序版权归 GTAGarage.com 所有，详见 [NOTICE.md](NOTICE.md)。

## 汉化内容

- 主窗口菜单、右键菜单、列标题、状态栏计数与提示信息
- “关于”“选项”窗口，以及中文显示所需的布局微调
- 操作对话框与提示：打开、添加、提取、替换、删除、重命名、重建归档、查找、帮助、首次运行警告、错误提示等
- Delphi/VCL 标准对话框标题、按钮与常见运行时错误信息
- 界面字体调整为 `Microsoft YaHei UI`（`GB2312_CHARSET`）
- 完整翻译的中文 `ReadMe.txt`

## 环境要求

- Windows 10/11（x64）
- Python 3.10 及以上
- 原版 IMG Tool 2.0 的 `IMGTool.exe`（UPX 压缩版或已脱壳版均可）
- 构建工具（不随仓库分发，可一键下载并校验）：
  - [UPX](https://upx.github.io/) 5.0.2 win64
  - [rcedit](https://github.com/electron/rcedit) 2.0.0 x64

Python 依赖见 [requirements.txt](requirements.txt)（`pefile==2024.8.26`）。

## 快速开始

在仓库根目录打开 PowerShell，依次执行：

```powershell
python -m pip install -r requirements.txt
```

```powershell
python scripts/fetch_tools.py
```

```powershell
python build.py --original "C:\path\to\IMGTool.exe" --out dist
```

其中 `--original` 指向**原版** `IMGTool.exe`。构建完成后会生成：

- `dist\IMGTool.exe`：简体中文版（已写入版本信息，并经 UPX 压缩）
- `dist\ReadMe.txt`：中文说明文件

> 构建产物取决于所提供的原版程序及工具版本，请以实际构建结果为准。

### 命令行参数

| 参数 | 说明 |
| --- | --- |
| `--original PATH` | 原版 `IMGTool.exe` 路径（必填） |
| `--out DIR` | 输出目录，默认 `dist` |
| `--upx PATH` | 指定 `upx` 可执行文件路径（默认使用 `.tools/` 或 `PATH`） |
| `--rcedit PATH` | 指定 `rcedit` 可执行文件路径（默认使用 `.tools/` 或 `PATH`） |
| `--readme PATH` | 指定随成品输出的 ReadMe 文件，默认 `assets/ReadMe.txt` |
| `--no-compress` | 跳过 UPX 压缩（仅用于调试） |

## 使用提示

- 修改或替换文件前请先备份原版程序及 IMG 归档。
- 支持直接传入原版 UPX 压缩包或已脱壳的原版程序，脚本会自动识别。
- 请勿传入已经汉化过的 `IMGTool.exe`；脚本检测到汉化节 `.zh` 时会报错并退出。

## 项目结构

```text
.
├── build.py                      # 构建入口
├── requirements.txt              # Python 依赖
├── assets/
│   └── ReadMe.txt                # 中文 ReadMe.txt
├── docs/
│   └── translation_notes.md      # 汉化实现与验证说明
├── imgtool_zh/
│   ├── __init__.py
│   ├── builder.py                # 资源/字符串修补、版本信息与 UPX 打包流程
│   ├── dfm.py                    # Delphi TPF0 二进制窗体解析与写回
│   └── translations.py           # 汉化文本与版本信息
├── scripts/
│   └── fetch_tools.py            # 下载 UPX / rcedit 到 .tools/
├── LICENSE                       # MIT 许可证
├── NOTICE.md                     # 版权与声明
└── README.md
```

## 构建流程

1. 复制原版 `IMGTool.exe`；若检测到 `UPX0` / `UPX1` 节，先执行 `upx -d` 脱壳。
2. 使用 rcedit 将版本信息资源写入脱壳后的原版映像。
3. 重建 `TFMABOUT`、`TFMOPTIONS`、`TFMMAIN` 窗体资源及指定的 `RT_STRING` 资源表，并将英文 `AnsiString` / `PChar` 字符串常量重定位到新增的 `.zh` 节。
4. 使用 `upx -9` 压缩，并通过 `upx -t` 校验。
5. 输出 `IMGTool.exe` 与 `ReadMe.txt`。

> **注意**：rcedit 必须在第 3 步之前运行。对已包含 `.zh` 节的映像再次运行 rcedit 会移动节地址，导致重定位后的字符串指针失效。

更详细的技术说明见 [docs/translation_notes.md](docs/translation_notes.md)。

## 自定义翻译

- 修改程序内字符串、菜单标题、VCL 资源表文本、版本信息：编辑 `imgtool_zh/translations.py`
- 修改窗体布局（字体、窗口尺寸、控件位置）：编辑 `imgtool_zh/builder.py`

修改后重新运行 `python build.py --original ...` 即可。

## 常见问题

**Q：提示“找不到构建工具：upx, rcedit”？**
A：先在仓库根目录运行 `python scripts/fetch_tools.py`，或通过 `--upx` / `--rcedit` 指定已安装的工具路径。

**Q：`fetch_tools.py` 下载失败怎么办？**
A：请检查网络连接；也可以手动下载 UPX 5.0.2 win64 与 rcedit 2.0.0 x64，放到 `.tools/` 对应位置后重新构建。

**Q：提示“输入文件已经包含汉化节 .zh”？**
A：说明传入的是已经汉化过的程序。请改用原版 `IMGTool.exe` 作为 `--original` 参数。

**Q：构建提示 UPX 脱壳失败？**
A：请确认传入的是完整的原版 `IMGTool.exe`，且文件未被其他程序占用。

## 致谢与版权

- 原版 IMG Tool 2.0：© 2005 GTAGarage.com（原程序作者：Spooky；启动画面：illspirit）
- 简体中文汉化：rad1at0rz
- 构建工具：UPX（GPL v2+ 及特别例外）、rcedit（MIT）、pefile（MIT）

## 许可证

除另有说明外，本仓库中由汉化作者原创的源码、文档与翻译内容采用 [MIT 许可证](LICENSE) 授权：

- Copyright (c) 2026 rad1at0rz
- SPDX-License-Identifier: `MIT`

该许可证仅覆盖本仓库中原创的汉化脚本、文档与翻译内容；IMG Tool 2.0 原版程序及其原始文本、资源的版权仍归 GTAGarage.com 所有，不在本许可证授权范围内。完整声明请阅读 [NOTICE.md](NOTICE.md)。
