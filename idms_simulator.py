import os
import sys
import subprocess
import time
from scapy.all import sniff, TCP, IP, conf

# Configuration
MODBUS_PORT = 502
# On Windows, we try to sniff on both the loopback (for local client) and the default physical interface (for WiFi attacker)
if os.name == 'nt':
    INTERFACE = [conf.loopback_name, conf.iface]
else:
    INTERFACE = "any"

TRUSTED_IPS = ["127.0.0.1"]  # Add your client's IP here if running over network

# Keep track of blocked IPs to avoid redundant firewall rules
blocked_ips = set()

def trigger_mitigation(attacker_ip):
    """
    Blocks the attacker IP using the host OS firewall.
    """
    if attacker_ip in blocked_ips:
        return

    print(f"\n[MITIGATION] Blocking communication from {attacker_ip}...")
    
    try:
        if os.name == 'nt':
            # Windows: use netsh advfirewall
            rule_name = f"Block_IDMS_{attacker_ip}"
            cmd = [
                "netsh", "advfirewall", "firewall", "add", "rule",
                f"name={rule_name}",
                "dir=in", "action=block", f"remoteip={attacker_ip}"
            ]
            # Since netsh requires admin privileges, we'll try running it
            # If it fails, we just print the simulated mitigation 
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode == 0:
                print(f"[MITIGATION] Windows Firewall rule '{rule_name}' added successfully.")
            else:
                print(f"[WARNING] Failed to add firewall rule. Run as Administrator.")
                print(f"[SIMULATED MITIGATION] Simulated blocking traffic from {attacker_ip}.")
        else:
            # Linux: use iptables
            cmd = ["sudo", "iptables", "-A", "INPUT", "-s", attacker_ip, "-p", "tcp", "--dport", str(MODBUS_PORT), "-j", "DROP"]
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode == 0:
                 print(f"[MITIGATION] iptables rule added successfully for {attacker_ip}.")
            else:
                 print(f"[WARNING] Failed to add iptables rule. Run as root/sudo.")
                 print(f"[SIMULATED MITIGATION] Simulated blocking traffic from {attacker_ip}.")
                 
        blocked_ips.add(attacker_ip)
    except Exception as e:
        print(f"[ERROR] Mitigation failed: {e}")

def analyse_modbus_traffic(ip_src, payload):
    """
    Analyses the Modbus TCP payload for anomalous activities.
    """
    # Payload[7] is the Modbus Function Code
    try:
        function_code = payload[7]
        
        # 0x06 (6) is Write Single Register
        # 0x10 (16) is Write Multiple Registers
        if function_code in (0x06, 0x10):
            # Extract starting register address (Payload[8] and [9])
            register_addr = (payload[8] << 8) | payload[9]
            
            # Check if the IP is trusted
            if ip_src not in TRUSTED_IPS:
                print(f"[ALERT] Unauthorized Write attempt to Register {register_addr} detected from untrusted IP: {ip_src}! Function Code: {function_code}")
                trigger_mitigation(ip_src)
            else:
                print(f"[INFO] Trusted Write attempt to Register {register_addr} from {ip_src} (Function Code: {function_code})")
    
    except IndexError:
        # Malformed packet
        pass

def process_packet(packet):
    """
    Extracts Modbus payload from the captured TCP packet.
    """
    if packet.haslayer(TCP) and packet.haslayer(IP):
        if packet[TCP].dport == MODBUS_PORT or packet[TCP].sport == MODBUS_PORT:
            # Extract Modbus payload
            payload = bytes(packet[TCP].payload)
            # Minimum Modbus TCP payload size is 8 bytes (7 MBAP + 1 PDU)
            if len(payload) >= 8:
                ip_src = packet[IP].src
                # Process mainly requests sent TO the Modbus Port
                if packet[TCP].dport == MODBUS_PORT:
                    analyse_modbus_traffic(ip_src, payload)

def main():
    print("="*60)
    print(" Intrusion Detection and Mitigation System (IDMS) Simulator ")
    print("="*60)
    print(f"[*] OS Detected: {os.name}")
    print(f"[*] Monitoring Interface: {INTERFACE} (or default depending on sniffer setup)")
    print(f"[*] Sniffing for Modbus TCP traffic on port {MODBUS_PORT}...")
    print("="*60)

    try:
        # Sniff on all interfaces for TCP port 502
        # On Windows, specifying 'lo' might not work directly, so we let Scapy choose default or specify filter
        sniff(iface=INTERFACE, filter=f"tcp port {MODBUS_PORT}", prn=process_packet, store=0)
    except PermissionError:
        print("[ERROR] Permission denied. Please run this script as Administrator/Root to capture packets.")
    except Exception as e:
        print(f"[ERROR] An error occurred while sniffing: {e}")
        if os.name == 'nt' and "layer 3" in str(e).lower() or "pcap" in str(e).lower():
            print("\n[HINT] On Windows, Scapy requires Npcap to capture packets.")
            print("Please install Npcap from https://nmap.org/npcap/ and ensure 'Install Npcap in WinPcap API-compatible Mode' is checked.")

if __name__ == "__main__":
    main()
