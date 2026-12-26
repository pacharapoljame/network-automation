# ย้ายการเข้าอุปกรณ์จาก Telnet เป็น SSH แล้วปิด Telnet ที่ VTY
# ทำ 3 ช่วง และไม่ไปช่วงถัดไปจนกว่าทุกเครื่องผ่าน เพื่อไม่ให้ล็อกตัวเองออก
# ไม่บันทึกลง startup-config

import re
import sys

import yaml
from nornir.core.task import Result
from nornir_netmiko.tasks import netmiko_send_command, netmiko_send_config

from check_compliance import STANDARDS_FILE, load_rules
from deploy_baseline import DEVICE_ERROR, check_lab_hosts, count_passed, show_run
from load_inventory import error_message, host_exception, init_nornir

TELNET = "cisco_ios_telnet"
SSH = "cisco_ios"


def ssh_commands(show_ip_ssh):
    # สร้าง key เฉพาะตอนที่ SSH ยังไม่มี key ใช้ ถ้ามีอยู่แล้วคำสั่งนี้จะถามยืนยันจนค้าง
    if "SSH Disabled" in show_ip_ssh:
        return ["crypto key generate rsa modulus 2048", "ip ssh version 2"]
    return ["ip ssh version 2"]


def vty_lines(config):
    return [line.strip() for line in config.splitlines() if line.startswith("line vty ")]


def prepare_ssh(task):
    status = task.run(task=netmiko_send_command, command_string="show ip ssh", enable=True).result
    task.run(
        task=netmiko_send_config,
        config_commands=ssh_commands(status),
        error_pattern=DEVICE_ERROR,
        read_timeout=120,
    )


def verify_ssh(task):
    task.run(task=netmiko_send_command, command_string="show ip ssh", enable=True)


def disable_telnet(task, rules):
    commands = []
    for line in vty_lines(show_run(task)):
        commands += [line, " transport input ssh"]
    task.run(task=netmiko_send_config, config_commands=commands, error_pattern=DEVICE_ERROR)
    return Result(host=task.host, result=count_passed(rules, show_run(task)))


def failed(results):
    return {
        name: error_message(host_exception(r))
        for name, r in sorted(results.items())
        if r.failed
    }


def run_phase(nr, platform, title, task, **kwargs):
    nr.close_connections()
    for host in nr.inventory.hosts.values():
        host.platform = platform
    print(title)
    results = nr.run(task=task, **kwargs)
    errors = failed(results)
    for name, message in errors.items():
        print(f"  [FAIL] {name} → {message}")
    return results, errors


def migrate(nr, rules):
    # เช็กก่อนว่าเครื่องไหนเข้า SSH ได้แล้ว (เช่นรันซ้ำหลังปิด Telnet ไปบางเครื่อง) จะได้ข้ามช่วง 1
    nr.close_connections()
    for host in nr.inventory.hosts.values():
        host.platform = SSH
    need_telnet = set(failed(nr.run(task=verify_ssh)))
    # Nornir จะข้ามเครื่องที่เคยล้มในการรันครั้งถัดไป ต้องล้างก่อน
    nr.data.reset_failed_hosts()
    todo = nr.filter(filter_func=lambda h: h.name in need_telnet)

    if need_telnet:
        _, errors = run_phase(todo, TELNET, "1/3 เปิด SSH (ผ่าน Telnet)", prepare_ssh)
        if errors:
            print("\nหยุด: รอบนี้ยังไม่ได้ปิด Telnet เครื่องไหน")
            return 1
    else:
        print("1/3 ทุกเครื่องเข้า SSH ได้อยู่แล้ว ข้ามช่วงนี้")

    _, errors = run_phase(nr, SSH, "2/3 ทดสอบล็อกอินด้วย SSH", verify_ssh)
    if errors:
        print("\nหยุด: SSH ใช้ไม่ได้บางเครื่อง Telnet ยังเปิดอยู่ทุกเครื่อง")
        return 1

    print("3/3 ปิด Telnet (ผ่าน SSH)")
    results = nr.run(task=disable_telnet, rules=rules)
    errors = failed(results)
    for name in sorted(results):
        if name in errors:
            print(f"  [FAIL] {name} → {errors[name]} (ยังเข้า SSH ได้ รันใหม่ได้)")
        else:
            print(f"  {name}: ปิด Telnet แล้ว ผ่าน {results[name][0].result}/{len(rules)}")
    nr.close_connections()
    return 1 if errors else 0


def main():
    try:
        rules = load_rules(STANDARDS_FILE)
    except (OSError, yaml.YAMLError, ValueError, re.error) as e:
        print(f"อ่านกฎจาก {STANDARDS_FILE.name} ไม่ได้: {e}")
        return 2

    nr = init_nornir()
    check_lab_hosts(nr)
    return migrate(nr, rules)


if __name__ == "__main__":
    sys.exit(main())
