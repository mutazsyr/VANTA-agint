import requests
import time
import threading
import logging
from http.server import BaseHTTPRequestHandler, HTTPServer
from bot_memory import BotMemory
from ai_agent import process_message

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
memory = BotMemory()
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# 1. سيرفر وهمي لإرضاء Koyeb
class HealthCheckHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"VANTA is Alive")
    def log_message(self, format, *args): pass

def run_health_server():
    server = HTTPServer(('0.0.0.0', 8000), HealthCheckHandler)
    server.serve_forever()

# 2. محرك البوت (Polling)
def get_url(method):
    return f"https://api.telegram.org/bot{BOT_TOKEN}/{method}"

def send_message(chat_id, text, reply_to=None):
    payload = {"chat_id": chat_id, "text": text}
    if reply_to: payload["reply_to_message_id"] = reply_to
    try: requests.post(get_url("sendMessage"), json=payload, timeout=10)
    except Exception as e: logging.error(f"Error: {e}")

def handle_update(update):
    try:
        if "message" not in update or "text" not in update["message"]: return
        msg = update["message"]
        chat_id, user_id = msg["chat"]["id"], msg["from"]["id"]
        username = msg["from"].get("first_name", "User")
        
        requests.post(get_url("sendChatAction"), json={"chat_id": chat_id, "action": "typing"}, timeout=5)
        response = process_message(msg["text"], chat_id, user_id, username)
        
        if len(response) > 4000:
            for i in range(0, len(response), 4000):
                send_message(chat_id, response[i:i+4000])
        else:
            send_message(chat_id, response)
    except Exception as e:
        logging.error(f"Error in update: {e}")

def run_polling():
    logging.info("Deleting webhook...")
    requests.post(get_url("deleteWebhook"))
    logging.info("VANTA Agent (Polling) is LIVE on Koyeb...")
    offset = None
    while True:
        try:
            params = {"timeout": 30}
            if offset: params["offset"] = offset
            resp = requests.get(get_url("getUpdates"), params=params, timeout=35)
            if resp.status_code == 200:
                for update in resp.json().get("result", []):
                    offset = update["update_id"] + 1
                    threading.Thread(target=handle_update, args=(update,), daemon=True).start()
        except Exception:
            time.sleep(2)

if __name__ == '__main__':
    # تشغيل السيرفر الوهمي في الخلفية
    threading.Thread(target=run_health_server, daemon=True).start()
    # تشغيل البوت في المقدمة
    run_polling()
