# 从 103 升级 ColorOS 17.0.1.201，并保留 GBL / KSU

[返回首页](../README.md) · 首次解锁看 [500 Root 指南](500-root.md) · 上一版升级看 [500 → 103 升级指南](17-103-upgrade.md) · 后续版本看 [OTA 助手](../ota-helper/README.md)

本机已完成这条升级路线：首次进入 201、虚拟 A/B 快照合并完成，以及恢复全部 9 个模块后的再次普通重启均通过。实测日期为 2026-11-27。

## 适用条件

| 项目 | 升级前 | 升级后 |
|---|---|---|
| 型号 | OPD2515 / OP6548L1 | 同一台设备 |
| 系统 | 17.0.0.103(CN01) | 17.0.1.201(CN01) |
| Android / SDK | Android 17 / SDK 37 | Android 17 / SDK 37 |
| 安全补丁 | 2026-09-01 | 2026-11-01 |
| 内核 | `6.12.69-android16-6-g242e1a07f878-ab15865446-4k` | `6.12.69-android16-6-g5fd39602326e-ab16372235-4k` |
| KSU | 3.3.1 / uapi 5，LKM Live | 3.3.1 / uapi 5，LKM Live |
| 实际槽位 | a | b |
| BL | 真实 unlocked / orange | 保持真实解锁 |

需要已有可用 GBL、持久 KSU root 和真实解锁。**a → b 只代表本次实测；其他设备读取自己的当前槽与目标槽。**

## 1. 固件审查与避坑要点

本次 201 完整包共 65 个分区（集合与 103 一致），其中 58 个分区变动（含 33 项底层固件）。因此保守的 OTA 助手预览版（要求 39 项底层固件不变）会按安全门阻止，需走专用检查与保留流程。

离线静态审查结论（完整报告见 [full-firmware-arb-kernel-report.json](../evidence/17-201/full-firmware-arb-kernel-report.json)）：

1. **全量 MBNv7 固件 ARB 均为 0**：对 201 变动的全部 25 项 MBNv7 底层固件（`abl`、`xbl`、`xbl_config`、`xbl_ramdump`、`uefi`、`tz`、`hyp`、`keymaster`、`devcfg`、`uefisecapp`、`tme_fw`、`tme_config`、`secretkeeper`、`aop`、`cpucp`、`shrm`、`qupfw`、`featenabler`、`imagefv`、`multiimgoem` 及各 `*_ac_config` / `tz_qti_config`）逐项核验段哈希与签名链，均通过且 `oem_anti_rollback=0`、`qti_anti_rollback=0/无`，OEM/QTI 元数据与 103 一致（硬件熔丝仍不可离线读取）。
2. **主 `vbmeta` 未递增**：主 `vbmeta` 仍为 `rollback_index=0`、`flags=0`；`vbmeta_system` / `vbmeta_vendor` 随安全补丁从 `1788220800`（2026-09-01）正常递增至 `1793491200`（2026-11-01）。
3. **内核兼容度极高**：同属 `6.12.69` 与 `6.12-android16-6` KMI，`IKCONFIG` 差异仅新增 1 项 `CONFIG_ARM64_ERRATUM_4118414=y`，无删减；KSU 3.3.1 仍选用 `android16-6.12` LKM。
4. **201 Normal EFI 生成**：使用固定版本（`2cf345a2`）的 `extractfv.exe` + `patch_abl.exe ... normal`（Windows 需将 MinGW64 DLL 目录加入 `PATH` 并使用纯英文临时路径）成功生成 `ABL_normal-201.efi`。与 103 一样仅修补 3 字节（去黄字 `0x7698`、强开 fastboot `0x6B58`），锁状态偏移 `0x9A5` 透传；201 原厂 ABL 无 `efisp` 入口（预期 `Warning: Failed to patch ABL GBL`），目标槽仍需保留旧签名 ABL。详见 [patch-normal-log.txt](../evidence/17-201/patch-normal-log.txt)。

### 实测遇到的三个关键注意点

1. **停用模块后必须先重启一次再本地安装（避开错误码 `-23`）**：
   - 若此前装有修改安全补丁属性的隐藏模块（如 `tricky_store` / AlwaysStrong 将 `ro.build.version.security_patch` 与 `ro.vendor.build.security_patch` 伪装为 `2026-11-05`），只点停用但不重启时属性仍在内存中生效。
   - 系统更新器 `OTA.apk`（`VerifyOTAPackageUtil`）校验到设备安全补丁 `2026-11-05` 高于 201 完整包 `2026-11-01`，会直接报错安装失败（`local_update_failed_error_code = -23`）。
   - **解决办法**：先清理排队中的模块更新，停用全部第三方模块后**正常重启一次**，使模块真正卸载、安全补丁恢复真实的 `2026-09-01`，再做本地安装即可顺利通过（此时 `ro.boot.veritymode` 原生仍为 `enforcing`，不会被解锁状态拦截）。
2. **201 同样采用延迟激活**：本地安装显示“立即重启”时，`update_engine` 仍处于 `IDLE`、`ab_update_should_auto_switch_slot=false`。切勿直接点更新器界面上的“立即重启”，应按 `precheck_deferred_201.py` → `activate_deferred_201.py` 核对目标槽全部 47 项镜像与已认证元数据后，再由 `UpdateEngine` 激活目标槽。
3. **重启按键说明**：首次重启时若持续按住音量上键，可能直接进入官方 fastboot（实测此时 `current-slot: b`、`slot-retry-count:b: 7`，说明 201 XBL 已成功加载旧签名 `abl_b` 且未发生启动失败）。**不要改槽或清数据**，松开所有按键执行一次普通 `fastboot reboot`，BDS 即可自动按默认项 `Normal Boot:ABL_normal.efi` 正常启动 201 + KSU。

## 2. 本次启动链与保留范围

```text
201 官方 XBL → 旧签名 ABL → GBL/BDS → 201 Normal EFI → Android 17.0.1.201 + 201 KSU init_boot
```

| 位置 | 本次处理（以本次 `a → b` 为例） |
|---|---|
| 目标槽 `init_boot_b` | 写入 201 原厂 `init_boot` 经 KSU 3.3.1 修补的 8 MiB 镜像 |
| 目标槽 `abl_b` | 写回已验证的旧签名 ABL（完整 1 MiB） |
| `persist/efisp/ABL_normal.efi` | 原子更新为 201 Normal EFI |
| `persist/efisp/ABL_201.efi` | 另存 201 Normal EFI；同时原样保留 `ABL_17.efi` 与 `ABL_500.efi` |
| `persist/efisp/BOOTENTRIES` | 默认仍为 `Normal Boot:ABL_normal.efi`，新增 `$201 EFI:ABL_201.efi` 备用项 |
| 源槽 `a`、原始 `efisp` BDS、XBL 等底层固件 | 保持不动，底层固件由官方完整 OTA 写入目标槽 |

写入前后均使用 `guarded_201.py` 核对全部 8 个源启动分区、41 项源固件前缀、47 项目标镜像及 EFI/BDS 摘要，并在电脑与设备端保留写入前事务备份；写后逐项回读确认无误才执行重启。

## 3. 实机验收结果

1. **首次启动 201 / B 槽**：正常进入桌面并解锁数据，`boot_b_successful=true`，`OPD2515_17.0.1.201(CN01)`，新内核 `6.12.69-android16-6-g5fd39602326e-ab16372235-4k`，KSU `3.3.1 (uapi: 5)` LKM Live，Shell UID 0，SELinux Enforcing，原始 `/proc/bootconfig` 维持 `orange / unlocked / enforcing`。
2. **快照合并**：由 `MERGING (3)` 顺利完成至 `NONE (0)`，`update_engine` 回到 `UPDATE_STATUS_IDLE (0)`。
3. **恢复全部 9 个模块后二次普通重启**：`PUIThemeCustomized`、`com.android.packageinstaller`、`cosa_injector`、`magic_mount_rs`、`tricky_store`、`youtube-morphe-jhc`、`zygisk-detach`、`zygisk_lsposed`、`zygisksu` 全部恢复启用并普通重启，确认新启动（`boot_id` 变更）、系统/槽位/内核/KSU/固件哈希均保持一致，`lspd`、`zn-daemon`、`tricky_store` 等守护进程正常在运行（各模块具体应用内 Hook 效果需按各自场景逐项使用验证）。

脱敏记录：[完成汇总](../evidence/17-201/completed.json) · [首次开机](../evidence/17-201/first-boot.json) · [恢复模块后重启](../evidence/17-201/modules-enabled-boot.json) · [执行计划](../evidence/17-201/prepare-plan.json) · [Payload 清单](../evidence/17-201/payload-report.json) · [全量固件 ARB 与内核报告](../evidence/17-201/full-firmware-arb-kernel-report.json)。

## 4. 本次材料摘要

| 文件 | 字节数 | SHA256 |
|---|---:|---|
| 201 完整 ZIP | 9,256,157,456 | `e12e53b7960e87685fbb19a9c30024208d376c958d9ad05b415cdf5c98323d50` |
| 201 Payload 认证元数据 | 328,837 | `a247e74fd28a79e47c749caad2ee90c9c859f1275d4c0aae89386fedc6dc8880` |
| 201 原厂 `init_boot` | 8,388,608 | `c38986d25159da7516b8ffac9cd2789f515bcf98a954364681f84244cdcdd047` |
| 201 KSU 3.3.1 `init_boot` | 8,388,608 | `952bf701d6a4cb5337cfc527155a52abbcacfba7b4ea3ca829f40e110567c032` |
| 201 原厂 `abl.img` | 278,528 | `b6197878df7276947556fc31737861f869d239f1144f801c57caa89e681f9891` |
| 旧签名 ABL（1 MiB） | 1,048,576 | `0210487cbc59bdcdb03bb2ee61d9d80fffad8f2ccf35bc7d28d7d9569ad59802` |
| 201 原厂提取 EFI | 782,336 | `e846c2e3b87e9d3a566e59f62ca50555c9527124cab37e32b26b33a37b8bb773` |
| 201 Normal EFI | 782,336 | `7d3b6813f9897ee79be9479a9c737f6a3bd9c069cd344a8320a64505388bb175` |

本次离线修补未在平板登记 KSU 原厂还原记录，不保证管理器“恢复原厂镜像”或未来增量 OTA 可直接通过；且本机 EDL/9008 通道及无损降级回 103 均未验证，后续更新仍需逐版本审查。
