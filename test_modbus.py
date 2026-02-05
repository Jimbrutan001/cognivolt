from pymodbus.client import ModbusTcpClient

# Configuration
HOST = "127.0.0.1"
PORT = 502
UNIT_ID = 1
ADDRESS = 0 # Register address to read

print(f"--- Modbus API Sanity Check ---")
print(f"Attempting to connect to {HOST}:{PORT}...")

client = ModbusTcpClient(HOST, port=PORT)
client.connect()

if client.is_socket_open():
    print("Connection successful.")
    try:
        print(f"Attempting to read holding register {ADDRESS} from unit {UNIT_ID} using keyword argument 'unit'...")
        
        # This is the call that is failing in attack.py
        response = client.read_holding_registers(ADDRESS, 1, UNIT_ID)
        
        if response.isError():
            print(f"Failed to read: {response}")
        else:
            print(f"Success! Response: {response.registers}")

    except Exception as e:
        print(f"An unexpected error occurred during the read attempt: {e}")
    finally:
        client.close()
        print("Connection closed.")
else:
    print("Connection failed. Please ensure inverter.py is running.")

print("--- Test complete ---")
