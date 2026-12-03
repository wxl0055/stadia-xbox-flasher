# Stadia Xbox Flasher

Stadia Xbox 手柄的 Windows GUI 刷机工具（宿主端）。

> **重要：这是 UI/原型版本。**
> 真实 USB/SDP 后端尚未接入：设备检测、刷入、熔断目前都不会操作硬件。
> 工具**不附带任何固件**，只带签名清单和校验逻辑。

## 功能

- 设备状态面板：连接、熔断状态、内部固件类型、版本（后端接入前为占位）
- 浏览 `.bin`，按签名清单校验大小和 SHA-256
- 固件匹配且设备已连接时，「刷入固件」才可用
- 熔断按钮按设备熔断状态和风险确认门禁
- 不包含固件；`manifest/` 只有允许版本的元数据和签名

## 下载

Windows x64：[下载 StadiaXboxFlasher.zip](https://github.com/wxl0055/stadia-xbox-flasher/releases/download/v0.1.0/StadiaXboxFlasher.zip)，解压后运行 `StadiaXboxFlasher.exe`。

`StadiaXboxFlasher.exe` 必须和同目录的 `manifest`、`assets`、DLL 依赖放在一起，不能只拷 exe。

## 从源码运行

```powershell
python -m pip install -r requirements.txt
python app.py
```

测试：

```powershell
python -m unittest discover -s tests -v
```

## 进入刷机模式

1. 拔掉 USB，按住 **Stadia 键**（手柄正下方、带 Wi-Fi 标志的圆键）10 秒，直到灯全灭。
2. 松手，等 5 秒。
3. 按住 **菜单键「···」**（十字键右上方，椭圆三点键，不是右侧「≡」）不放，插上 USB。
4. 松开菜单键，**同时按住** 菜单键「···」+ **助理键**（菜单键下方、圆形四色点）+ **A** + **Y**。
5. 设备管理器出现 `1FC9:0135`（SP Blank RT Family）。
6. 回到工具点「刷新设备状态」。

当前版本还没有实现 `1FC9:0135` 探测，所以第 6 步仍会显示未连接。

## 固件

- v1：<https://github.com/wxl0055/stadia-xbox-controller-firmware>
- v2.0 / v2.3 不由本仓库分发；请使用你自己持有的固件。
- 工具只接受签名清单内、大小和 SHA-256 匹配的固件；其他文件直接拒绝。
- 本仓库不包含任何 `.bin` 固件或固件加密包。

## 构建 EXE

需要 Python 3.10+、Nuitka 和 MinGW：

```powershell
python -m pip install -r requirements.txt nuitka
python -m nuitka --standalone --enable-plugin=tk-inter --windows-console-mode=disable `
  --windows-icon-from-ico=assets/app.ico `
  --include-data-dir=manifest=manifest --include-data-dir=assets=assets `
  --output-filename=StadiaXboxFlasher.exe app.py
```

## 免责声明

本工具仅供**个人研究学习**使用，**严禁商用、转售或用于商业改装**。

刷机、熔断均有风险：可能导致设备无法启动、功能异常或永久损坏；熔断不可逆。使用本工具即表示你自行承担全部后果，作者不提供任何明示或暗示的担保，也不承担任何直接或间接损失。

本项目与 Google、Microsoft、Xbox 及其关联公司无隶属或授权关系；相关商标归各自所有者。仓库不包含原厂固件或任何受版权保护的固件二进制。

## License

个人、非商业研究使用；禁止商业用途。详见 [LICENSE](LICENSE)。

---

## English summary

A Windows GUI host tool for the Stadia Xbox controller firmware project. It bundles **no firmware** and only verifies user-selected `.bin` files against a signed manifest.

**Status:** UI prototype. The real USB/SDP backend is not implemented; device detection, flashing and fuse burning are non-functional placeholders.

**Disclaimer:** For personal, non-commercial research and study only. Commercial use, resale or commercial modification is prohibited. Flashing and fuse operations are at your own risk and may damage the device; fuse burning is irreversible. No warranty. Not affiliated with Google, Microsoft or Xbox. No firmware binaries are included.

**License:** Personal, non-commercial use only; see [LICENSE](LICENSE).
