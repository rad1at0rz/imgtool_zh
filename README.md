# IMG Tool 2.0 简体中文本地化源码（仅含汉化）

本仓库只包含 IMG Tool 2.0 的**简体中文本地化源码、翻译文本、中文说明与构建脚本**，不包含原版程序的源码、原版 `IMGTool.exe` 或从原版程序中提取的资源文件。构建时需要由使用者自行提供原版 `IMGTool.exe`。

- 汉化署名：rad1at0rz（见“关于”窗口与版本信息）
- 许可证：MIT（见 [LICENSE](LICENSE)）
- 原版程序版权：GTAGarage.com（详见 [NOTICE.md](NOTICE.md)）

## 汉化内容

- 主窗口菜单、右键菜单、列标题、状态栏计数与提示信息
- “关于”“选项”窗口及布局微调（选项窗口加宽、关于窗口加高以完整显示三行署名与版权行）
- 全部操作对话框与提示：打开、添加、提取、替换、删除、重命名、重建归档、查找、帮助、首次运行警告、错误提示等
- Delphi/VCL 标准对话框标题、按钮与常见运行时错误信息（`RT_STRING` 资源）
- 界面字体改为 `Microsoft YaHei UI`（`GB2312_CHARSET`），列表行高调整为 18 像素
- 独立翻译的中文 `ReadMe.txt`
- PE 版本信息资源（`RT_VERSION`）

版本信息资源字段：

| 字段 | 值 |
| --- | --- |
| FileDescription | IMG Tool 简体中文版 |
| ProductName | IMG Tool |
| CompanyName | GTAGarage.com & rad1at0rz |
| FileVersion | 2.0.0.0 |
| ProductVersion | 2.0.0.0 |
| LegalCopyright | © 2005 GTAGarage.com & rad1at0rz |
| OriginalFilename | IMGTool_zh_proto.exe |

## 目录结构

```text
.
├── build.py                      # 构建入口
├── requirements.txt              # Python 依赖（pefile）
├── assets/
│   └── ReadMe.txt                # 中文 ReadMe.txt
├── docs/
│   └── translation_notes.md      # 汉化实现说明
├── imgtool_zh/
│   ├── __init__.py
│   ├── builder.py                # 窗体/资源/字符串修补、版本信息与 UPX 打包流程
│   ├── dfm.py                    # Delphi TPF0 二进制窗体解析与写回
│   └── translations.py           # 全部汉化文本与版本信息
├── scripts/
│   └── fetch_tools.py            # 下载 UPX / rcedit 到 .tools/（不入库）
├── LICENSE                       # MIT 许可证
├── NOTICE.md                     # 版权与声明
└── README.md
```

`.tools/`、`dist/`、`__pycache__/` 及任何 `.exe` 均被 `.gitignore` 忽略，不会进入版本库。

## 环境要求

- Windows 10/11（x64）
- Python 3.10+（开发时使用 Python 3.14）
- Python 包：`pefile==2024.8.26`
- 第三方工具（不随仓库分发，可由脚本自动下载并校验 SHA-256）：
  - UPX 5.0.2 win64
  - rcedit 2.0.0 x64
- 原版 IMG Tool 2.0 的 `IMGTool.exe`（UPX 压缩版或已脱壳版均可；本仓库不提供）

## 快速开始

在仓库根目录打开 PowerShell：

```powershell
python -m pip install -r requirements.txt
```

```powershell
python scripts/fetch_tools.py
```

```powershell
python build.py --original "C:\path\to\原版\IMGTool.exe" --out dist
```

构建完成后输出：

- `dist\IMGTool.exe`：简体中文版（已写入版本信息，UPX `-9` 压缩）
- `dist\ReadMe.txt`：中文说明文件

使用上述指定版本的 UPX 与 rcedit 时，产物应为 244,224 字节，SHA-256 为：

```text
c15a2857a61d96d785eb670b35b8c77cb164d57011d13d809b9c126a877bacd0
```

可选参数：

- `--upx PATH` / `--rcedit PATH`：手动指定工具路径（默认使用 `.tools/` 下的文件或 `PATH` 中的命令）
- `--no-compress`：跳过 UPX 压缩（仅用于调试）
- `--readme PATH`：指定随成品输出的 ReadMe 文件

## 构建流程

1. 复制原版 `IMGTool.exe`；若检测到 `UPX0`/`UPX1` 节，则执行 `upx -d` 脱壳。
2. 用 rcedit 把版本信息资源写入脱壳后的原版映像。
3. 重建 `TFMABOUT`、`TFMOPTIONS`、`TFMMAIN` 三个 Delphi 窗体资源与指定的 `RT_STRING` 资源表；把英文 `AnsiString`/`PChar` 字符串常量重定位到新增的 `.zh` 节并修补所有绝对地址引用。
4. 用 `upx -9` 压缩并用 `upx -t` 校验。
5. 输出 `IMGTool.exe` 与 `ReadMe.txt`。

> 注意：rcedit 必须在第 3 步之前对脱壳原版执行。若对已生成 `.zh` 节的映像运行 rcedit，它会压缩节布局并移动 `.zh` 的 RVA，使重定位后的字符串指针失效。

## 修改汉化文本

- 程序内字符串、菜单标题、VCL 资源表文本、版本信息：编辑 `imgtool_zh/translations.py`
- 窗体布局（字体、窗口尺寸、控件位置）：编辑 `imgtool_zh/builder.py` 中的窗体汉化函数

修改后重新运行 `python build.py --original ...` 即可。

## 许可证

除另有说明外，本仓库中由汉化作者原创的源码、文档与翻译文本采用 [MIT 许可证](LICENSE) 授权：

- Copyright (c) 2026 rad1at0rz
- SPDX-License-Identifier: `MIT`

该许可证仅覆盖本仓库中原创的汉化脚本、文档与翻译内容；IMG Tool 2.0 原版程序及其原始文本、资源的版权仍归 GTAGarage.com 所有，不在本许可证授权范围内。详见 [NOTICE.md](NOTICE.md)。

## 版权与声明

请阅读 [NOTICE.md](NOTICE.md)。本仓库不包含、不分发原版程序及其源码；原版程序及相关权利归 GTAGarage.com 所有。
