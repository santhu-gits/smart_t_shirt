# logger_excel_only.py
# Reads ESP32 serial output and saves to Excel (no database)

import re
import time
from datetime import datetime
import pandas as pd
import serial
import os
from pathlib import Path

# ------------------ USER SETTINGS ------------------
SERIAL_PORT = "COM3"        # Change to your ESP32 port (e.g. /dev/ttyUSB0 on Linux)
BAUD_RATE   = 115200
EXCEL_DIR = "exports"       # folder where Excel files will be saved
EXCEL_FLUSH_EVERY = 6       # write to Excel every N records (10s interval → ~1 min)
# ----------------------------------------------------

Path(EXCEL_DIR).mkdir(parents=True, exist_ok=True)

# Regex to parse the ESP32 line
PATTERN = re.compile(
    r"Time:\s*(?P<time_s>\d+)\s*s"
    r".*?ECG:\s*(?P<ecg>-?\d+)"
    r".*?Pulse BPM:\s*(?P<bpm>(\d+|\.{3}))"
    r"(?:.*?Temp:\s*(?P<temp>-?\d+(?:\.\d+)?)\s*°C\s*\|\s*💧 Humidity:\s*(?P<hum>-?\d+(?:\.\d+)?)\s*%)?"
    r".*?Pitch:\s*(?P<pitch>-?\d+(?:\.\d+)?)°"
    r".*?Posture:\s*(?P<posture>[^|]+?)"
    r".*?Anxiety:\s*(?P<anxiety>\S+)"
)

def excel_path_for_today():
    return os.path.join(EXCEL_DIR, f"smart_tshirt_{datetime.now():%Y%m%d}.xlsx")

def append_to_excel(buffer_rows):
    if not buffer_rows:
        return
    df = pd.DataFrame(buffer_rows)
    xlsx_path = excel_path_for_today()

    if os.path.exists(xlsx_path):
        existing = pd.read_excel(xlsx_path, sheet_name="measurements")
        out = pd.concat([existing, df], ignore_index=True)
        with pd.ExcelWriter(xlsx_path, engine="openpyxl", mode="w") as writer:
            out.to_excel(writer, sheet_name="measurements", index=False)
    else:
        with pd.ExcelWriter(xlsx_path, engine="openpyxl", mode="w") as writer:
            df.to_excel(writer, sheet_name="measurements", index=False)
    print(f"💾 Excel saved: {xlsx_path} (+{len(buffer_rows)} rows)")

def main():
    print(f"Opening serial {SERIAL_PORT} @ {BAUD_RATE} …")
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
    time.sleep(2)  # let ESP32 reset

    excel_buffer = []
    print("✅ Listening on serial… (CTRL+C to stop)")

    try:
        while True:
            raw = ser.readline()
            if not raw:
                continue
            line = raw.decode(errors="ignore").strip()
            if not line:
                continue

            if "Time:" in line and "ECG:" in line and "Pulse BPM:" in line:
                m = PATTERN.search(line)
                if not m:
                    print("⚠️ Could not parse line:", line)
                    continue

                device_ts_sec = int(m.group("time_s"))
                ecg = int(m.group("ecg"))
                bpm_raw = m.group("bpm")
                bpm = int(bpm_raw) if bpm_raw.isdigit() else None
                temp = m.group("temp")
                temperature_c = float(temp) if temp is not None else None
                hum = m.group("hum")
                humidity_pct = float(hum) if hum is not None else None
                pitch_deg = float(m.group("pitch"))
                posture = m.group("posture").strip()
                anxiety = m.group("anxiety").strip()

                row = {
                    "device_ts_sec": device_ts_sec,
                    "ecg": ecg,
                    "bpm": bpm,
                    "temperature_c": temperature_c,
                    "humidity_pct": humidity_pct,
                    "pitch_deg": pitch_deg,
                    "posture": posture,
                    "anxiety": anxiety,
                    "host_time": datetime.now()
                }
                print("📥", row)

                excel_buffer.append(row)
                if len(excel_buffer) >= EXCEL_FLUSH_EVERY:
                    append_to_excel(excel_buffer)
                    excel_buffer.clear()

    except KeyboardInterrupt:
        print("\n🛑 Stopping… final Excel flush.")
        if excel_buffer:
            append_to_excel(excel_buffer)
    finally:
        ser.close()
        print("✅ Closed Serial. Bye!")

if __name__ == "__main__":
    main()
