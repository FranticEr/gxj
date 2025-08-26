import json
def read_json(config_json_path):
    with open(config_json_path) as f:
        config = json.load(f)
    return config