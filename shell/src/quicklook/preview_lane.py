"""Runs preview_job.py for the Quick Look worker: one preview at a time, the newest first, none left behind.

Everything here runs on the worker's main loop. `later(milliseconds, function)` calls a function once and
returns something `forget` cancels; `soon(function, *arguments)` calls it from another thread's hands.
"""
import json
import os
import signal
import subprocess
import sys
import threading
from pathlib import Path

START = 10_000  # until a new process answers at all
PATIENCE = 200  # until a process that is busy with an older request is killed
AWAKE = 2_000  # until an idle one takes a request; its memory may have to be read back from disk
LONGEST = 45_000  # for one preview; the programs it runs have shorter limits of their own
IDLE = 20_000  # the process stays this long after Quick Look closed, for the next file


class Lane:
    def __init__(self, answer, later, forget, soon, command=None):
        self.answer, self.later, self.forget, self.soon = answer, later, forget, soon
        self.command = command or [sys.executable, str(Path(__file__).with_name('preview_job.py'))]
        self.process = None
        self.ready = False
        self.serial = 0
        self.request = None  # the newest one, until it is finished
        self.busy = 0  # serial of the one being worked on
        self.kills = 0  # in a row, without a request taken up in between
        self.timer = self.reason = self.quiet = None

    def submit(self, request):
        self.serial += 1
        self.request = dict(request, serial=self.serial)
        self._stay()
        if not self.process:
            self._start()
        elif self.ready:
            self._pass_on(self.request)

    def cancel(self):
        """Nothing is wanted any more."""
        self.request = None
        if self.busy:
            self.serial += 1
            self._pass_on({'action': 'nothing', 'serial': self.serial})

    def rest(self):
        """Quick Look closed: the process leaves too, unless it is needed again soon."""
        self.cancel()
        if self.process and self.quiet is None:
            self.quiet = self.later(IDLE, self._leave)

    def stop(self):
        self._stay()
        process, self.process = self.process, None
        self.ready, self.busy = False, 0
        self._watch(None)
        if process:
            # The programs it runs share its group. Waiting for the end is up to the reading thread.
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.stdin.close()

    def _stay(self):
        if self.quiet is not None:
            self.forget(self.quiet)
            self.quiet = None

    def _leave(self):
        self.quiet = None
        self.stop()
        return False

    def _watch(self, milliseconds, reason=None):
        if self.timer is not None:
            self.forget(self.timer)
        self.reason = reason
        self.timer = None if milliseconds is None else self.later(milliseconds, self._stuck)

    def _start(self):
        try:
            self.process = subprocess.Popen(self.command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, start_new_session=True)
        except OSError as error:  # Too little memory for one more process, for example.
            request, self.request = self.request, None
            if request:
                self.answer(request, 'failed', f'This file cannot be previewed: {error.strerror}.')
            return
        os.set_blocking(self.process.stdin.fileno(), False)
        self._watch(START, 'start')
        threading.Thread(target=self._read, args=(self.process,), daemon=True).start()

    def _read(self, process):
        for line in process.stdout:
            self.soon(self._heard, process, line)
        process.wait()
        process.stdout.close()
        self.soon(self._ended, process)

    def _pass_on(self, request):
        try:
            os.write(self.process.stdin.fileno(), (json.dumps(request) + '\n').encode())
        except (BlockingIOError, BrokenPipeError):
            pass  # It reads nothing any more, which _stuck or _ended deals with.
        # A row of requests, such as a held arrow key, does not extend the time the first one gave.
        if self.reason != 'newer':
            self._watch(min(AWAKE, PATIENCE << self.kills) if self.busy else AWAKE, 'newer')

    def _heard(self, process, line):
        if process is not self.process:
            return False
        message = json.loads(line)
        kind = message['type']
        if kind == 'ready':
            self.ready = True
            self._watch(None)
            if self.request:
                self._pass_on(self.request)
            return False
        serial = message['serial']
        current = self.request is not None and serial == self.request['serial']
        if kind == 'started':
            self.busy = serial
            if serial == self.serial:
                self.kills = 0
                self._watch(LONGEST, 'longest')
        elif kind == 'data' and current:
            self.answer(self.request, 'data', message['data'])
        elif kind in ('done', 'failed'):
            self.busy = 0
            if serial == self.serial:
                self._watch(None)
            if current:
                request, self.request = self.request, None
                self.answer(request, kind, message.get('message', ''))
        return False

    def _stuck(self):
        self.timer = None
        request, reason = self.request, self.reason
        self.kills = min(4, self.kills + 1)
        self.stop()
        if request and reason == 'newer':
            self._start()
        elif request:
            self.request = None
            self.answer(request, 'failed', 'This file takes too long to preview.')
        return False

    def _ended(self, process):
        if process is not self.process:
            return False
        request = self.request
        self.request = None
        self.stop()
        if request:
            self.answer(request, 'failed', 'This file cannot be previewed.')
        return False
