"""
Heartbeat monitor: check that main bot writes heartbeat file.
If no update within 120 seconds, restart main.py.
"""
import os
import time
import subprocess
import sys
import logging

HEARTBEAT_FILE = "logs/heartbeat.txt"
CHECK_INTERVAL = 60
TIMEOUT = 180  # seconds

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')

def get_last_heartbeat():
    if not os.path.exists(HEARTBEAT_FILE):
        return 0
    return os.path.getmtime(HEARTBEAT_FILE)

def restart_bot():
    logging.warning("Restarting main bot...")
    subprocess.Popen([sys.executable, "main.py"])
    # In production you might want to use a more robust process manager

def main():
    logging.info("Watchdog started")
    while True:
        last = get_last_heartbeat()
        now = time.time()
        if now - last > TIMEOUT:
            restart_bot()
            # wait a bit for the bot to start
            time.sleep(30)
        else:
            time.sleep(CHECK_INTERVAL)

if __name__ == "__main__":
    main()