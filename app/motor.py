"""Isolated, reusable transcription process for a single batch."""

import json
import subprocess as sp
from pathlib import Path

from recursos import worker


class Speech:
    def __init__(self):
        self.proc = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        if self.proc:
            self.proc.stdin.close()
            try:
                self.proc.wait(timeout=5)
            except sp.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()
            self.proc.stdout.close()
            self.proc = None

    def read(self, folder, language):
        if not self.proc:
            self.proc = sp.Popen(
                [
                    worker("asr"),
                    "-s",
                    "-X",
                    "utf8",
                    Path(__file__).with_name("subtitulos.py"),
                    "--serve",
                ],
                stdin=sp.PIPE,
                stdout=sp.PIPE,
                stderr=sp.DEVNULL,
                text=True,
                encoding="utf8",
                creationflags=sp.CREATE_NO_WINDOW,
            )
        try:
            self.proc.stdin.write(json.dumps([str(folder), language]) + "\n")
            self.proc.stdin.flush()
            line = self.proc.stdout.readline()
            if not line:
                raise BrokenPipeError()
        except BrokenPipeError:
            self.__exit__()
            raise RuntimeError("Falló el motor local de voz. Comprueba los modelos instalados.")
        reply = json.loads(line)
        if "error" in reply:
            raise RuntimeError(reply["error"])
        return reply["device"]
