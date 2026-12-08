# Stadia v2.3 刷机工具 / Stadia v2.3 Flasher

Windows 便携版 GUI 刷机工具，用于把已熔断的 Google Stadia 手柄刷入 **v2.3-final**。

- 不需要安装 Python
- 不包含任何固件
- 不执行熔断；只刷应用
- 只接受 `v2.3-final.bin`，校验 SHA-256

## 下载

[下载 StadiaFlashTool.zip](https://github.com/wxl0055/stadia-xbox-flasher/releases/download/v1.0.0/StadiaFlashTool.zip)，解压后运行 `StadiaFlashTool.exe`。

**必须保留整个文件夹**，不能只拷 exe；`_internal` 里有 USB 和 flashloader 依赖。

## 首次使用：装一次 USB 驱动

工具通过 libusb 直接访问 NXP SDP/flashloader，Windows 默认驱动不一定允许。目标电脑第一次使用需要装一次 WinUSB 驱动：

1. 下载 [Zadig](https://zadig.akeo.ie/)。
2. 手柄进入 SDP，设备管理器出现 `1FC9:0135` 后，在 Zadig 里选它，安装 **WinUSB**。
3. 进入 flashloader（`15A2:0073`）后，同样给它安装一次 **WinUSB**。
4. 之后正常双击 `StadiaFlashTool.exe` 即可。

没有驱动时，工具会找不到 SDP；这是驱动问题，不是固件问题。

## 使用

1. 解压整个 `StadiaFlashTool.zip`。
2. 运行 `StadiaFlashTool.exe`。
3. 选择 `v2.3-final.bin`（固件不随工具提供）。
4. 确认手柄已经熔断：SDP 产品名必须是 `FR Blank RT Family`。
5. 按界面提示进入 SDP，点“开始刷入”。
6. 刷完后设备应枚举为：

```text
USB\VID_045E&PID_02B2
```

一次只接一台手柄，不要三台同时插。

## 功能与限制

- 校验 v2.3-final 的 SHA-256：`50f9bbc3decbc805a8912b709b20ef839e2ec90b769bdc4c2ec40b1aa01e421e`
- `SP Blank RT Family`（未熔断）会被拒绝
- 自动加载 flashloader、刷入、等待 `045E:02B2`
- 不包含 `.bin` 固件，不写 eFuse，不执行熔断
- 只支持 Windows 10/11 x64

## 固件

v2.3-final 与 v1 在固件仓库提供：

<https://github.com/wxl0055/stadia-xbox-controller-firmware>

v2.3 固件仅限个人研究学习，严禁商用、转售或用于商业改装。

## 免责声明

本工具仅供**个人研究学习**使用，**严禁商用、转售或用于商业改装**。

刷机有风险：可能导致设备无法启动、功能异常或永久损坏。使用本工具即表示你自行承担全部后果；作者不提供任何明示或暗示的担保，也不承担任何直接或间接损失。

本项目与 Google、Microsoft、Xbox 及其关联公司无隶属或授权关系；相关商标归各自所有者。仓库不包含原厂固件或任何固件二进制。

## English

Portable Windows GUI flasher for the Stadia controller **v2.3-final**. No Python installation required. It bundles **no firmware** and does **not** burn fuses.

**Requirements:** Windows 10/11 x64; one-time WinUSB/libusb driver installation for `1FC9:0135` and `15A2:0073` (Zadig); controller already fused to `FR Blank RT Family`.

**Usage:** download `StadiaFlashTool.zip` from Releases, extract the whole folder, run `StadiaFlashTool.exe`, select `v2.3-final.bin`, enter SDP, click Start.

**Disclaimer:** For personal, non-commercial research and study only. Commercial use, resale or commercial modification is prohibited. Flashing is at your own risk. No warranty. Not affiliated with Google, Microsoft or Xbox. No firmware binaries are bundled.

## License

个人、非商业研究使用；禁止商业用途。详见 [LICENSE](LICENSE)。
