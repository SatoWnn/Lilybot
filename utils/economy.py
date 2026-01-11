import json
import os

DATA_PATH = "utils/data/users.json"

def load_data():
    if not os.path.exists(DATA_PATH):
        return {}

    with open(DATA_PATH, "r") as file:
        content = file.read().strip()
        if content == "":
            return {}
        return json.loads(content)

def save_data(data):
    with open(DATA_PATH, "w") as file:
        json.dump(data, file, indent=4)

def ensure_user(user_id):
    data = load_data()
    user_id = str(user_id)

    if user_id not in data:
        data[user_id] = {
            "coins": 0,
            "cards": {}
        }

    save_data(data)

def add_coins(user_id, amount):
    data = load_data()
    user_id = str(user_id)

    if user_id not in data:
        data[user_id] = {"coins": 0, "cards": {}}

    data[user_id]["coins"] += amount
    save_data(data)

def remove_coins(user_id, amount):
    data = load_data()
    user_id = str(user_id)

    if user_id not in data:
        data[user_id] = {"coins": 0, "cards": {}}

    data[user_id]["coins"] = max(0, data[user_id]["coins"] - amount)
    save_data(data)

def get_coins(user_id):
    data = load_data()
    user_id = str(user_id)
    return data.get(user_id, {"coins": 0}).get("coins", 0)

def add_card(user_id, name, rarity):
    data = load_data()
    user_id = str(user_id)

    if user_id not in data:
        data[user_id] = {"coins": 0, "cards": {}}

    key = f"{rarity}:{name}"

    if key not in data[user_id]["cards"]:
        data[user_id]["cards"][key] = {
            "name": name,
            "rarity": rarity,
            "count": 1
        }
    else:
        data[user_id]["cards"][key]["count"] += 1

    save_data(data)

def get_cards(user_id):
    data = load_data()
    user_id = str(user_id)

    return list(data.get(user_id, {"cards": {}}).get("cards", {}).values())
