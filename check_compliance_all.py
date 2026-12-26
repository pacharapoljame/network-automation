# ตรวจ running-config ทุกเครื่องใน inventory ตามกฎใน standards.yaml (read-only)

import re
import sys

import yaml
from nornir_netmiko.tasks import netmiko_send_command

from check_compliance import STANDARDS_FILE, check_rule, load_rules
from load_inventory import error_message, host_exception, init_nornir, require_full_config


def fetch_config(task):
    result = task.run(
        task=netmiko_send_command,
        command_string="show running-config",
        read_timeout=60,
        enable=True,
    )
    require_full_config(result.result)
    return result


def summarize(rules, configs):
    unreadable = False
    passed_hosts = 0
    for name in sorted(configs):
        config = configs[name]
        if isinstance(config, BaseException):
            unreadable = True
            print(f"[ตรวจไม่ได้] {name} → {error_message(config)}")
            continue

        failed = []
        for rule in rules:
            passed, detail = check_rule(rule, config)
            if not passed:
                failed.append((rule["name"], detail))
        print(f"{name}: ผ่าน {len(rules) - len(failed)}/{len(rules)}")
        for rule_name, detail in failed:
            print(f"    [FAIL] {rule_name} → {detail}")
        passed_hosts += not failed

    print(f"\nผ่านครบ {passed_hosts}/{len(configs)} เครื่อง")
    # exit code 0 = ผ่านหมด, 1 = มีข้อไม่ผ่าน, 2 = มีเครื่องที่ตรวจไม่ได้
    if unreadable:
        return 2
    return 0 if passed_hosts == len(configs) else 1


def main():
    try:
        rules = load_rules(STANDARDS_FILE)
    except (OSError, yaml.YAMLError, ValueError, re.error) as e:
        print(f"อ่านกฎจาก {STANDARDS_FILE.name} ไม่ได้: {e}")
        return 2

    results = init_nornir().run(task=fetch_config)
    configs = {
        name: host_exception(r) if r.failed else r[1].result
        for name, r in results.items()
    }
    return summarize(rules, configs)


if __name__ == "__main__":
    sys.exit(main())
