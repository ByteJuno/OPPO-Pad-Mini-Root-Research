# OPPO Pad Mini Root & System Upgrade Guide

[简体中文](README.md) | **English**

Target device: **OPD2515 / OP6548L1**. This repository documents verified paths for initial root on `16.0.10.500`, upgrading `500 → ColorOS 17.0.0.103`, and upgrading `103 → ColorOS 17.0.1.201` while preserving root, along with source code and research previews for the OTA retention helper.

> Note: Detailed step-by-step guides in `docs/` are currently written in Chinese.

| Your situation | Start here | Verification status |
|---|---|---|
| Still on `16.0.10.500`, preparing for initial root | [500 Root Guide](docs/500-root.md) | Verified on-device: bootloader unlock, KSU root, and normal reboot |
| Already have GBL, unlocked bootloader, and KSU; upgrading to `103` | [500 → 103 Upgrade Guide](docs/17-103-upgrade.md) | Verified on-device: first boot, snapshot merge, and subsequent reboot |
| Already on `17.0.0.103`; upgrading to `17.0.1.201` | [103 → 201 Upgrade Guide](docs/17-201-upgrade.md) | Verified on-device: first boot, snapshot merge, and reboot after restoring 9 modules |
| Already rooted, researching future official OTA updates | [OTA Helper Documentation](ota-helper/README.md) | `0.2.0-rc1` research preview; offline-verified only, not yet installed or OTA-tested on real hardware |

Initial bootloader unlocking wipes all user data — back up first. Subsequent upgrade slot direction depends on your device's active slot; our test unit went `b → a` (103) and then `a → b` (201), so slot direction is not fixed.

## Getting the Tools & Materials

On Windows, install [Python 3.11+](https://www.python.org/downloads/) and [ADB / Fastboot (Platform Tools)](https://developer.android.com/tools/releases/platform-tools), clone or download this repository, and run in PowerShell from the repository root:

```powershell
git clone https://github.com/ByteJuno/OPPO-Pad-Mini-Root-Research.git
cd OPPO-Pad-Mini-Root-Research
python -m pip install -r requirements.txt
python tools/fetch_materials.py
python tools/verify_materials.py .
```

`fetch_materials.py` downloads pinned versions of the research materials and verifies archive checksums; `verify_materials.py` validates every item individually. Both scripts operate strictly on local PC files. You can also download, verify, and extract manually into the repository root from the [Materials Release](https://github.com/ByteJuno/OPPO-Pad-Mini-Root-Research/releases/tag/research-2026-10-22-r1).

- [Tools Index](docs/tools.md): purpose and full path of every file.
- [Firmware Fingerprints](docs/firmware.md): sizes, SHA-256 digests, and verification tools for `500` / `103` / `201` full OTA packages (full ROMs must be obtained separately).
- [OTA Helper Preview](https://github.com/ByteJuno/OPPO-Pad-Mini-Root-Research/releases/tag/ota-helper-v0.2.0-rc1): module download, source code, and build digests; root retention is not guaranteed for all future updates.
- [Verification Evidence](evidence/README.md): redacted logs of root, boot, and reboot verification.

## How Future OTA Retention Works

Each upgrade generates a dedicated retention package from **a fresh boot backup + current full ROM + target full ROM**. Only after the official OTA finishes installing and genuinely reaches the "reboot to complete update" state do you manually inspect and apply retention — the module never switches slots or reboots automatically.

The current preview accepts updates only when all 39 low-level firmware partitions, `XBL` / `xbl_config`, ABL verification metadata, and KMI satisfy conservative compatibility checks. Any change in low-level firmware requires separate analysis; previously approved packages cannot be reused. The verified `500 → 103` and `103 → 201` upgrades are dedicated, separately verified paths and are tracked independently from the OTA helper preview.

Materials and update announcements: [Telegram @ByteJuno](https://t.me/ByteJuno).

Original research code is licensed under [GPL-3.0-or-later](LICENSE). Third-party tools, sources, and firmware materials remain under their respective licenses — see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). No `userdata`, full `persist`, account credentials, keyboxes, or private keys are included in public materials.
