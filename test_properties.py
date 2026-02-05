from pymodbus.client import ModbusTcpClient

print("--- Inspecting ModbusTcpClient Object ---")
try:
    client = ModbusTcpClient("127.0.0.1", port=502)
    print("Client object created successfully.")
    
    print("\nAttributes and methods of the client object:")
    # Print all attributes, filtering out private/dunder methods for clarity
    properties = [p for p in dir(client) if not p.startswith('_')]
    for prop in properties:
        print(f"  - {prop}")
        
except Exception as e:
    print(f"An error occurred: {e}")

print("\n--- Inspection complete ---")

