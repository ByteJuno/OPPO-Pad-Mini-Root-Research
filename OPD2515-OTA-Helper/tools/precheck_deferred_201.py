"""Read-only check and PC backup of this exact deferred OPD2515 17.0.1.201 OTA. No activation."""
import argparse
import datetime
import json
import pathlib
import xml.etree.ElementTree as ET

import guarded_201 as g

GUARDED_SHA256 = "9f3e8f68faa8a66781ddc664bc8038aa5ec42912ed4e06530aa945b42698824f"
PLAN_SHA256 = "f772d33c9f4ab14a85c53073c499a3ec27d3b33a919ff63f6a166a56c61d2030"
META = "/data/misc/update_engine/prefs/manifest-bytes"
META_BYTES = 328837
META_HASH = "a247e74fd28a79e47c749caad2ee90c9c859f1275d4c0aae89386fedc6dc8880"


def app_state(d):
    xml = d.shell("cat /data/user/0/com.oplus.ota/shared_prefs/state_info.xml")
    return {x.attrib["name"]: x.attrib.get("value", x.text or "") for x in ET.fromstring(xml)}


def check_deferred(d):
    s = d.state()
    g.guard_state(s, False, require_modules_paused=True)
    a = app_state(d)
    expected = {
        "is_local_update": "true",
        "local_pkg_target_ota_version": "OPD2515_17.0.1.201(CN01)",
        "local_pkg_target_ota_version_show": "OPD2515_17.0.1.201(CN01)",
        "local_pkg_size": "9256157456",
        "update_state": "12",
        "ab_verifying_progress_float": "1.0",
        "ab_update_progress_float": "1.0",
        "ab_finalizing_progress_float": "100.0",
        "ab_update_have_switch_slot_method": "true",
        "ab_update_should_auto_switch_slot": "false",
        "local_pkg_wipe": "0",
        "local_pkg_android_version": "17",
        "local_pkg_ota_type": "AB",
        "real_otaVersion": "OPD2515_11.C.09_1090_202611052354",
    }
    mismatches = {k: (a.get(k), v) for k, v in expected.items() if a.get(k) != v}
    g.require(not mismatches, f"Updater pending identity/state changed: {mismatches}")
    prefs = {k: d.shell("cat /data/misc/update_engine/prefs/" + k)
             for k in ("post-install-succeeded", "verity-written", "total-bytes-downloaded")}
    g.require(prefs == {"post-install-succeeded": "true", "verity-written": "true",
                        "total-bytes-downloaded": "9256151267"}, f"Incomplete OTA install: {prefs}")
    g.require(d.hash(META) == META_HASH and int(d.shell("stat -c %s " + META)) == META_BYTES,
              "Installed authenticated metadata changed")
    g.require(d.call(6, 1) == 0, "Deferred target b unexpectedly bootable")
    g.require(d.shell("if [ -e /cache/recovery/command ]; then echo PRESENT; else echo ABSENT; fi") == "ABSENT",
              "Recovery command queued")
    return s, {k: a[k] for k in expected}, prefs


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--plan", type=pathlib.Path, default=g.ROOT / "evidence/17-201/prepare-plan.json")
    ap.add_argument("--out-root", type=pathlib.Path, default=g.ROOT / "root-work/201-preparation-20261127")
    args = ap.parse_args()
    g.require(g.sha(pathlib.Path(g.__file__)) == GUARDED_SHA256, "Reviewed transaction tool changed")
    g.require(g.sha(args.plan) == PLAN_SHA256, "Reviewed plan changed")
    p = g.load_plan(args.plan, verify_files=True)
    d = g.Device()
    stamp = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime("%Y%m%d_%H%M%S")
    out = args.out_root / ("execution-precheck-" + stamp)
    out.mkdir(parents=True)
    print("READ_ONLY_PRECHECK " + str(out), flush=True)
    before, app, prefs = check_deferred(d)
    g.inspect(d, p, False, require_modules_paused=True)
    print("SOURCE_AND_ASSET_CHECK_PASS", flush=True)
    targets = {}
    for i, (n, m) in enumerate(p["target_images"].items(), 1):
        value = d.hash("/dev/block/by-name/" + n + "_b", m["bytes"])
        g.require(value == m["sha256"], "Target differs from reviewed 201: " + n)
        targets[n] = {"bytes": m["bytes"], "sha256": value, "matches": True}
        if i % 10 == 0:
            print("TARGET_IMAGES_CHECKED " + str(i), flush=True)
    g.require(len(targets) == 47, "Target list incomplete")
    (out / "target-47-image-check.json").write_text(json.dumps(targets, indent=2), encoding="utf-8")
    verification = d.shell("/system/bin/update_engine_client --verify --metadata=" + META + " 2>&1")
    g.require("Payload is applicable." in verification, "Native payload applicability not confirmed")
    (out / "native-metadata-verification.txt").write_text(verification, encoding="utf-8")
    d.export(META, out / "installed-payload-metadata.bin", META_HASH, META_BYTES)
    backups = {}
    for name in ("init_boot", "abl"):
        remote = "/dev/block/by-name/" + name + "_b"
        digest = d.hash(remote)
        size = int(d.shell("blockdev --getsize64 " + remote))
        g.require(size == p["target_topology"][name]["bytes"], "Target capacity changed")
        local = out / ("stock-201-" + name + "_b.img")
        d.export(remote, local, digest, size)
        backups[name] = {"path": str(local), "sha256": digest, "bytes": size}
    for name in ("ABL_normal.efi", "BOOTENTRIES"):
        remote = g.EFI + "/" + name
        digest = d.hash(remote)
        size = int(d.shell("stat -c %s " + remote))
        local = out / ("source-103-" + name)
        d.export(remote, local, digest, size)
        backups[name] = {"path": str(local), "sha256": digest, "bytes": size}
    after, app_after, prefs_after = check_deferred(d)
    g.require(before == after and app == app_after and prefs == prefs_after, "State changed during precheck")
    record = {
        "decision": "DEFERRED_201_AUTHENTICATED_AND_BACKED_UP",
        "device_read_only": True,
        "state": after,
        "app_state": app,
        "prefs": prefs,
        "backups": backups,
        "targets_matched": len(targets),
        "metadata_sha256": META_HASH,
        "target201_boot_verified": False,
        "target201_root_verified": False,
    }
    (out / "precheck.json").write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    print(record["decision"], flush=True)


if __name__ == "__main__":
    main()
