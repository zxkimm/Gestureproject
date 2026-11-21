import time
import serial



PORT = "COM3"  
BAUD = 115200

print(f"Connecting to {PORT} at {BAUD} baud...")
esp = serial.Serial(PORT, BAUD, timeout=1)
time.sleep(2) 
esp.reset_input_buffer()

def ask (cmd):
    esp.write(cmd.encode())
    reply = esp.readline().decode(errors="replace").strip()
    print(f"Sent {cmd!r:8} -> got {reply!r}")

ask("Ping")
ask("Hello")
ask("OK")
time.sleep(1)
ask("Deny")

esp.close()
print("Done")

