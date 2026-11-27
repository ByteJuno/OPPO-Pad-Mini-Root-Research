"""Read-only OPD2515 verification after the controlled 201/b boot."""
import argparse
import datetime
import json
import pathlib
import subprocess

import guarded_201 as g


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--plan", type=pathlib.Path, default=g.ROOT / "evidence/17-201/prepare-plan.json")
    ap.add_argument("--out-root", type=pathlib.Path, default=g.ROOT / "root-work/201-preparation-20261127")
    args = ap.parse_args()
    p = g.load_plan(args.plan, verify_files=False)
    g.require(bool(g.SERIAL), "Set OPD_SERIAL explicitly before contacting a device")
    stamp = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime("%Y%m%d_%H%M%S")
    out = args.out_root / ("boot-verification-" + stamp)
    out.mkdir(parents=True)
    basic = {}
    for prop in ("ro.product.model", "ro.build.display.id", "ro.build.version.release",
                 "ro.build.version.sdk", "ro.boot.slot_suffix", "sys.boot_completed"):
        r = subprocess.run([str(g.ADB), "-s", g.SERIAL, "shell", "getprop", prop],
                           capture_output=True, timeout=8)
        g.require(r.returncode == 0, "ADB not available")
        basic[prop] = r.stdout.decode("utf-8", "replace").strip()
    (out / "basic-state.json").write_text(json.dumps(basic, indent=2), encoding="utf-8")
    g.require(basic["ro.product.model"] == "OPD2515" and
              basic["ro.build.display.id"] == g.TARGET_BUILD and
              basic["ro.boot.slot_suffix"] == "_b" and basic["sys.boot_completed"] == "1",
              "201/b has not completed boot; preserve evidence before acting")
    d = g.Device()
    state = d.state()
    g.require(state["uid"] == "0" and state["ksu"] == "ksud 3.3.1 (uapi: 5)" and state["lkm_live"],
              "Target root not verified")
    g.require(state["kernel"] == g.TARGET_KERNEL and
              state["current"] == 1 and state["next"] == 1, "Unexpected target kernel/slot")
    expected = {"init_boot_b": g.PATCH_HASH, "abl_b": g.review.OLD_HASH,
                "boot_b": p["target_images"]["boot"]["sha256"]}
    hashes = {name: d.hash("/dev/block/by-name/" + name) for name in expected}
    g.require(hashes == expected and d.hash(g.EFI + "/ABL_normal.efi") == g.NORMAL_HASH and
              d.hash(g.EFI + "/ABL_201.efi") == g.NORMAL_HASH and
              d.hash("/dev/block/by-name/efisp", 290816) == g.review.BDS_HASH,
              "Boot images or EFI differ from reviewed plan")
    for name in ("xbl", "xbl_config", "uefi"):
        m = p["target_images"][name]
        value = d.hash("/dev/block/by-name/" + name + "_b", m["bytes"])
        g.require(value == m["sha256"], "Target low-level firmware changed: " + name)
        hashes[name + "_b_payload_prefix"] = value
    result = {
        "decision": "201_B_BOOT_AND_KSU_VERIFIED",
        "device_read_only": True,
        "state": state,
        "basic": basic,
        "hashes": hashes,
        "selinux": d.shell("getenforce"),
        "uptime": d.shell("cat /proc/uptime"),
        "ce_available": d.shell("getprop sys.user.0.ce_available"),
        "third_party_modules_paused": not state["enabled_modules"] and not state["queued_modules"],
        "boot_b_successful": bool(d.call(7, 1)),
        "boot_b_bootable": bool(d.call(6, 1)),
        "second_reboot_verified": False,
        "application_data_verified_by_user": False,
    }
    (out / "verification.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "decision": result["decision"],
        "version": basic["ro.build.display.id"],
        "slot": "b",
        "root": state["uid"],
        "ksu": state["ksu"],
        "kernel": state["kernel"],
        "merge": state["merge"],
        "boot_successful": result["boot_b_successful"],
        "ce_available": result["ce_available"],
        "report": str(out),
    }, ensure_ascii=True, indent=2), flush=True)


if __name__ == "__main__":
    main()
