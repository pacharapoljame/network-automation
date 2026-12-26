# ตรวจ running-config ตามกฎใน standards.yaml (read-only)
# python check_compliance.py ตรวจจากอุปกรณ์
# python check_compliance.py --file backups/xxx.cfg   ตรวจจากไฟล์


import argparse
import re
import sys
from pathlib import Path

import yaml
from netmiko import ConnectHandler
from netmiko.exceptions import (
    NetmikoAuthenticationException,
    NetmikoTimeoutException,
)

from get_device_info import get_device_params

STANDARDS_FILE = Path(__file__).parent / "config" / "standards.yaml"


def load_rules(path):
    #อ่านกฎจาก YAML และตรวจรูปแบบของกฎ
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    rules = data.get("rules") or []
    if not rules:
        raise ValueError("ไม่มีกฎในไฟล์")

    for rule in rules:
        for key in ("name", "type", "pattern"):
            if key not in rule:
                raise ValueError(f"กฎนี้ไม่มี '{key}': {rule}")
        if rule["type"] not in ("required", "forbidden"):
            raise ValueError(f"type ต้องเป็น required หรือ forbidden: {rule['name']}")
        re.compile(rule["pattern"])
        re.compile(rule.get("section", ""))
    return rules


def get_sections(config, section_pattern):
    # หาบล็อกที่หัวบล็อกตรงกับ section_pattern แล้วคืน list ของ (หัวบล็อก, [บรรทัดลูก]) config ของ Cisco ใช้การย่อหน้าบรรทัดลูกขึ้นต้นด้วยช่องว่าง
    sections = []
    children = None  # None = อยู่นอกบล็อกที่ตรวจ
    for line in config.splitlines():
        if line.startswith(" "):
            if children is not None:
                children.append(line.strip())
        elif re.search(section_pattern, line):
            children = []
            sections.append((line.strip(), children))
        else:
            children = None
    return sections


def check_lines(rule, lines):
    # ตรวจกฎ 1 ข้อกับกลุ่มบรรทัด คืนค่า True ถ้าผ่าน
    found = any(re.search(rule["pattern"], line) for line in lines)
    return found if rule["type"] == "required" else not found


def check_rule(rule, config):
    # คืนค่า (ผ่านไหม, รายละเอียดเมื่อไม่ผ่าน)
    problem = "ไม่พบใน config" if rule["type"] == "required" else "พบสิ่งที่ห้ามมี"

    if "section" not in rule:
        passed = check_lines(rule, config.splitlines())
        return passed, "" if passed else problem

    sections = get_sections(config, rule["section"])
    if not sections:
        # ไม่มีบล็อกให้ตรวจ required ไม่ผ่าน, forbidden ผ่าน
        passed = rule["type"] == "forbidden"
        return passed, "" if passed else "ไม่พบบล็อกที่ต้องตรวจ"

    failed = [header for header, lines in sections if not check_lines(rule, lines)]
    return not failed, f"{problem}: {', '.join(failed)}" if failed else ""


def get_config(file):
    # อ่าน config จากไฟล์ ถ้าไม่ระบุไฟล์จะดึงจากอุปกรณ์
    if file:
        return file.read_text(encoding="utf-8")
    with ConnectHandler(**get_device_params()) as conn:
        return conn.send_command("show running-config", read_timeout=60)


def main():
    parser = argparse.ArgumentParser(description="ตรวจ config ตาม standards.yaml")
    parser.add_argument("--file", type=Path, help="ตรวจจากไฟล์ config แทนการต่ออุปกรณ์")
    args = parser.parse_args()

    try:
        rules = load_rules(STANDARDS_FILE)
    except (OSError, yaml.YAMLError, ValueError, re.error) as e:
        print(f"อ่านกฎจาก {STANDARDS_FILE.name} ไม่ได้: {e}")
        return 2

    try:
        config = get_config(args.file)
    except NetmikoAuthenticationException:
        print("ล็อกอินไม่สำเร็จ: username/password ไม่ถูกต้อง ")
        return 2
    except NetmikoTimeoutException:
        print("เชื่อมต่อไม่ได้ (timeout): ตรวจ host/port, อินเทอร์เน็ต หรือ sandbox อาจหมดเวลา reservation แล้ว")
        return 2
    except OSError as e:
        print(f"เปิดไฟล์ config ไม่ได้: {e}")
        return 2

    passed_count = 0
    for rule in rules:
        passed, detail = check_rule(rule, config)
        passed_count += passed
        print(f"[{'PASS' if passed else 'FAIL'}] {rule['name']}" + (f" → {detail}" if detail else ""))

    print(f"\nผ่าน {passed_count}/{len(rules)} ข้อ")
    return 0 if passed_count == len(rules) else 1


if __name__ == "__main__":
    # exit code 0 = ผ่านหมด, 1 = มีข้อไม่ผ่าน, 2 = ตรวจไม่ได้
    sys.exit(main())
