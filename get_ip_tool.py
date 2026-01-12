import socket
try:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.connect(("8.8.8.8", 80))
    ip = s.getsockname()[0]
    s.close()
except:
    ip = "127.0.0.1"

print(f"DETECTED_IP: {ip}")
with open("server_ip.txt", "w") as f:
    f.write(ip)
