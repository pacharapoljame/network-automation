# ดึง show version และ show vlan brief จาก Cisco IOS XE

import os
from getpass import getpass

from netmiko import ConnectHandler
from netmiko.exceptions import (
    NetmikoAuthenticationException,
    NetmikoTimeoutException,
)

COMMANDS = ["show version", "show vlan brief"]


def get_device_params():
    """อ่านข้อมูลเชื่อมต่อจาก environment variable ถ้าไม่มีจึงถามผู้ใช้"""
    host = os.environ.get("NET_HOST") or input("Host: ").strip()
    username = os.environ.get("NET_USER") or input("Username: ").strip()
    password = os.environ.get("NET_PASS") or getpass("Password: ")

    return {
        "device_type": "cisco_ios",
        "host": host,
        "username": username,
        "password": password,
        "port": 22,
        "conn_timeout": 20,
    }


def main():
    device = get_device_params()

    try:
        with ConnectHandler(**device) as conn:
            print(f"\nเชื่อมต่อสำเร็จ → prompt: {conn.find_prompt()}\n")

            for cmd in COMMANDS:
                output = conn.send_command(cmd)
                print("=" * 60)
                print(f"# {cmd}")
                print("=" * 60)
                print(output)
                print()

    except NetmikoAuthenticationException:
        print("ล็อกอินไม่สำเร็จ: username/password ไม่ถูกต้อง ")
    except NetmikoTimeoutException:
        print("เชื่อมต่อไม่ได้ (timeout): ตรวจ host/port, อินเทอร์เน็ต หรือ sandbox อาจหมดเวลา reservation แล้ว")


if __name__ == "__main__":
    main()
