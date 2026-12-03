"""Publish a verified staging directory after transient Windows sharing violations."""
import time


def publish(stage, destination):
    for attempt in range(10):
        if destination.exists():
            raise FileExistsError(destination)
        try:
            stage.rename(destination)
            return
        except PermissionError:
            if attempt == 9:
                raise
            time.sleep(0.5 * (attempt + 1))
