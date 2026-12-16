# Network Automation ด้วย Python

ชุดสคริปต์ Python สำหรับจัดการอุปกรณ์ Cisco IOS XE ผ่าน SSH โดยใช้ Netmiko
ครอบคลุมการดึงข้อมูลอุปกรณ์ สำรอง config สร้าง VLAN และตรวจ config ตามมาตรฐาน

ทดสอบกับ Catalyst 9000v บน Cisco DevNet Always-On Sandbox

## สคริปต์

| สคริปต์ | หน้าที่ | แก้ config บนอุปกรณ์ |
|---|---|---|
| `get_device_info.py` | ดึงผล `show version` และ `show vlan brief` | ไม่ |
| `backup_config.py` | บันทึก running-config ลง `backups/<hostname>_<วันเวลา>.cfg` | ไม่ |
| `deploy_vlans.py` | สร้างหรือลบ VLAN ตาม `vlans.yaml` แล้วตรวจผล | ใช่ |
| `check_compliance.py` | ตรวจ config ตามกฎใน `standards.yaml` | ไม่ |

## วิธีใช้

```
python get_device_info.py
python backup_config.py

python deploy_vlans.py                              # สร้าง VLAN
python deploy_vlans.py --remove                     # ลบ VLAN

python check_compliance.py                          # ตรวจจากอุปกรณ์
python check_compliance.py --file backups/xxx.cfg   # ตรวจจากไฟล์ backup
```

## ไฟล์ตั้งค่า

| ไฟล์ | เนื้อหา |
|---|---|
| `vlans.yaml` | หมายเลขและชื่อ VLAN ที่ต้องการสร้าง |
| `standards.yaml` | กฎที่ใช้ตรวจ config ทั้งสิ่งที่ต้องมีและสิ่งที่ห้ามมี |
