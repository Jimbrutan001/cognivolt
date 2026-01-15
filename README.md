# Solar Inverter Modbus TCP Slave Simulator

This project simulates a solar inverter that communicates using the Modbus TCP protocol. It is designed to act as a Modbus slave device, exposing realistic telemetry and control registers for use in industrial cybersecurity research and testing.

The simulation includes:
- A stateful inverter model (OFF, STARTING, RUNNING, FAULT).
- Realistic, time-varying telemetry data for DC/AC voltage, current, and power.
- A writable control register to start, stop, or reset the inverter.
- Detailed logging of state changes and control actions to `solar_inverter_simulator.log`.

A separate GUI application is provided to visualize the inverter's data in real-time by polling the simulator via Modbus.

## Project Structure

- `inverter.py`: The core Modbus TCP slave application. This program simulates the inverter.
- `gui.py`: A Tkinter-based desktop application that acts as a Modbus master to monitor the inverter's status.
- `solar_inverter_simulator.log`: The log file where all operational data and events are recorded.
- `README.md`: This file.

## Requirements

- Python 3.6+
- See `requirements.txt` for Python dependencies

## Installation

1.  **Clone the repository or download the source code.**

2.  **Install the required Python libraries:**
    ```sh
    pip install -r requirements.txt
    ```

## How to Run

You need to run the inverter simulator first, and then run the GUI in a separate terminal.

1.  **Run the Inverter Simulator:**
    Open a terminal, navigate to the project directory, and run:
    ```sh
    python inverter.py
    ```
    The server will start and listen on port 502. It will begin logging its status to the console and to the `solar_inverter_simulator.log` file.

2.  **Run the GUI Monitor:**
    Open a second terminal, navigate to the same project directory, and run:
    ```sh
    python gui.py
    ```
    A window will appear that connects to the inverter simulator and displays its telemetry data. The data will update automatically every second.

## Modbus Register Map

The simulator exposes the following Modbus Holding Registers (accessible with Function Code 03).

| Register Address | Register (UI) | Description                 | Read/Write |
| :--------------- | :------------ | :-------------------------- | :--------- |
| 0                | 1             | DC Voltage (V)              | Read-Only  |
| 1                | 2             | DC Current (A)              | Read-Only  |
| 2                | 3             | AC Voltage (V)              | Read-Only  |
| 3                | 4             | AC Power (W)                | Read-Only  |
| 4                | 5             | Energy Generated Today (Wh) | Read-Only  |
| 5                | 6             | Inverter Status             | Read-Only  |
| 6                | 7             | Fault Code                  | Read-Only  |
| 7                | 8             | Control Command             | Write-Only |

### Inverter Status Codes (Register 6)

- `0`: OFF
- `1`: STARTING
- `2`: RUNNING
- `3`: FAULT

### Control Command Codes (Register 8)

Writing to this register triggers an action in the inverter.

- `0`: No operation (or STOP).
- `1`: START the inverter.
- `2`: RESET a fault condition.

You can use any Modbus master tool (like `modbus-cli` or a SCADA system) to read from or write to these registers.
