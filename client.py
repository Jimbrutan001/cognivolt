import argparse
from pymodbus.client import ModbusTcpClient

# Configuration
INVERTER_IP = "127.0.0.1"
INVERTER_PORT = 502
UNIT_ID = 1
REGISTER_ADDRESS = 7  # Modbus register 8 (Control Command)

COMMAND_MAP = {
    "start": 1,
    "stop": 0,
    "reset": 2,
}

def write_modbus_register(command: str):
    """Writes a command to the inverter's control register."""
    value_to_write = COMMAND_MAP.get(command.lower())
    if value_to_write is None:
        print(f"Error: Unknown command '{command}'. Must be one of {list(COMMAND_MAP.keys())}")
        return

    client = ModbusTcpClient(INVERTER_IP, port=INVERTER_PORT)
    try:
        if client.connect():
            print(f"Connected to {INVERTER_IP}:{INVERTER_PORT}")
            response = client.write_register(REGISTER_ADDRESS, value_to_write, device_id=UNIT_ID)
            if not response.isError():
                print(f"Successfully sent '{command.upper()}' command ({value_to_write}) to register {REGISTER_ADDRESS}")
            else:
                print(f"Error writing to register: {response}")
        else:
            print(f"Failed to connect to {INVERTER_IP}:{INVERTER_PORT}")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
    finally:
        client.close()
        print("Connection closed.")

def main():
    parser = argparse.ArgumentParser(description="Send control commands to the solar inverter.")
    parser.add_argument(
        "command",
        nargs="?",
        default="start",
        choices=COMMAND_MAP.keys(),
        help=f"Control command to send (default: start).",
    )
    args = parser.parse_args()
    write_modbus_register(args.command)

if __name__ == "__main__":
    main()
