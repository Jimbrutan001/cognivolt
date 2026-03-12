import tkinter as tk
from tkinter import ttk, simpledialog
import threading
import time
import logging
from pyModbusTCP.client import ModbusClient

# --------------------------------------------------------------------------- #
# Configuration
# --------------------------------------------------------------------------- #
logging.basicConfig(level=logging.INFO)

# INVERTER_IP will be set via dialog
INVERTER_IP = "127.0.0.1"
INVERTER_PORT = 502
UNIT_ID = 1
POLL_INTERVAL_MS = 1000

REGISTER_MAP = {
    "dc_voltage": 0,
    "dc_current": 1,
    "ac_voltage": 2,
    "ac_power": 3,
    "energy_today": 4,
    "inverter_status": 5,
}

STATUS_MAP = {
    0: "OFF",
    1: "STARTING",
    2: "RUNNING",
    3: "FAULT",
}

# --------------------------------------------------------------------------- #
# GUI
# --------------------------------------------------------------------------- #
class InverterMonitorApp:
    def __init__(self, root):
        self.root = root
        self.root.withdraw() # Hide root during dialog
        
        target_ip = simpledialog.askstring("Connect to Inverter", "Enter Inverter IP Address:\n(Leave blank for 127.0.0.1)", parent=self.root)
        global INVERTER_IP
        if target_ip:
            INVERTER_IP = target_ip.strip()
            
        self.root.deiconify() # Show root again
        self.root.title(f"Solar Inverter Monitor ({INVERTER_IP})")
        self.root.geometry("350x250")

        self.data = {k: tk.StringVar(value="--") for k in REGISTER_MAP}
        self.connection_status = tk.StringVar(value="Disconnected")

        self._create_widgets()

        self.client = ModbusClient(
            host=INVERTER_IP,
            port=INVERTER_PORT,
            unit_id=UNIT_ID,
            auto_open=True,
            auto_close=True,
        )

        threading.Thread(
            target=self.poll_inverter_data,
            daemon=True,
        ).start()

    def _create_widgets(self):
        frame = ttk.Frame(self.root, padding=10)
        frame.pack(fill=tk.BOTH, expand=True)

        labels = [
            ("DC Voltage", "dc_voltage", "V"),
            ("DC Current", "dc_current", "A"),
            ("AC Voltage", "ac_voltage", "V"),
            ("AC Power", "ac_power", "W"),
            ("Energy Today", "energy_today", "Wh"),
            ("Status", "inverter_status", ""),
        ]

        for i, (text, key, unit) in enumerate(labels):
            ttk.Label(frame, text=text).grid(row=i, column=0, sticky=tk.W)
            ttk.Label(frame, textvariable=self.data[key]).grid(row=i, column=1)
            ttk.Label(frame, text=unit).grid(row=i, column=2)

        ttk.Separator(frame).grid(
            row=len(labels),
            column=0,
            columnspan=3,
            sticky="ew",
            pady=10,
        )

        ttk.Label(frame, text="Connection:").grid(row=7, column=0, sticky=tk.W)
        ttk.Label(frame, textvariable=self.connection_status).grid(row=7, column=1)

    def poll_inverter_data(self):
        while True:
            try:
                regs = self.client.read_holding_registers(0, 8)

                if regs:
                    self.connection_status.set("Connected")
                    self.update_gui(regs)
                else:
                    self.set_disconnected()

            except Exception:
                self.set_disconnected()

            time.sleep(POLL_INTERVAL_MS / 1000)

    def update_gui(self, regs):
        for key, addr in REGISTER_MAP.items():
            if key == "inverter_status":
                self.data[key].set(STATUS_MAP.get(regs[addr], "UNKNOWN"))
            else:
                self.data[key].set(str(regs[addr]))

    def set_disconnected(self):
        self.connection_status.set("Disconnected")
        for v in self.data.values():
            v.set("--")


def main():
    root = tk.Tk()
    app = InverterMonitorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
