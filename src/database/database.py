import json
import os

class Database:
    def __init__(self, db_file='database.json'):
        self.db_file = db_file
        self.ensure_db_exists()

    def ensure_db_exists(self):
        if not os.path.exists(self.db_file):
            with open(self.db_file, 'w') as f:
                json.dump({}, f)

    def save(self, key, value):
        with open(self.db_file, 'r+') as f:
            data = json.load(f)
            data[key] = value
            f.seek(0)
            json.dump(data, f, indent=4)

    def load(self, key):
        with open(self.db_file, 'r') as f:
            data = json.load(f)
            return data.get(key)

    def load_all(self):
        with open(self.db_file, 'r') as f:
            return json.load(f)

    def delete(self, key):
        with open(self.db_file, 'r+') as f:
            data = json.load(f)
            if key in data:
                del data[key]
                f.seek(0)
                f.truncate()
                json.dump(data, f, indent=4)
