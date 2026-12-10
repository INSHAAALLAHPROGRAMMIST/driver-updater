"""Bitta fon oqimi. COM obyektlari ochilgan oqimida qolishi uchun hamma ish shu yerda bajariladi."""

import queue
import threading


class Worker:
    def __init__(self, post):
        self._post = post  # natijani oyna oqimiga uzatadi
        self._jobs = queue.Queue()
        threading.Thread(target=self._loop, daemon=True).start()

    def submit(self, job, done):
        """job() fon oqimida; done(natija, xato) oyna oqimida."""
        self._jobs.put((job, done))

    def _loop(self):
        import pythoncom

        pythoncom.CoInitialize()
        while True:
            job, done = self._jobs.get()
            result = error = None
            try:
                result = job()
            except Exception as exc:  # har qanday xato oynada ko'rsatiladi
                error = exc
            self._post(lambda d=done, r=result, e=error: d(r, e))
