"""Named Tk jobs prevent stale transitions after pause, skip or replay."""

from time import monotonic


class Jobs:
    def __init__(self, root):
        self.root = root
        self.pending = {}

    def after(self, name, ms, action):
        self.cancel(name)

        def run():
            self.pending.pop(name)
            action()

        self.pending[name] = (self.root.after(ms, run), monotonic() + ms / 1000)

    def cancel(self, name):
        job = self.pending.pop(name, None)
        if job:
            self.root.after_cancel(job[0])
            return max(1, round((job[1] - monotonic()) * 1000))
        return None

    def clear(self):
        for name in list(self.pending):
            self.cancel(name)
