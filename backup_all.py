# backup running-config ทุกเครื่องใน inventory พร้อมกัน ลง backups/<hostname>_<วันเวลา>.cfg

import sys
from datetime import datetime
from pathlib import Path

from nornir.core.task import Result
from nornir_netmiko.tasks import netmiko_send_command

from load_inventory import error_message, host_exception, init_nornir, require_full_config

# config มี hash รหัสผ่าน ห้ามนำโฟลเดอร์นี้ขึ้น git
BACKUP_DIR = Path(__file__).parent / "backups"


def save_backup(hostname, config, backup_dir, now):
    backup_dir.mkdir(parents=True, exist_ok=True)
    backup_file = backup_dir / f"{hostname}_{now:%Y-%m-%d_%H-%M-%S}.cfg"
    backup_file.write_text(config, encoding="utf-8")
    return backup_file


def backup_task(task):
    config = task.run(
        task=netmiko_send_command,
        command_string="show running-config",
        read_timeout=60,
        enable=True,
    ).result
    require_full_config(config)
    path = save_backup(task.host.name, config, BACKUP_DIR, datetime.now())
    return Result(host=task.host, result=str(path))


def report(results):
    ok = 0
    for name in sorted(results):
        multi_result = results[name]
        if multi_result.failed:
            print(f"[FAIL] {name} → {error_message(host_exception(multi_result))}")
        else:
            ok += 1
            print(f"[OK] {name} → {multi_result[0].result}")
    print(f"\nสำเร็จ {ok}/{len(results)} เครื่อง")
    return 0 if ok == len(results) else 1


def main():
    nr = init_nornir()
    sys.exit(report(nr.run(task=backup_task)))


if __name__ == "__main__":
    main()
