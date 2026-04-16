import os
os.environ["SCAPY_CACHE"] = "0"

from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from scapy.all import sniff
from scapy.layers.inet import IP
import threading
import datetime
import socket
import requests
import os

app = Flask(__name__)
app.secret_key = "supersecretkey"

USERNAME = "admin"
PASSWORD = "admin123"

alerts = []
blocked_devices = []
sniffing_started = False

AUTHORIZED_IPS = [
    "10.152.0.15",
    "10.152.0.96"
]

TELEGRAM_TOKEN = "8624162998:AAHjdbInqzwQ78j13I1J3V8eO_VxwsV50BU"
TELEGRAM_CHAT_ID = "1750092993"

def get_own_ip():
    try:
        return socket.gethostbyname(socket.gethostname())
    except:
        return None

OWN_IP = get_own_ip()

def send_telegram_alert(ip, mac, time):
    try:
        msg = f"🚨 Unauthorized Device Detected!\n\nIP: {ip}\nMAC: {mac}\nTime: {time}"

        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"

        data = {
            "chat_id": TELEGRAM_CHAT_ID,
            "text": msg,
            "reply_markup": {
                "inline_keyboard": [
                    [
                        {"text": "🚫 Block", "callback_data": f"block|{ip}"},
                        {"text": "🔓 Unblock", "callback_data": f"unblock|{ip}"}
                    ]
                ]
            }
        }

        requests.post(url, json=data, timeout=5)

    except Exception as e:
        print("❌ Telegram error:", e)

def process_packet(packet):
    if packet.haslayer(IP):
        ip = packet[IP].src
        mac = packet.src if hasattr(packet, "src") else "unknown"

        if ip.startswith("127.") or ip.startswith("169.") or ip.startswith("255."):
            return

        if ip == OWN_IP or ip in AUTHORIZED_IPS:
            return

        for a in alerts:
            if a["ip"] == ip:
                return

        alert = {
            "ip": ip,
            "mac": mac,
            "time": datetime.datetime.now().strftime("%H:%M:%S"),
            "level": "LOW"
        }

        alerts.append(alert)

        print("⚠ Unauthorized Device Detected:", alert)

        threading.Thread(
            target=send_telegram_alert,
            args=(ip, mac, alert["time"])
        ).start()

def start_sniffing():
    sniff(prn=process_packet, store=0)

@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if request.form["username"] == USERNAME and request.form["password"] == PASSWORD:
            session["user"] = USERNAME

            global sniffing_started
            if not sniffing_started:
                threading.Thread(target=start_sniffing, daemon=True).start()
                sniffing_started = True

            return redirect(url_for("dashboard"))
        else:
            return "Invalid Credentials"

    return render_template("login.html")

@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect(url_for("login"))
    return render_template("dashboard.html")

@app.route("/get_alerts")
def get_alerts():
    if "user" not in session:
        return jsonify([])
    return jsonify(alerts)

@app.route("/get_blocked")
def get_blocked():
    if "user" not in session:
        return jsonify([])
    return jsonify(blocked_devices)

@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect(url_for("login"))

@app.route("/telegram_webhook", methods=["POST"])
def telegram_webhook():
    data = request.get_json(force=True)

    try:
        if "callback_query" in data:
            query = data["callback_query"]
            action_data = query["data"]

            action, ip = action_data.split("|")

            if action == "block":
                os.system(f'netsh advfirewall firewall add rule name="Block {ip}" dir=in action=block remoteip={ip}')

                alerts[:] = [a for a in alerts if a["ip"] != ip]

                if not any(d["ip"] == ip for d in blocked_devices):
                    blocked_devices.append({
                        "ip": ip,
                        "time": datetime.datetime.now().strftime("%H:%M:%S")
                    })

                message = f"🚫 Blocked IP: {ip}"

            elif action == "unblock":
                os.system(f'netsh advfirewall firewall delete rule name="Block {ip}"')

                for d in blocked_devices:
                    if d["ip"] == ip:
                        blocked_devices.remove(d)
                        break

                message = f"🔓 Unblocked IP: {ip}"

            requests.post(
                f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage",
                data={
                    "chat_id": TELEGRAM_CHAT_ID,
                    "text": message
                }
            )

    except Exception as e:
        print("❌ Webhook error:", e)

    return "OK"

if __name__ == "__main__":
    print("🌐 Open: http://localhost:5000")
    app.run(host="0.0.0.0", port=5000, debug=False, threaded=True)