# ส่ง config มาตรฐานใน baseline.yaml ไปทุกเครื่องใน inventory แล้วแสดงผลตรวจก่อน/หลัง
# ไม่บันทึกลง startup-config

import ipaddress
import re
import sys
from pathlib import Path

import yaml
from netmiko.exceptions import ReadTimeout
from nornir.core.task import Result
from nornir_netmiko.tasks import netmiko_send_command, netmiko_send_config

from check_compliance import STANDARDS_FILE, check_rule, load_rules
from load_inventory import error_message, host_exception, init_nornir, require_full_config

BASELINE_FILE = Path(__file__).parent / "config" / "baseline.yaml"
LAB_NETWORK = ipaddress.ip_network("10.10.20.0/24")
# คำสั่ง banner ทำให้ Netmiko ไม่ตรวจผลทีละบรรทัด จึงต้องดัก error ของ IOS เอง
DEVICE_ERROR = r"% ?(Invalid|Incomplete|Ambiguous)"


def load_baseline(path):
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not data.get("all"):
        raise ValueError("ต้องมีกลุ่ม all ที่มีคำสั่งอย่างน้อย 1 บรรทัด")
    return data


def commands_for(host, baseline):
    commands = list(baseline["all"])
    for group in host.groups:
        commands += baseline.get(group.name, [])
    return commands


def check_lab_hosts(nr):
    # กันส่ง config ไปเครื่องที่ไม่ใช่ lab ส่วนตัว เช่น Always-On ที่ใช้ร่วมกับคนอื่น
    for name, host in nr.inventory.hosts.items():
        try:
            in_lab = ipaddress.ip_address(host.hostname) in LAB_NETWORK
        except ValueError:
            in_lab = False
        if not in_lab:
            raise SystemExit(f"ไม่ส่ง config: {name} ({host.hostname}) ไม่อยู่ในวง lab {LAB_NETWORK}")


def count_passed(rules, config):
    return sum(check_rule(rule, config)[0] for rule in rules)


def show_run(task):
    config = task.run(
        task=netmiko_send_command,
        command_string="show running-config",
        read_timeout=60,
        enable=True,
    ).result
    require_full_config(config)
    return config


def deploy_task(task, baseline, rules):
    before = count_passed(rules, show_run(task))
    task.run(
        task=netmiko_send_config,
        config_commands=commands_for(task.host, baseline),
        error_pattern=DEVICE_ERROR,
    )
    after = count_passed(rules, show_run(task))
    return Result(host=task.host, result=(before, after))


def report(results, nr, total):
    ok = 0
    for name in sorted(results):
        multi_result = results[name]
        if multi_result.failed:
            exc = host_exception(multi_result)
            message = error_message(exc)
            if isinstance(exc, ReadTimeout) and nr.inventory.hosts[name].has_parent_group("switches"):
                message += " (ถ้าหลุดตอนเปลี่ยน STP ให้รอ ~30 วินาทีแล้วรัน check_compliance_all.py)"
            print(f"[FAIL] {name} → {message}")
        else:
            ok += 1
            before, after = multi_result[0].result
            print(f"{name}: ผ่าน {before}/{total} → {after}/{total}")
    print(f"\nสำเร็จ {ok}/{len(results)} เครื่อง")
    return 0 if ok == len(results) else 1


def main():
    try:
        rules = load_rules(STANDARDS_FILE)
        baseline = load_baseline(BASELINE_FILE)
    except (OSError, yaml.YAMLError, ValueError, re.error) as e:
        print(f"อ่านไฟล์กฎหรือ baseline ไม่ได้: {e}")
        return 2

    nr = init_nornir()
    check_lab_hosts(nr)
    results = nr.run(task=deploy_task, baseline=baseline, rules=rules)
    return report(results, nr, len(rules))


if __name__ == "__main__":
    sys.exit(main())
