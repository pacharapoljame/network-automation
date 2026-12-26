# Network Automation ด้วย Python

สคริปต์ Python สำหรับจัดการอุปกรณ์ Cisco IOS XE: ดึงข้อมูล, backup config, สร้าง VLAN, ส่ง config มาตรฐาน และตรวจ config ตามกฎ

- สคริปต์เครื่องเดียว (Netmiko) ทดสอบกับ Catalyst 9000v บน DevNet Always-On Sandbox
- สคริปต์หลายเครื่อง (Nornir) ทดสอบกับ lab 4 เครื่อง (router 2, switch 2) บน DevNet CML Sandbox

## สคริปต์

| สคริปต์ | หน้าที่ | แก้ config บนอุปกรณ์ |
|---|---|---|
| `get_device_info.py` | ดึงผล `show version` และ `show vlan brief` | ไม่ |
| `backup_config.py` | บันทึก running-config ลง `backups/<hostname>_<วันเวลา>.cfg` | ไม่ |
| `deploy_vlans.py` | สร้างหรือลบ VLAN ตาม `config/vlans.yaml` แล้วตรวจผล | ใช่ |
| `check_compliance.py` | ตรวจ config ตามกฎใน `config/standards.yaml` | ไม่ |
| `backup_all.py` | backup config ทุกเครื่องใน `inventory/` พร้อมกันด้วย Nornir | ไม่ |
| `check_compliance_all.py` | ตรวจ config ทุกเครื่องใน `inventory/` และสรุปผลรายเครื่อง | ไม่ |
| `deploy_baseline.py` | ส่ง config มาตรฐานใน `config/baseline.yaml` ไปทุกเครื่อง แล้วแสดงผลตรวจก่อน/หลัง | ใช่ |
| `enable_ssh.py` | เปิด SSH แล้วปิด Telnet ทุกเครื่อง ทำทีละช่วงและหยุดถ้ามีเครื่องไหนไม่ผ่าน | ใช่ |

## วิธีใช้

```
python get_device_info.py
python backup_config.py

python deploy_vlans.py                              # สร้าง VLAN
python deploy_vlans.py --remove                     # ลบ VLAN

python check_compliance.py                          # ตรวจจากอุปกรณ์
python check_compliance.py --file backups/xxx.cfg   # ตรวจจากไฟล์ backup

python backup_all.py                                # backup ทุกเครื่อง
python check_compliance_all.py                      # ตรวจทุกเครื่อง
python enable_ssh.py                                # ย้ายจาก Telnet เป็น SSH (รันก่อนสคริปต์อื่นเมื่อจอง lab ใหม่)
python deploy_baseline.py                           # ส่ง config มาตรฐานทุกเครื่อง
```

## ไฟล์ตั้งค่า

| ไฟล์ | เนื้อหา |
|---|---|
| `config/vlans.yaml` | หมายเลขและชื่อ VLAN ที่ต้องการสร้าง |
| `config/standards.yaml` | กฎที่ใช้ตรวจ config ทั้งสิ่งที่ต้องมีและสิ่งที่ห้ามมี |
| `config/baseline.yaml` | คำสั่ง config มาตรฐาน แยกตามกลุ่มอุปกรณ์ |
| `inventory/` | รายชื่ออุปกรณ์ (IP, กลุ่ม, username) สำหรับ Nornir ไม่มีรหัสผ่าน |
