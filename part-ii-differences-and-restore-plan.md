# Touhou FDF Part II 解包差异与工程还原方案

本文档记录 `/Users/happyelements/crack/Touhou FDF Part II` 相对于 Part III 的资源格式差异、解包方案和工程重建计划。

> 适用范围：仅限已授权的本地研究、维护、兼容性验证、资源恢复或工程还原。不要分发第三方版权资源、解密素材或反编译源码。

## 1. 包体概况

Part II 原始目录：

```text
/Users/happyelements/crack/Touhou FDF Part II
```

核心文件：

```text
THMHJ.exe
THMHJ.exe.config
custom.exe
custom.ini
Content/
Replay/
Microsoft.Xna.Framework*.dll
SDL2-CS.dll
SDL2.dll
steam_api.dll
XnaNative.dll
xinput1_3.dll
```

`THMHJ.exe` 类型：

```text
PE32 executable (GUI) Intel 80386 Mono/.Net assembly, for MS Windows
```

即：32 位 Windows .NET/XNA/MonoGame 程序。

`Content/` 大小约：

```text
399M
```

资源扩展名统计：

```text
1122 xna
461  dat
205  xnb
14   rpy
12   dll
3    vdf
2    txt
2    exe
1    ini
1    config
1    bat
```

## 2. 与 Part III 的主要差异

| 项目 | Part II | Part III |
|---|---|---|
| exe 架构 | PE32 x86 .NET | PE32+ x64 .NET |
| 框架依赖 | 旧 XNA/MonoGame DLL，`Microsoft.Xna.Framework*.dll` 拆分较多 | MonoGame.Framework + SharpDX/FFmpeg/Steamworks 新组合 |
| Music | XACT 三件套，原文件明文可加载 | `.xna` 经 XOR 后得到 OGG |
| Sound | XACT 三件套，原文件明文可加载 | XACT 三件套，但包体结构较新 |
| Graphics | 3DES 后多为 PNG | 3DES 后 PNG/DDS |
| Data `.xna` | 3DES 后文本/二进制 | 3DES 后文本/二进制 |
| Data `.dat` | 3DES 后多为 PNG | 3DES 后 PNG/DDS 或贴图数据 |
| Replay `.rpy` | 3DES | 3DES |
| keys | 与 Part III 相同 | 与 Part II 相同 |
| 运行位数 | x86/32-bit | x64/64-bit |

最关键差异：

```text
Part II 的 Content/Music/*.xna 和 Content/Sound/*.xna 不是 Part III 的 type 1 XOR OGG，
而是 XNA/XACT 音频文件，应该直接复制/改扩展名识别。
```

## 3. Part II 解密 key

从 `THMHJ.Cry` IL 静态数组恢复到 4 组 key，和 Part III 一致：

```text
type 0:
CA 90 D8 D3 BC D6 F4 B4 AE C2 BC 65 28 16 BD B7

type 1:
3D 58 7B 47 60 EC F2 98 32 2A D5 05 AB 9C AF BE

type 2:
4D 3C 3F 50 12 3A 45 77 89 8C 75 8F 7E 9E 11 87

type 3:
F2 A5 29 84 E7 96 94 23 DC 50 CC E9 24 AE FB 4D
```

## 4. Part II 资源规则

### 4.1 Graphics

路径：

```text
Content/Graphics/**/*.xna
```

规则：

```text
type 0
TripleDES ECB PKCS7
```

解密后常见格式：

```text
PNG
```

样例：

```text
Content/Graphics/Button/begin1.xna   -> Content/Graphics/Button/begin1.png
Content/Graphics/Button/crapwise.xna -> Content/Graphics/Button/crapwise.png
```

### 4.2 Data `.xna`

路径：

```text
Content/Data/*.xna
```

规则：

```text
type 2
TripleDES ECB PKCS7
```

解密后常见格式：

```text
ASCII/UTF-8 文本脚本
BinaryFormatter 二进制数据
```

样例：

```text
Content/Data/101.xna -> Content/Data/101.txt
Content/Data/0.xna   -> Content/Data/0.txt
Content/Data/4.xna   -> Content/Data/4.bin
```

### 4.3 Data `.dat`

路径：

```text
Content/Data/*.dat
```

规则：

```text
type 0
TripleDES ECB PKCS7
```

解密后常见格式：

```text
PNG
```

样例：

```text
Content/Data/b111.dat -> Content/Data/b111.png
```

### 4.4 Music

路径：

```text
Content/Music/00.xna
Content/Music/01.xna
Content/Music/02.xna
Content/Music/03.xna
```

`00.xna` 是音乐记录/进度数据：

```text
Content/Music/00.xna -> type 2 -> text
```

解密后样例：

```text
Fantasy Danmaku Festival
16
```

`01.xna`、`02.xna`、`03.xna` 是 XACT 三件套，不需要解密：

```text
01.xna -> XGSF -> .xgs  AudioEngine settings
02.xna -> WBND -> .xwb  WaveBank
03.xna -> SDBK -> .xsb  SoundBank
```

代码中 `THMHJ.Music.Init()` 直接加载：

```text
AudioEngine("Content/Music/01.xna")
WaveBank(AE, "Content/Music/02.xna", ...)
SoundBank(AE, "Content/Music/03.xna")
```

### 4.5 Sound

路径：

```text
Content/Sound/01.xna
Content/Sound/02.xna
Content/Sound/03.xna
```

也是 XACT 三件套，不需要解密：

```text
01.xna -> XGSF -> .xgs
02.xna -> WBND -> .xwb
03.xna -> SDBK -> .xsb
```

### 4.6 Replay

路径：

```text
Replay/*.rpy
```

规则：

```text
type 3
TripleDES ECB PKCS7
```

## 5. Part II 解包工具

已创建工具：

```text
/Users/happyelements/crack/Touhou FDF Part II/thmhj2_resource_exporter.py
```

### 5.1 单文件导出

图像：

```bash
python3 thmhj2_resource_exporter.py \
  --root "." \
  --out "/tmp/thmhj2_export" \
  --input "Content/Graphics/Button/begin1.xna"
```

脚本：

```bash
python3 thmhj2_resource_exporter.py \
  --root "." \
  --out "/tmp/thmhj2_export" \
  --input "Content/Data/101.xna"
```

`.dat` 贴图：

```bash
python3 thmhj2_resource_exporter.py \
  --root "." \
  --out "/tmp/thmhj2_export" \
  --input "Content/Data/b111.dat"
```

Music 三件套：

```bash
python3 thmhj2_resource_exporter.py \
  --root "." \
  --out "/tmp/thmhj2_export" \
  --input "Content/Music/01.xna" \
  --input "Content/Music/02.xna" \
  --input "Content/Music/03.xna"
```

### 5.2 批量导出

导出全部 Content：

```bash
python3 thmhj2_resource_exporter.py \
  --root "." \
  --out "/tmp/thmhj2_export_all" \
  --input "Content" \
  --recursive \
  --copy-plain
```

### 5.3 输出路径规则

默认：

```text
--extension-mode replace
```

示例：

```text
Content/Graphics/Button/begin1.xna -> Content/Graphics/Button/begin1.png
Content/Data/101.xna               -> Content/Data/101.txt
Content/Data/b111.dat              -> Content/Data/b111.png
Content/Music/01.xna               -> Content/Music/01.xgs
Content/Music/02.xna               -> Content/Music/02.xwb
Content/Music/03.xna               -> Content/Music/03.xsb
```

## 6. 工程重建方案

目标：和 Part III 一样，重建一个独立可读、可搜索、尽量可编译的工程骨架。

推荐新目录：

```text
/Users/happyelements/crack/THMHJ.PartII.Restored
```

建议结构：

```text
THMHJ.PartII.Restored/
  THMHJ.PartII.Restored.sln
  src-decompiled-raw/
  src/
    THMHJ/
  external/
    managed/
    native/
  tools/
    thmhj2_resource_exporter.py
  docs/
    part-ii-differences-and-restore-plan.md
    baseline.md
    build-notes.md
    known-limitations.md
```

### 6.1 依赖复制策略

Part II 是 32 位程序，依赖应保持原始 DLL，不急于 NuGet 化。

managed/native 依赖包括：

```text
Microsoft.Xna.Framework.dll
Microsoft.Xna.Framework.Game.dll
Microsoft.Xna.Framework.GamerServices.dll
Microsoft.Xna.Framework.Graphics.dll
Microsoft.Xna.Framework.Input.Touch.dll
Microsoft.Xna.Framework.Xact.dll
SDL2-CS.dll
sdkencryptedappticket.dll
steam_api.dll
XnaNative.dll
xinput1_3.dll
```

还要保留：

```text
THMHJ.exe.config
custom.ini
custom.exe
WatchCrash.bat
Content/
Replay/
```

### 6.2 反编译

使用 ILSpy CLI：

```bash
/Users/happyelements/.dotnet/tools/ilspycmd \
  -p \
  -o "/Users/happyelements/crack/THMHJ.PartII.Restored/src-decompiled-raw" \
  "/Users/happyelements/crack/Touhou FDF Part II/THMHJ.exe"
```

### 6.3 项目配置预期

因为 Part II 是 PE32 x86，优先：

```text
TargetFramework: net40 / net45 / net472 视 ILSpy 输出和引用情况调整
OutputType: WinExe
PlatformTarget: x86
Prefer32Bit: true 或固定 x86
UseWindowsForms: true 如代码需要
```

第一阶段优先保留 ILSpy 导出的项目配置，仅修正 HintPath 到 `external/managed`。

### 6.4 编译风险

Part II 可能比 Part III 更依赖旧 XNA 4.0 DLL，风险点包括：

- `Microsoft.Xna.Framework.*` 拆分 DLL 的引用关系。
- x86 native DLL：`steam_api.dll`、`XnaNative.dll`、`xinput1_3.dll`。
- 旧式 XACT 音频类：`AudioEngine`、`WaveBank`、`SoundBank`。
- ILSpy 可能生成较新的 C# 语法，需要降级到目标框架兼容写法。
- macOS 可做静态构建尝试，但 Windows x86 才能验证运行。

### 6.5 Runtime Content 策略

运行时不要把导出的 `.png/.txt/.xgs/.xwb/.xsb` 替换回原 `Content/`。

原游戏代码期望读取原始路径：

```text
Content/Music/01.xna
Content/Music/02.xna
Content/Music/03.xna
Content/Sound/01.xna
Content/Sound/02.xna
Content/Sound/03.xna
```

这些虽然实际是 XACT 文件，但扩展名仍是 `.xna`，代码按 `.xna` 加载。

## 7. Windows 测试注意事项

Part II 使用 32 位 Steam API：

```text
steam_api.dll
```

如果直接运行还原输出目录中的 exe，可能需要在 exe 同级创建：

```text
steam_appid.txt
```

app id 需要从反编译的 `SteamManager` 或 Steam 包信息确认；不要沿用 Part III 的 `2877170`，除非代码确认一致。

运行测试环境建议：

```text
Windows x86/x64 均可，但进程为 x86
安装 DirectX/XNA 相关运行时
Steam 客户端运行并登录
exe 同级保留 Content、Replay、native DLL
```

## 8. 当前验证状态

已完成：

- Part II 目录结构分析。
- `THMHJ.Cry` IL 分析。
- key 恢复并确认与 Part III 一致。
- Graphics `.xna` 样本解密为 PNG。
- Data `.xna` 样本解密为文本。
- Data `.dat` 样本解密为 PNG。
- Music/Sound XACT 文件头识别。
- 创建并验证 `thmhj2_resource_exporter.py`。

样本导出位置：

```text
/tmp/thmhj2_export_test
```

工具位置：

```text
/Users/happyelements/crack/Touhou FDF Part II/thmhj2_resource_exporter.py
```

下一步：

```text
创建 /Users/happyelements/crack/THMHJ.PartII.Restored
反编译 THMHJ.exe
修正工程引用
尝试编译
准备 Windows x86 运行输出目录
```
