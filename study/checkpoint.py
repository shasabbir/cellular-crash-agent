"""Linux process checkpoints for matched NR trajectories using the native adapter."""

import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import tempfile
import time
import uuid

from scenario import fingerprint, write_input


class Branch:
    def __init__(self, parent, connection, pid):
        self.parent, self.connection, self.pid = parent, connection, pid
        self.stdin = connection.makefile("w", encoding="utf-8")
        self.stdout = connection.makefile("r", encoding="utf-8", errors="replace")
        self.status = None

    def wait(self, timeout=None):
        if self.status is None:
            line = self.parent.stdout.readline().strip()
            if not line.startswith("CHECKPOINT_EXIT,"):
                raise RuntimeError(f"Checkpoint parent did not report branch status: {line}")
            self.status = int(line.split(",")[1])
        return self.status

    def poll(self):
        return self.status

    def terminate(self):
        try:
            os.kill(self.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass

    def kill(self):
        try:
            os.kill(self.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass

    def close(self):
        self.connection.close()


class Checkpoint:
    def __init__(self, binary, config, episode, directory):
        self.binary = Path(binary).resolve()
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.input = self.directory / "checkpoint.input"
        write_input(self.input, config, episode)
        self.identity = fingerprint({"episode": episode, "config": config})
        self.session = uuid.uuid4().hex
        self.log = (self.directory / "checkpoint-parent.log").open("w", encoding="utf-8")
        self.temp = tempfile.TemporaryDirectory(prefix="nr-checkpoint-")
        self.socket_path = str(Path(self.temp.name) / "control.sock")
        self.listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.listener.bind(self.socket_path)
        self.listener.listen(1)
        self.listener.settimeout(30)
        started = time.monotonic()
        self.parent = subprocess.Popen([str(self.binary), str(self.input.resolve()), "--checkpoint"],
                                       stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.log,
                                       text=True, encoding="utf-8", env={**os.environ, "LC_ALL": "C"})
        if self.parent.stdout.readline().strip() != "CHECKPOINT_READY":
            self.close()
            raise RuntimeError("The simulator did not initialize the shared checkpoint")
        self.initialization_seconds = time.monotonic() - started

    def branch(self, stderr_path, source=None):
        parent = source if source else self.parent
        parent.stdin.write(f"branch {json.dumps(self.socket_path)} {json.dumps(str(stderr_path.resolve()))}\n")
        parent.stdin.flush()
        line = parent.stdout.readline().strip()
        if not line.startswith("CHECKPOINT_BRANCH,"):
            raise RuntimeError(f"Checkpoint parent did not spawn branch: {line}")
        pid = int(line.split(",")[1])
        try:
            connection, _ = self.listener.accept()
        except BaseException:
            os.kill(pid, signal.SIGTERM)
            parent.stdout.readline()
            raise
        return Branch(parent, connection, pid)

    def close(self):
        if self.parent.poll() is None:
            self.parent.stdin.write("stop\n")
            self.parent.stdin.flush()
            self.parent.stdin.close()
            try:
                self.parent.wait(10)
            except subprocess.TimeoutExpired:
                self.parent.kill()
                self.parent.wait()
        self.parent.stdout.close()
        self.log.close()
        self.listener.close()
        self.temp.cleanup()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
