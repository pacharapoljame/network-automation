# โหลด inventory ของ Nornir และแปลง error เป็นข้อความภาษาไทย

import logging
import os
import re
from getpass import getpass
from pathlib import Path

from netmiko.exceptions import (
    NetmikoAuthenticationException,
    NetmikoTimeoutException,
)
from nornir import InitNornir
from nornir.core.inventory import ConnectionOptions

INVENTORY_DIR = Path(__file__).parent / "inventory"


def init_nornir(password=None):
    password = password or os.environ.get("NET_PASS") or getpass("Password: ")
    if not password:
        raise SystemExit("ไม่ได้ใส่รหัสผ่าน")

    nr = InitNornir(
        runner={"plugin": "threaded", "options": {"num_workers": 10}},
        inventory={
            "plugin": "SimpleInventory",
            "options": {
                "host_file": str(INVENTORY_DIR / "hosts.yaml"),
                "group_file": str(INVENTORY_DIR / "groups.yaml"),
                "defaults_file": str(INVENTORY_DIR / "defaults.yaml"),
            },
        },
        logging={"enabled": False},
    )
    # error รายเครื่องแสดงเองเป็นภาษาไทย ไม่ให้ Nornir พิมพ์ traceback ซ้ำ
    logging.getLogger("nornir").setLevel(logging.CRITICAL + 1)
    nr.inventory.defaults.password = password
    # lab CML ใช้รหัสเดียวกันสำหรับ enable
    nr.inventory.defaults.connection_options["netmiko"] = ConnectionOptions(extras={"secret": password})
    return nr


def host_exception(multi_result):
    # Nornir ห่อ error ไว้หลายชั้น เอาชั้นในสุดที่เป็น error จริงจาก Netmiko
    errors = [r.exception for r in multi_result if r.exception is not None]
    return errors[-1] if errors else multi_result.exception


def require_full_config(config):
    # ล็อกอินได้แค่ user EXEC (>) จะได้ข้อความ error แทน config
    if not re.search(r"^hostname \S+", config, re.M):
        raise ValueError("ได้ config ไม่ครบ: user อาจไม่มีสิทธิ์ privilege 15")


def error_message(exc):
    if isinstance(exc, NetmikoAuthenticationException):
        return "ล็อกอินไม่สำเร็จ: username/password ไม่ถูกต้อง"
    # Telnet ไม่ห่อ error ของ socket จึงรับ error การเชื่อมต่อของ Python ด้วย
    if isinstance(exc, (NetmikoTimeoutException, TimeoutError, ConnectionError)):
        return "เชื่อมต่อไม่ได้ (timeout): ตรวจ VPN, IP หรือ lab อาจหมดเวลาจองแล้ว"
    return f"ผิดพลาด: {exc}"
