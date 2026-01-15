import logging
import random
import threading
import time
from enum import Enum
from pymodbus.server import StartTcpServer
from pymodbus.datastore import ModbusDeviceContext, ModbusServerContext
from pymodbus.datastore import ModbusSequentialDataBlock

# --------------------------------------------------------------------------- #
# Configuration
# --------------------------------------------------------------------------- #
# Logging Setup
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("solar_inverter_simulator.log"),
        logging.StreamHandler(),
    ],
)

# Inverter Simulation Parameters
HOST = "0.0.0.0"
LISTEN_PORT = 502
UPDATE_INTERVAL_SECONDS = 2

# Realistic Value Ranges for RUNNING state
DC_VOLTAGE_RANGE = (300, 380)
DC_CURRENT_RANGE = (5, 10)
AC_VOLTAGE_RANGE = (220, 240)

# --------------------------------------------------------------------------- #
# Inverter State & Logic
# --------------------------------------------------------------------------- #
class InverterStatus(Enum):
    OFF = 0
    STARTING = 1
    RUNNING = 2
    FAULT = 3


class ControlCommand(Enum):
    STOP = 0
    START = 1
    RESET = 2


class Inverter:
    """Represents the internal state of the solar inverter."""

    def __init__(self):
        self.status = InverterStatus.OFF
        self.fault_code = 0
        self.dc_voltage = 0
        self.dc_current = 0
        self.ac_voltage = 0
        self.ac_power = 0
        self.energy_today = 0  # in Wh
        self.control_command = ControlCommand.STOP.value

    def start(self):
        if self.status == InverterStatus.OFF or self.status == InverterStatus.FAULT:
            logging.info("Inverter received START command. Transitioning to STARTING.")
            self.status = InverterStatus.STARTING
            threading.Timer(3, self._finish_startup).start()

    def stop(self):
        if self.status != InverterStatus.OFF:
            logging.info("Inverter received STOP command. Shutting down.")
            self.status = InverterStatus.OFF
            self.reset_telemetry()

    def reset(self):
        if self.status == InverterStatus.FAULT:
            logging.info("Inverter received RESET command. Resetting fault.")
            self.fault_code = 0
            self.status = InverterStatus.OFF
            self.reset_telemetry()

    def _finish_startup(self):
        logging.info("Inverter startup complete. Transitioning to RUNNING.")
        self.status = InverterStatus.RUNNING

    def update_telemetry(self):
        if self.status == InverterStatus.RUNNING:
            self.dc_voltage = random.uniform(*DC_VOLTAGE_RANGE)
            self.dc_current = random.uniform(*DC_CURRENT_RANGE)
            self.ac_voltage = random.uniform(*AC_VOLTAGE_RANGE)
            self.ac_power = self.dc_voltage * self.dc_current
            self.energy_today += self.ac_power * (UPDATE_INTERVAL_SECONDS / 3600.0)
        elif self.status in [InverterStatus.OFF, InverterStatus.FAULT]:
            self.reset_telemetry()

    def reset_telemetry(self):
        self.dc_voltage = 0
        self.dc_current = 0
        self.ac_voltage = 0
        self.ac_power = 0

    def set_fault(self, fault_code: int):
        logging.warning(f"Inverter entering FAULT state with code: {fault_code}")
        self.status = InverterStatus.FAULT
        self.fault_code = fault_code
        self.reset_telemetry()

    def handle_control_command(self, command: int):
        if command == ControlCommand.START.value:
            self.start()
        elif command == ControlCommand.STOP.value:
            self.stop()
        elif command == ControlCommand.RESET.value:
            self.reset()


# --------------------------------------------------------------------------- #
# Modbus Server & Data Updater
# --------------------------------------------------------------------------- #
def updating_task(context, inverter):
    """Continuously updates the inverter state and Modbus registers."""
    logging.info("Telemetry update thread started")
    slave_context = context[1]

    NO_COMMAND = 99  # Value indicating no new command
    # Initialize control register to NO_COMMAND
    slave_context.setValues(3, 7, [NO_COMMAND])

    while True:
        try:
            # Read control command (HR 7)
            control_command = slave_context.getValues(3, 7, 1)[0]

            # If an external process has forced the status to OFF, treat it as a STOP command.
            current_status_in_register = slave_context.getValues(3, 5, 1)[0]
            if (
                current_status_in_register == InverterStatus.OFF.value
                and inverter.status == InverterStatus.RUNNING
            ):
                logging.warning(
                    "Status register was set to OFF externally while RUNNING. Injecting STOP command."
                )
                control_command = ControlCommand.STOP.value

            if control_command != NO_COMMAND:
                logging.warning(f"Control command {control_command} received")
                if control_command in [c.value for c in ControlCommand]:
                    inverter.handle_control_command(control_command)
                else:
                    logging.error(f"Unknown control command: {control_command}")

                # Reset command register after handling
                slave_context.setValues(3, 7, [NO_COMMAND])

            # Update telemetry based on current state
            inverter.update_telemetry()

            # Prepare register values for writing
            registers = [
                int(inverter.dc_voltage),
                int(inverter.dc_current),
                int(inverter.ac_voltage),
                int(inverter.ac_power),
                int(inverter.energy_today),
                inverter.status.value,
                inverter.fault_code,
                NO_COMMAND,  # Always write back NO_COMMAND
            ]
            slave_context.setValues(3, 0, registers)

            logging.info(
                f"Status={inverter.status.name} | "
                f"DC={inverter.dc_voltage:.1f}V | "
                f"AC={inverter.ac_power:.1f}W"
            )

        except Exception as e:
            logging.error(f"Error in updating task: {e}", exc_info=True)
            inverter.set_fault(99)  # Set a general fault

        time.sleep(UPDATE_INTERVAL_SECONDS)


def run_server():
    """Sets up and runs the Modbus TCP server."""
    inverter = Inverter()

    # Create a datastore and populate it with some initial values
    store = ModbusDeviceContext(
        hr=ModbusSequentialDataBlock(0, [0] * 10)
    )
    context = ModbusServerContext(single=True)
    context[1] = store # Assign the device context to unit ID 1

    update_thread = threading.Thread(target=updating_task, args=(context, inverter), daemon=True)
    update_thread.start()

    # Create and start the TCP server
    server = StartTcpServer(context=context, address=(HOST, LISTEN_PORT))
    

    while True:
        time.sleep(1)


if __name__ == "__main__":
    run_server()