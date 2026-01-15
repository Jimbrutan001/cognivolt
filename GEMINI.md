# Project: Solar Inverter Simulator

## Overview
This project is a simulation of a Solar Inverter system controlled via Modbus TCP. It consists of three main components:
1.  **Simulator (`inverter.py`)**: A stateful Modbus TCP server that simulates the behavior of a solar inverter, including startup sequences, fault handling, and realistic telemetry generation (Voltage, Current, Power).
2.  **Monitor GUI (`gui.py`)**: A Tkinter-based desktop application that connects to the simulator to visualize real-time data.
3.  **Command Client (`client.py`)**: A script to send specific control commands (like START) to the inverter.

**Key Technologies:**
*   Python 3
*   `pymodbus` (Server & Client)
*   `pyModbusTCP` (GUI Client)
*   `tkinter` (GUI)

## Architecture
*   **Communication**: Modbus TCP on port `502`.
*   **Unit ID**: Defaults to `1`.
*   **Simulator Host**: Defaults to `0.0.0.0` (all interfaces).
*   **Client/GUI Target**: Defaults to `127.0.0.1`.

## Setup & Run

### Prerequisites
Install dependencies:
```bash
pip install -r requirements.txt
```

### Running the Components

1.  **Start the Simulator:**
    This must be running first. It acts as the server.
    ```bash
    python inverter.py
    ```
    *Note: Port 502 may require administrative privileges on some systems.*

2.  **Start the GUI Monitor:**
    Opens a window to view telemetry.
    ```bash
    python gui.py
    ```

3.  **Send Commands:**
    The inverter starts in `OFF` state. Use the client script to turn it on.
    ```bash
    python client.py
    ```

## Modbus Register Map
The system uses **Holding Registers** (Function Code 03).

| Address | Description      | Type       | R/W |
| :------ | :--------------- | :--------- | :-- |
| 0       | DC Voltage       | Telemetry  | R   |
| 1       | DC Current       | Telemetry  | R   |
| 2       | AC Voltage       | Telemetry  | R   |
| 3       | AC Power         | Telemetry  | R   |
| 4       | Energy Today     | Telemetry  | R   |
| 5       | Status Enum      | State      | R   |
| 6       | Fault Code       | Error      | R   |
| 7       | Control Command  | Control    | W   |

**Status Enum:** 0=OFF, 1=STARTING, 2=RUNNING, 3=FAULT
**Control Commands:** 1=START, 0=STOP, 2=RESET

## Development Conventions
*   **Logging**: The simulator logs detailed events to `solar_inverter_simulator.log`.
*   **Threading**: The simulator uses a background thread for state updates. The GUI uses a background thread for polling.
*   **Libraries**:
    *   `inverter.py` uses `pymodbus.server`.
    *   `client.py` uses `pymodbus.client`.
    *   `gui.py` uses `pyModbusTCP.client`.
