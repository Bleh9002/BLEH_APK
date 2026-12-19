import socket
from datetime import datetime

PORTS = [22, 53, 80, 443, 8000, 8080]

print("""
================================
       BLEH SECURITY v2.0
     ANDROID SECURITY LAB
================================
""")

target = input("Enter IP or domain [127.0.0.1]: ").strip()

if not target:
    target = "127.0.0.1"

results = []
timestamp = datetime.now().astimezone().isoformat()

print("\n[1] DNS INVESTIGATION")

try:
    info = socket.gethostbyname_ex(target)
    hostname = info[0]
    addresses = info[2]

    print("Hostname:", hostname)
    print("IP addresses:", ", ".join(addresses))

    results.append("Hostname: " + hostname)
    results.append("IP addresses: " + ", ".join(addresses))

except socket.gaierror:
    print("DNS lookup failed.")
    print("Check the domain or connection.")
    exit()

print("\n[2] REVERSE DNS")

for ip in addresses:
    try:
        reverse = socket.gethostbyaddr(ip)[0]
        print(ip, "->", reverse)
        results.append(ip + " reverse DNS: " + reverse)
    except socket.herror:
        print(ip, "-> No reverse DNS record")

print("\n[3] TCP PORT SCAN")

for port in PORTS:
    try:
        with socket.socket() as s:
            s.settimeout(1)
            status = s.connect_ex((target, port))

        state = "OPEN" if status == 0 else "CLOSED"
        print(f"Port {port}: {state}")
        results.append(f"Port {port}: {state}")

    except OSError as error:
        print(f"Port {port}: ERROR ({error})")

print("\n[4] SAVING REPORT")

filename = "bleh_report.txt"

with open(filename, "w") as report:
    report.write("BLEH SECURITY v2.0\n")
    report.write("Date: " + timestamp + "\n")
    report.write("Target: " + target + "\n\n")
    report.write("\n".join(results))

print("Report saved:", filename)
print("\nSCAN COMPLETED.")
