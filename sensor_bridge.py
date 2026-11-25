import csv
import time
import serial 

ARDUINO_PORT = "/dev/cu.usbmodem12201"  
THUMBY_PORT = "/dev/cu.usbmodem12301"    
BAUD = 115200
SKIP = ("RAW", "CAL")   # testing 


arduino = serial.Serial(ARDUINO_PORT, BAUD, timeout=0)
thumby = serial.Serial(THUMBY_PORT, BAUD, timeout=0, write_timeout=0.05)
pending_ldr = None      # last LDR line that couldn't be delivered (retried)
pending_joy = None      # only the latest joystick state matters
last_joy_printed = None


def read_lines(port, buf):
    buf += port.read(port.in_waiting or 1)
    *lines, rest = buf.split(b"\n")
    return [l.strip().decode(errors="ignore") for l in lines if l.strip()], rest


def send(line):
    try:
        thumby.write((line + "\n").encode())   # full line + newline
        return True
    except serial.SerialTimeoutException:
        return False


print("Arduino is calibrating: center the joystick and keep the light sensor uncovered.")
with open("session_log.csv", "a", newline="") as f:
    log = csv.writer(f)
    a_buf, t_buf = b"", b""
    while True:
        if pending_ldr and send(pending_ldr):
            pending_ldr = None
        a_lines, a_buf = read_lines(arduino, a_buf)
        for line in a_lines:
            if line.startswith("JOY:"):
                pending_joy = line
                continue
            if not line.startswith(SKIP):
                ok = send(line)
                if line.startswith("LDR:"):
                    pending_ldr = None if ok else line
                print("ARDUINO -> THUMBY:", line, "" if ok else "(send failed, retrying)")
            else:
                print("ARDUINO:", line)
            if not line.startswith(("RAW", "JOY:")):
                log.writerow([round(time.time(), 3), "arduino", line])
        if pending_joy is not None and send(pending_joy):
            if pending_joy != last_joy_printed:
                print("ARDUINO -> THUMBY:", pending_joy)
                last_joy_printed = pending_joy
            pending_joy = None
        t_lines, t_buf = read_lines(thumby, t_buf)
        for line in t_lines:
            log.writerow([round(time.time(), 3), "thumby", line])
            print("THUMBY:", line)
        if a_lines or t_lines:
            f.flush()
        time.sleep(0.002)





