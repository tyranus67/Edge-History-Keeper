import threading


class BackupMonitor:

    def __init__(self, backup_function, interval_minutes):

        self.backup_function = backup_function
        self.interval_minutes = interval_minutes

        self.stop_event = threading.Event()
        self.running = False

    def start(self):

        if self.running:
            return

        self.running = True
        self.stop_event.clear()

        threading.Thread(
            target=self._loop,
            daemon=True
        ).start()

    def stop(self):

        self.running = False
        self.stop_event.set()

    def _loop(self):

        while not self.stop_event.is_set():

            try:
                self.backup_function()

            except Exception as e:
                print(
                    f"Backup error: {e}"
                )

            wait_seconds = max(
                60,
                self.interval_minutes * 60
            )

            self.stop_event.wait(
                wait_seconds
            )
