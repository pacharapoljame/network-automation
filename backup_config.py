# บันทึก running-config ลง backups/<hostname>_<วันเวลา>.cfg

from datetime import datetime
from pathlib import Path

from netmiko import ConnectHandler
from netmiko.exceptions import (
    NetmikoAuthenticationException,
    NetmikoTimeoutException,
)

from get_device_info import get_device_params

# config มี hash รหัสผ่าน ห้ามนำโฟลเดอร์นี้ขึ้น git
BACKUP_DIR = Path(__file__).parent / "backups"


def main():
    device = get_device_params()

    try:
        with ConnectHandler(**device) as conn:
            hostname = conn.find_prompt().rstrip("#>").strip()
            config = conn.send_command("show running-config", read_timeout=60)

        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        BACKUP_DIR.mkdir(exist_ok=True)
        backup_file = BACKUP_DIR / f"{hostname}_{timestamp}.cfg"
        backup_file.write_text(config, encoding="utf-8")

        print(f"backup สำเร็จ → {backup_file}")
        print(f"ขนาด {len(config.splitlines())} บรรทัด")

    except NetmikoAuthenticationException:
        print("ล็อกอินไม่สำเร็จ: username/password ไม่ถูกต้อง ")
    except NetmikoTimeoutException:
        print("เชื่อมต่อไม่ได้ (timeout): ตรวจ host/port, อินเทอร์เน็ต หรือ sandbox อาจหมดเวลา reservation แล้ว")


if __name__ == "__main__":
    main()
