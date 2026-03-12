import tkinter as tk
from tkinter import ttk, simpledialog
import threading
import time
import logging
from pyModbusTCP.client import ModbusClient

# --------------------------------------------------------------------------- #
# Configuration
# --------------------------------------------------------------------------- #
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

INVERTER_IP = "127.0.0.1"
INVERTER_PORT = 502
UNIT_ID = 1
POLL_INTERVAL_MS = 1000
CONTROL_REGISTER = 7

# Add fault_code to the map
REGISTER_MAP = {
    "dc_voltage": 0,
    "dc_current": 1,
    "ac_voltage": 2,
    "ac_power": 3,
    "energy_today": 4,
    "inverter_status": 5,
    "fault_code": 6,
}

STATUS_MAP = {
    0: "OFF",
    1: "STARTING",
    2: "RUNNING",
    3: "FAULT",
}

COMMAND_MAP = {
    "start": 1,
    "stop": 0,
    "reset": 2,
}

# --------------------------------------------------------------------------- #
# GUI Application
# --------------------------------------------------------------------------- #
class InverterControlPanel(ttk.Frame):
    """An all-in-one monitor and control panel for the solar inverter."""

    def __init__(self, parent):
        super().__init__(parent, padding=10)
        self.parent = parent
        
        self.parent.withdraw()
        target_ip = tk.simpledialog.askstring("Connect to Inverter", "Enter Inverter IP Address:\n(Leave blank for 127.0.0.1)", parent=self.parent)
        global INVERTER_IP
        if target_ip:
            INVERTER_IP = target_ip.strip()
            
        self.parent.deiconify()
        
        self.parent.title(f"Inverter Control Panel ({INVERTER_IP})")
        self.parent.geometry("400x300")

        # Data variables
        self.data = {k: tk.StringVar(value="--") for k in REGISTER_MAP}
        self.connection_status = tk.StringVar(value="Disconnected")

        # Create widgets first
        self._create_widgets()

        # Modbus client - use persistent connection
        self.client = ModbusClient(
            host=INVERTER_IP,
            port=INVERTER_PORT,
            unit_id=UNIT_ID,
            auto_open=True,
            auto_close=False, # Keep connection open
        )

        # Start background polling
        self.poll_thread = threading.Thread(target=self.poll_inverter_data, daemon=True)
        self.poll_thread.start()

    def _create_widgets(self):
        """Create and layout the GUI widgets."""
        # Telemetry Display
        telemetry_frame = ttk.LabelFrame(self, text="Inverter Telemetry", padding=10)
        telemetry_frame.pack(fill=tk.X, expand=True, pady=5)

        labels = [
            ("DC Voltage:", "dc_voltage", "V"),
            ("DC Current:", "dc_current", "A"),
            ("AC Voltage:", "ac_voltage", "V"),
            ("AC Power:", "ac_power", "W"),
            ("Energy Today:", "energy_today", "Wh"),
            ("Status:", "inverter_status", ""),
            ("Fault Code:", "fault_code", ""),
        ]

        for i, (text, key, unit) in enumerate(labels):
            ttk.Label(telemetry_frame, text=text).grid(row=i, column=0, sticky=tk.W, pady=2)
            ttk.Label(telemetry_frame, textvariable=self.data[key], width=12).grid(row=i, column=1, sticky=tk.W)
            ttk.Label(telemetry_frame, text=unit).grid(row=i, column=2, sticky=tk.W)
        
        # Control Buttons
        control_frame = ttk.LabelFrame(self, text="Inverter Control", padding=10)
        control_frame.pack(fill=tk.X, expand=True, pady=5)

        ttk.Button(control_frame, text="START", command=lambda: self.send_command("start")).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        ttk.Button(control_frame, text="STOP", command=lambda: self.send_command("stop")).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        ttk.Button(control_frame, text="RESET", command=lambda: self.send_command("reset")).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)

        # Status Bar
        status_bar = ttk.Frame(self.master, padding=(5, 2))
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        ttk.Label(status_bar, textvariable=self.connection_status).pack(side=tk.LEFT)

    def send_command(self, command: str):
        """Sends a command to the inverter's control register."""
        value_to_write = COMMAND_MAP.get(command)
        if value_to_write is None:
            logging.error(f"GUI Error: Unknown command '{command}'")
            return

        logging.info(f"Sending command: {command.upper()} ({value_to_write})")
        if self.client.is_open:
            if not self.client.write_single_register(CONTROL_REGISTER, value_to_write):
                logging.error(f"Failed to send command: {self.client.last_error_as_txt}")
                self.set_disconnected()
        else:
            logging.error("Cannot send command: Not connected.")
            self.set_disconnected()

    def poll_inverter_data(self):
        """Continuously polls the inverter for data in a background thread."""
        while True:
            if not self.client.is_open:
                # Try to reconnect if connection is lost
                if not self.client.open():
                    self.set_disconnected()
                    time.sleep(5) # Wait longer before retrying connection
                    continue

            regs = self.client.read_holding_registers(0, len(REGISTER_MAP))

            if regs:
                self.connection_status.set("Connected")
                self.update_gui(regs)
            else:
                self.set_disconnected()

            time.sleep(POLL_INTERVAL_MS / 1000)

    def update_gui(self, regs):
        """Updates the GUI labels with new data."""
        for key, addr in REGISTER_MAP.items():
            if addr < len(regs):
                if key == "inverter_status":
                    self.data[key].set(STATUS_MAP.get(regs[addr], "UNKNOWN"))
                else:
                    self.data[key].set(str(regs[addr]))
    
    def set_disconnected(self):
        """Sets the GUI to a disconnected state."""
        self.connection_status.set("Disconnected")
        for key in self.data:
            self.data[key].set("--")
    
    def on_closing(self):
        """Handles window closing."""
        logging.info("Closing application and client connection.")
        if self.client.is_open:
            self.client.close()
        self.parent.destroy()

def main():
    """Main function to run the application."""
    root = tk.Tk()
    app = InverterControlPanel(root)
    app.pack(fill="both", expand=True)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()

if __name__ == "__main__":
    main()
