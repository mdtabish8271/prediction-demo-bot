"""
prediction_demo_app.py
Single-file Flask + Telegram DEMO prediction bot.

- Safe demo version (no real betting).
- Admin panel password: saif8271
- Works on Render (uses PORT env) and Termux.

Steps:
1. pip install flask pyTelegramBotAPI
2. Edit BOT_TOKEN and CHAT_ID below.
3. python3 prediction_demo_app.py
"""

import os
import time
import random
import threading
import json

from flask import Flask, render_template_string, request, redirect, session, jsonify
import telebot

# ================== CONFIG ==================
BOT_TOKEN = "8380114039:AAFaBvpeqvf1xevFMfysJmBtBsvBa3VCm3U"  # <-- yahan naya token daalna (chat pe mat bhejna)
CHAT_ID = 1003255296117              # <-- jaha result bhejne hai
ADMIN_PASSWORD = "saif8271"
AUTO_INTERVAL = 60                   # seconds
DATA_FILE = "demo_state.json"        # optional persistence (same folder)
# ============================================

app = Flask(__name__)
app.secret_key = os.urandom(24)

bot = telebot.TeleBot(BOT_TOKEN, threaded=True)

# ---------- DEFAULT STATE ----------
DEFAULT_STATE = {
    "period": 1,          # start from 00001 (we'll format with zfill)
    "auto_on": True,
    "games": {}
}

GAME_LABELS = {
    "wingo": "WINGO 🎨",
    "k3": "K3 🎲 (3 Dice)",
    "dragon_tiger": "DRAGON vs TIGER 🐉🐯",
    "brawl_pirates": "BRAWL PIRATES 🏴‍☠️",
    "five_d": "5D 🔢",
    "color_game": "COLOR GAME 🎨",
    "seven_up_down": "7UP – 7DOWN 🎲",
    "lucky_seven": "LUCKY SEVEN 7️⃣",
    "mega_ball": "MEGA BALL 🔮",
    "crash": "CRASH 📈",
    "aviator": "AVIATOR ✈️",
    "mines": "MINES 💣",
    "plinko": "PLINKO 🟡",
    "car_roulette": "CAR ROULETTE 🚗🏁",
    "wheel": "WHEEL 🎡",
    "limbo": "LIMBO 🟦",
    "golden_crown": "GOLDEN CROWN 👑",
    "goal": "GOAL ⚽",
    "football_fiesta": "FOOTBALL FIESTA ⚽🔥",
    "card_matka": "CARD MATKA 🕹️",
    "lucky_cube": "LUCKY CUBE 🔷",
    "dice_one": "DICE 🎲 (1 Dice)"
}

# fill default modes
for key in GAME_LABELS:
    DEFAULT_STATE["games"][key] = {"mode": "Random", "value": ""}


# ---------- STATE LOAD/SAVE ----------
def load_state():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r") as f:
                return json.load(f)
        except Exception:
            pass
    save_state(DEFAULT_STATE)
    # deep copy
    return json.loads(json.dumps(DEFAULT_STATE))

def save_state(state):
    with open(DATA_FILE, "w") as f:
        json.dump(state, f, indent=2)

state = load_state()


# ---------- RANDOM RESULT GENERATORS ----------
def rand_wingo(period_str):
    n = random.randint(0, 9)
    size = "SMALL" if n <= 4 else "BIG"
    red = [1, 3, 5, 7, 9]
    green = [0, 2, 4, 6, 8]
    if n in red and n in green:
        color = "RED & GREEN"
    elif n in red:
        color = "🔴 RED"
    elif n in green:
        color = "🟢 GREEN"
    else:
        color = "🟣 PURPLE"
    if n in (0, 5):
        color += " + 🟣 PURPLE"
    return f"{GAME_LABELS['wingo']} → {n} ({size}) {color}"

def rand_k3(period_str):
    d1 = random.randint(1,6)
    d2 = random.randint(1,6)
    d3 = random.randint(1,6)
    total = d1 + d2 + d3
    size = "SMALL" if total <= 9 else "BIG"
    parity = "EVEN" if total % 2 == 0 else "ODD"
    green = [3,5,7,9,12,14,16]
    red = [4,6,8,11,13,15,17]
    if total in green:
        color = "💚 GREEN"
    elif total in red:
        color = "♥️ RED"
    else:
        color = "🖤 BLACK"
    return f"{GAME_LABELS['k3']} → {d1}+{d2}+{d3} = {total} ({size}, {parity}, {color})"

def rand_dragon_tiger(period_str):
    result = random.choice(["DRAGON", "TIGER", "TIE (special)"])
    return f"{GAME_LABELS['dragon_tiger']} → {result}"

def rand_brawl_pirates(period_str):
    result = random.choice(["TREASURE 💰", "COMBO ⚔️", "SKULL ☠️"])
    return f"{GAME_LABELS['brawl_pirates']} → {result}"

def rand_five_d(period_str):
    num = random.randint(0, 99999)
    return f"{GAME_LABELS['five_d']} → {str(num).zfill(5)}"

def rand_color_game(period_str):
    color = random.choice(["RED ❤️", "GREEN 💚", "PURPLE 🟣"])
    return f"{GAME_LABELS['color_game']} → {color}"

def rand_seven_up_down(period_str):
    total = random.randint(2,12)
    if total > 7:
        txt = "UP"
    elif total < 7:
        txt = "DOWN"
    else:
        txt = "EXACT 7"
    return f"{GAME_LABELS['seven_up_down']} → total={total} [{txt}]"

def rand_lucky_seven(period_str):
    total = random.randint(2,12)
    if total > 7:
        txt = "OVER"
    elif total < 7:
        txt = "UNDER"
    else:
        txt = "EXACT 7"
    return f"{GAME_LABELS['lucky_seven']} → total={total} [{txt}]"

def rand_mega_ball(period_str):
    n = random.randint(1,75)
    return f"{GAME_LABELS['mega_ball']} → number={n}"

def rand_crash(period_str):
    mult = round(random.uniform(1.0, 50.0), 2)
    return f"{GAME_LABELS['crash']} → demo crash at {mult}x 💥"

def rand_aviator(period_str):
    mult = round(random.uniform(1.0, 80.0), 2)
    return f"{GAME_LABELS['aviator']} → demo flight {mult}x ✈️"

def rand_mines(period_str):
    # just sample safe/boom
    boxes = ["✅","✅","✅","💣","✅","✅","✅","✅","✅"]
    random.shuffle(boxes)
    return f"{GAME_LABELS['mines']} → {' '.join(boxes)}"

def rand_plinko(period_str):
    slot = random.randint(1,8)
    return f"{GAME_LABELS['plinko']} → ball landed in slot {slot}"

def rand_car_roulette(period_str):
    winner = random.choice(["CAR A", "CAR B", "CAR C"])
    return f"{GAME_LABELS['car_roulette']} → Winner: {winner}"

def rand_wheel(period_str):
    section = random.randint(1,12)
    return f"{GAME_LABELS['wheel']} → section {section}"

def rand_limbo(period_str):
    target = random.uniform(1.5, 5.0)
    hit = random.uniform(target, target*3)
    return f"{GAME_LABELS['limbo']} → target {target:.2f}x, hit {hit:.2f}x"

def rand_golden_crown(period_str):
    color = random.choice(["GOLD 💛","BLACK 🖤","RED ❤️"])
    return f"{GAME_LABELS['golden_crown']} → {color}"

def rand_goal(period_str):
    result = random.choice(["GOAL ⚽", "MISS ❌", "SAVE 🧤"])
    return f"{GAME_LABELS['goal']} → {result}"

def rand_football_fiesta(period_str):
    result = random.choice(["TEAM A WIN", "TEAM B WIN", "DRAW"])
    return f"{GAME_LABELS['football_fiesta']} → {result}"

def rand_card_matka(period_str):
    ranks = ["A","2","3","4","5","6","7","8","9","10","J","Q","K"]
    suits = ["♠️","♥️","♦️","♣️"]
    card = random.choice(ranks) + random.choice(suits)
    return f"{GAME_LABELS['card_matka']} → {card}"

def rand_lucky_cube(period_str):
    symbol = random.choice(["🔥","⭐","💎","🍀"])
    return f"{GAME_LABELS['lucky_cube']} → {symbol}"

def rand_dice_one(period_str):
    n = random.randint(1,6)
    size = "SMALL" if n <= 3 else "BIG"
    parity = "ODD" if n % 2 == 1 else "EVEN"
    color = {1:"♥️",2:"💚",3:"🖤",4:"♥️",5:"💚",6:"🖤"}[n]
    return f"{GAME_LABELS['dice_one']} → {n} ({size}, {parity}, {color})"

RANDOM_FUNCS = {
    "wingo": rand_wingo,
    "k3": rand_k3,
    "dragon_tiger": rand_dragon_tiger,
    "brawl_pirates": rand_brawl_pirates,
    "five_d": rand_five_d,
    "color_game": rand_color_game,
    "seven_up_down": rand_seven_up_down,
    "lucky_seven": rand_lucky_seven,
    "mega_ball": rand_mega_ball,
    "crash": rand_crash,
    "aviator": rand_aviator,
    "mines": rand_mines,
    "plinko": rand_plinko,
    "car_roulette": rand_car_roulette,
    "wheel": rand_wheel,
    "limbo": rand_limbo,
    "golden_crown": rand_golden_crown,
    "goal": rand_goal,
    "football_fiesta": rand_football_fiesta,
    "card_matka": rand_card_matka,
    "lucky_cube": rand_lucky_cube,
    "dice_one": rand_dice_one,
}

# ---------- ROUND MESSAGE ----------
def build_round_message():
    """Return the full multi-game round message and increment period."""
    global state
    period_int = int(state.get("period", 1))
    period_str = str(period_int).zfill(5)

    lines = [f"🧾 PERIOD {period_str}", "🎮 DEMO ROUND RESULTS:"]
    for key, label in GAME_LABELS.items():
        cfg = state["games"].get(key, {"mode":"Random","value":""})
        if cfg["mode"].lower() == "fixed" and cfg["value"].strip() != "":
            # fixed text
            line = f"{label} → {cfg['value']}"
        else:
            # random
            func = RANDOM_FUNCS.get(key)
            if func:
                line = func(period_str)
            else:
                line = f"{label} → demo result"
        lines.append(line)

    msg = "\n".join(lines)
    # increment period
    state["period"] = period_int + 1
    save_state(state)
    return msg

def send_countdown_and_round():
    """Send 5..1 countdown then the round message."""
    try:
        for i in range(5, 0, -1):
            bot.send_message(CHAT_ID, str(i))
            time.sleep(1)
        msg = build_round_message()
        bot.send_message(CHAT_ID, msg)
    except Exception as e:
        print("Error sending round:", e)

# ---------- AUTO LOOP ----------
stop_auto = threading.Event()

def auto_loop():
    print("Auto loop started.")
    while not stop_auto.is_set():
        if not state.get("auto_on", True):
            time.sleep(1)
            continue
        start_time = time.time()
        send_countdown_and_round()
        # wait remaining time
        elapsed = time.time() - start_time
        wait = max(5, AUTO_INTERVAL - elapsed)
        for _ in range(int(wait)):
            if stop_auto.is_set():
                break
            time.sleep(1)


# ---------- TELEGRAM HANDLERS ----------
@bot.message_handler(commands=['start','help'])
def handle_start(message):
    text = (
        "👋 DEMO GAME BOT READY!\n\n"
        "Results auto har 60 sec me PERIOD-wise aayenge.\n"
        "Admin browser panel se Fixed/Random set kar sakta hai.\n"
        "Yeh sirf demo/simulation hai – real betting ke liye nahi. 🙂"
    )
    bot.reply_to(message, text)

@bot.message_handler(commands=['round'])
def handle_round(message):
    # Manual instant round (anyone can call – optional)
    send_countdown_and_round()

# ---------- FLASK ADMIN PANEL ----------

LOGIN_HTML = """
<!doctype html>
<title>Admin Login</title>
<h2>Prediction Demo Admin Login</h2>
{% if error %}<p style="color:red">{{ error }}</p>{% endif %}
<form method="post" action="/login">
  <input type="password" name="password" placeholder="Password" required>
  <button type="submit">Login</button>
</form>
"""

PANEL_HTML = """
<!doctype html>
<title>Prediction Demo Panel</title>
<h2>Prediction DEMO Admin Panel</h2>
<p>Target CHAT_ID: <b>{{ chat }}</b></p>
<p>Auto status: <b id="auto_state">{{ 'ON' if state.auto_on else 'OFF' }}</b>
<button onclick="toggleAuto()">Toggle Auto</button></p>
<p>Current Period: <input id="period" value="{{ state.period }}" style="width:80px;">
<button onclick="setPeriod()">Set</button></p>
<hr>
<h3>Games (Mode + Fixed Value)</h3>
<table border="1" cellpadding="6" style="border-collapse:collapse;">
<tr><th>Game Key</th><th>Label</th><th>Mode</th><th>Fixed Value (if Fixed)</th></tr>
{% for k, lbl in labels.items() %}
<tr>
  <td>{{ k }}</td>
  <td>{{ lbl }}</td>
  <td>
    <select id="mode_{{ k }}">
      <option value="Random" {% if state.games[k].mode=='Random' %}selected{% endif %}>Random</option>
      <option value="Fixed" {% if state.games[k].mode=='Fixed' %}selected{% endif %}>Fixed</option>
    </select>
  </td>
  <td>
    <input id="val_{{ k }}" value="{{ state.games[k].value }}" style="width:250px;">
    <button onclick="updateGame('{{ k }}')">Save</button>
  </td>
</tr>
{% endfor %}
</table>
<hr>
<button onclick="sendRound()">Send Round Now</button>
<script>
function api(path, body){
  return fetch(path, {
    method:'POST',
    headers:{'Content-Type':'application/json'},
    body: JSON.stringify(body || {})
  }).then(r=>r.json());
}
function updateGame(k){
  const mode = document.getElementById('mode_'+k).value;
  const val  = document.getElementById('val_'+k).value;
  api('/api/update_game', {game:k, mode:mode, value:val}).then(r=>{
    alert(JSON.stringify(r));
    location.reload();
  });
}
function setPeriod(){
  const p = document.getElementById('period').value;
  api('/api/set_period', {period:p}).then(r=>{
    alert(JSON.stringify(r));
    location.reload();
  });
}
function toggleAuto(){
  api('/api/toggle_auto', {}).then(r=>{
    document.getElementById('auto_state').innerText = r.auto_on ? 'ON':'OFF';
    alert('Auto now ' + (r.auto_on ? 'ON':'OFF'));
  });
}
function sendRound(){
  api('/api/send_round', {}).then(r=>{
    alert(JSON.stringify(r));
  });
}
</script>
"""

@app.route("/", methods=["GET"])
def root():
    return render_template_string(LOGIN_HTML, error=None)

@app.route("/login", methods=["POST"])
def login():
    pw = request.form.get("password","")
    if pw == ADMIN_PASSWORD:
        session["admin"] = True
        return redirect("/panel")
    return render_template_string(LOGIN_HTML, error="Wrong password")

@app.route("/panel")
def panel():
    if not session.get("admin"):
        return redirect("/")
    return render_template_string(
        PANEL_HTML,
        state=state,
        labels=GAME_LABELS,
        chat=CHAT_ID
    )

@app.route("/api/update_game", methods=["POST"])
def api_update_game():
    if not session.get("admin"):
        return jsonify({"ok":False,"msg":"auth"})
    data = request.get_json() or {}
    g = data.get("game")
    mode = data.get("mode","Random")
    val = data.get("value","")
    if g not in state["games"]:
        return jsonify({"ok":False,"msg":"unknown game"})
    state["games"][g]["mode"] = "Fixed" if mode.lower()=="fixed" else "Random"
    state["games"][g]["value"] = val
    save_state(state)
    return jsonify({"ok":True,"game":g,"mode":state["games"][g]["mode"],"value":state["games"][g]["value"]})

@app.route("/api/set_period", methods=["POST"])
def api_set_period():
    if not session.get("admin"):
        return jsonify({"ok":False,"msg":"auth"})
    data = request.get_json() or {}
    p = data.get("period","1")
    try:
        state["period"] = int(p)
        save_state(state)
        return jsonify({"ok":True,"period":state["period"]})
    except:
        return jsonify({"ok":False,"msg":"invalid period"})

@app.route("/api/toggle_auto", methods=["POST"])
def api_toggle_auto():
    if not session.get("admin"):
        return jsonify({"ok":False,"msg":"auth"})
    state["auto_on"] = not state.get("auto_on",True)
    save_state(state)
    return jsonify({"ok":True,"auto_on":state["auto_on"]})

@app.route("/api/send_round", methods=["POST"])
def api_send_round():
    if not session.get("admin"):
        return jsonify({"ok":False,"msg":"auth"})
    threading.Thread(target=send_countdown_and_round, daemon=True).start()
    return jsonify({"ok":True,"msg":"round triggered"})

# ---------- START THREADS ----------
def start_bot_thread():
    t = threading.Thread(target=bot.infinity_polling, kwargs={"skip_pending":True}, daemon=True)
    t.start()

def start_auto_thread():
    t = threading.Thread(target=auto_loop, daemon=True)
    t.start()

if __name__ == "__main__":
    start_bot_thread()
    start_auto_thread()
    port = int(os.environ.get("PORT", 5000))
    print(f"✅ Prediction demo app running on port {port}")
    app.run(host="0.0.0.0", port=port)