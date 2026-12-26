# สร้างหรือลบ VLAN ตาม vlans.yaml แล้วตรวจผล (ไม่บันทึกลง startup-config)
# python deploy_vlans.py สร้าง VLAN
# python deploy_vlans.py --remove ลบ VLAN


import argparse
from pathlib import Path

import yaml
from netmiko import ConnectHandler
from netmiko.exceptions import (
    NetmikoAuthenticationException,
    NetmikoTimeoutException,
)

from get_device_info import get_device_params

VLAN_FILE = Path(__file__).parent / "config" / "vlans.yaml"

# 1 = default, 1002-1005 = VLAN สงวนของ Cisco
RESERVED_VLANS = {1, 1002, 1003, 1004, 1005}


def load_vlans(path):
    # อ่าน VLAN จาก YAML และตรวจความถูกต้องของ id และชื่อ
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    vlans = data.get("vlans", []) if data else []

    for vlan in vlans:
        vid = vlan.get("id")
        if not isinstance(vid, int) or not 2 <= vid <= 4094 or vid in RESERVED_VLANS:
            raise ValueError(f"VLAN id ไม่ถูกต้องหรือเป็นเลขสงวน: {vid}")
        name = str(vlan.get("name", ""))
        if not name or " " in name or len(name) > 32:
            raise ValueError(f"ชื่อ VLAN {vid} ต้องไม่ว่าง ไม่มีช่องว่าง และยาวไม่เกิน 32 ตัว: '{name}'")
    return vlans


def build_commands(vlans, remove=False):
    # แปลงรายการ VLAN เป็นคำสั่ง config
    if remove:
        return [f"no vlan {v['id']}" for v in vlans]

    commands = []
    for v in vlans:
        commands += [f"vlan {v['id']}", f"name {v['name']}"]
    return commands


def get_existing_vlans(conn):
    """อ่าน show vlan brief แล้วคืนค่าเป็น dict {vlan_id: name}"""
    output = conn.send_command("show vlan brief")
    existing = {}
    for line in output.splitlines():
        parts = line.split()
        if parts and parts[0].isdigit():
            existing[int(parts[0])] = parts[1] if len(parts) > 1 else ""
    return existing


def main():
    parser = argparse.ArgumentParser(description="Deploy VLAN จาก vlans.yaml")
    parser.add_argument("--remove", action="store_true", help="ลบ VLAN ในไฟล์ออก")
    args = parser.parse_args()

    try:
        vlans = load_vlans(VLAN_FILE)
    except (OSError, yaml.YAMLError, ValueError) as e:
        print(f"อ่านไฟล์ {VLAN_FILE.name} ไม่ได้: {e}")
        return
    if not vlans:
        print("ไม่มี VLAN ในไฟล์ ไม่ต้องทำอะไร")
        return

    commands = build_commands(vlans, remove=args.remove)
    print("คำสั่งที่จะส่ง:")
    for cmd in commands:
        print(f"  {cmd}")

    device = get_device_params()
    try:
        with ConnectHandler(**device) as conn:
            output = conn.send_config_set(commands)
            print("\n--- ผลจากอุปกรณ์ ---")
            print(output)

            existing = get_existing_vlans(conn)

        print("\n--- ตรวจผล ---")
        ok = True
        for v in vlans:
            present = v["id"] in existing
            if args.remove:
                passed = not present
                status = "ลบแล้ว" if passed else "ยังอยู่!"
            else:
                passed = present and existing[v["id"]] == v["name"]
                status = "OK" if passed else f"ไม่ตรง (เจอ: {existing.get(v['id'], 'ไม่มี')})"
            ok &= passed
            print(f"  VLAN {v['id']:<5} {v['name']:<20} {status}")

        print("\nสำเร็จทั้งหมด" if ok else "\nมีบางรายการไม่ผ่าน ตรวจผลด้านบน")
        if ok and not args.remove:
            print("อย่าลืมลบหลังทดสอบ: python deploy_vlans.py --remove")

    except NetmikoAuthenticationException:
        print("ล็อกอินไม่สำเร็จ: username/password ไม่ถูกต้อง ")
    except NetmikoTimeoutException:
        print("เชื่อมต่อไม่ได้ (timeout): ตรวจ host/port, อินเทอร์เน็ต หรือ sandbox อาจหมดเวลา reservation แล้ว")


if __name__ == "__main__":
    main()
