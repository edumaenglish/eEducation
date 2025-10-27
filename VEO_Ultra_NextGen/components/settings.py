
import json
import os

class SettingsManager:
    def __init__(self):
        self.settings_file = "config/settings.json"
        os.makedirs("config", exist_ok=True)

    def save_settings(self, settings):
        try:
            with open(self.settings_file, 'w') as f:
                json.dump(settings, f, indent=4)
            return True
        except:
            return False

    def load_settings(self):
        try:
            if os.path.exists(self.settings_file):
                with open(self.settings_file, 'r') as f:
                    return json.load(f)
        except:
            pass
        return None

    def get_setting(self, section, key):
        settings = self.load_settings()
        if settings and section in settings and key in settings[section]:
            return settings[section][key]
        return None

    def set_setting(self, section, key, value):
        settings = self.load_settings()
        if not settings:
            settings = {}
        if section not in settings:
            settings[section] = {}
        settings[section][key] = value
        self.save_settings(settings)
