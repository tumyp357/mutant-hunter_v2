import json, os

PLAYER_STATS = {"coins": 100}
INVENTORY = [
    {"name": "Мута-капсула", "count": 5, "type": "ball", "price": 30, "desc": "Устройство для поимки диких мутантов."},
    {"name": "Стим-аптечка", "count": 3, "type": "heal", "price": 25, "desc": "Восстанавливает 30 HP активному мутанту."},
    {"name": "Антирад", "count": 2, "type": "cure", "price": 20, "desc": "Снимает токсичное отравление."},
]
TEAM = [
    {"name": "Токогрыз", "lvl": 5, "hp": 32, "max_hp": 40, "type": "Электро", "color": (0.95, 0.77, 0.06, 1), "moves": ["Укус", "Разряд"]},
]
STORAGE = []
SAVE_FILE = "save_game.json"

def save_progress(loc="camp", px=130, py=205):
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump({"loc": loc, "px": px, "py": py, "stats": PLAYER_STATS, "inv": INVENTORY, "team": TEAM, "storage": STORAGE}, f, ensure_ascii=False)
    except Exception:
        pass

def load_progress():
    if not os.path.exists(SAVE_FILE): return None
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as f:
            d = json.load(f)
        PLAYER_STATS.update(d.get("stats", {}))
        INVENTORY[:] = d.get("inv", INVENTORY)
        TEAM[:] = d.get("team", TEAM)
        STORAGE[:] = d.get("storage", STORAGE)
        return d.get("loc", "camp"), d.get("px", 130), d.get("py", 205)
    except Exception:
        return None
