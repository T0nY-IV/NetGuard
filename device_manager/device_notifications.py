class DeviceNotificationManager:
    def __init__(self):
        self._sent = set()

    def notify_once(self, key: str, title: str, description: str) -> dict:
        if key in self._sent:
            return {}
        self._sent.add(key)
        return {"title": title, "description": description, "key": key}
