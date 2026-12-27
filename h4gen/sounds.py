"""The click of the installed game's own buttons.

Like the pictures it is read from the player's copy of the game.  A sound entry
is fifteen bytes (among them the bits of a sample, the channels, the rate and
the number of samples) and then plain samples.
"""

from __future__ import annotations

import ctypes
import io
import struct
import threading
import wave

CLICK = "sound.miscellaneous.button.h4d"
IDLE = 2.0                             # seconds without a click before the sound card is let go


def as_wave(data: bytes, volume: int = 100) -> bytes | None:
    """A sound entry of the game as a WAV file, made quieter to ``volume`` percent.

    Always written with 16 bits: in eight a quiet sound would turn into noise.
    """
    if len(data) < 16:
        return None
    bits, channels, rate = struct.unpack_from("<BBI", data, 3)
    if bits not in (8, 16) or channels not in (1, 2) or not 4000 <= rate <= 96000:
        return None
    if bits == 8:
        samples = [(s - 128) * 256 for s in data[15:]]
    else:
        samples = [s for s, in struct.iter_unpack("<h", data[15:len(data) - (len(data) - 15) % 2])]
    samples = [round(s * volume / 100) for s in samples]
    out = io.BytesIO()
    with wave.open(out, "wb") as sound:
        sound.setnchannels(channels)
        sound.setsampwidth(2)
        sound.setframerate(rate)
        sound.writeframes(struct.pack(f"<{len(samples)}h", *samples))
    return out.getvalue()


class _Header(ctypes.Structure):
    """WAVEHDR of Windows: one piece of sound handed over to be played."""
    _fields_ = [("data", ctypes.c_char_p), ("size", ctypes.c_uint32), ("recorded", ctypes.c_uint32),
                ("user", ctypes.c_void_p), ("flags", ctypes.c_uint32), ("loops", ctypes.c_uint32),
                ("next", ctypes.c_void_p), ("reserved", ctypes.c_void_p)]


class _Player:
    """Plays one sound at a time: a new one cuts off the last, so quick clicks never queue up.

    PlaySound of Windows opens and closes the sound card for every click, which
    takes longer than the click itself.  Here the card stays open while the
    player is clicking, and all of it happens beside the window, never in it.
    """

    def __init__(self):
        self._wanted = threading.Event()
        self._sound = None
        self._thread = None
        self._card = self._kind = self._header = None

    def play(self, sound: bytes) -> None:
        self._sound = sound
        self._wanted.set()
        if self._thread is None:
            self._thread = threading.Thread(target=self._run, daemon=True)
            self._thread.start()

    def _run(self):
        self._dll = dll = ctypes.WinDLL("winmm")
        handle, number = ctypes.c_void_p, ctypes.c_uint32
        dll.waveOutOpen.argtypes = (handle, number, ctypes.c_char_p, handle, handle, number)
        for name in ("waveOutPrepareHeader", "waveOutUnprepareHeader", "waveOutWrite"):
            getattr(dll, name).argtypes = (handle, handle, number)
        dll.waveOutReset.argtypes = dll.waveOutClose.argtypes = (handle,)
        while True:
            if not self._wanted.wait(IDLE if self._card else None):
                self._close()
                continue
            self._wanted.clear()
            with wave.open(io.BytesIO(self._sound)) as sound:
                kind = (sound.getnchannels(), sound.getframerate())
                samples = sound.readframes(sound.getnframes())
            if not self._start(kind, samples):
                self._close()          # the card may have been changed or unplugged
                self._start(kind, samples)

    def _start(self, kind: tuple[int, int], samples: bytes) -> bool:
        self._silence()
        if self._card and self._kind != kind:
            self._close()
        if not self._card:
            channels, rate = kind
            form = struct.pack("<HHIIHHH", 1, channels, rate, rate * channels * 2, channels * 2, 16, 0)
            card = ctypes.c_void_p()
            if self._dll.waveOutOpen(ctypes.byref(card), 0xFFFFFFFF, form, None, None, 0):
                return False           # no sound card, or it is busy
            self._card, self._kind = card, kind
        header = _Header(samples, len(samples))
        size = ctypes.sizeof(header)
        if self._dll.waveOutPrepareHeader(self._card, ctypes.byref(header), size):
            return False
        self._header = header          # Windows reads it while it sounds: it must stay in memory
        return not self._dll.waveOutWrite(self._card, ctypes.byref(header), size)

    def _silence(self):
        if self._header is not None:
            self._dll.waveOutReset(self._card)
            self._dll.waveOutUnprepareHeader(self._card, ctypes.byref(self._header),
                                             ctypes.sizeof(self._header))
            self._header = None

    def _close(self):
        self._silence()
        if self._card:
            self._dll.waveOutClose(self._card)
        self._card = None


_player = _Player()


def play(sound: bytes | None) -> None:
    """Plays without making the window wait; without a sound card nothing happens."""
    if sound and hasattr(ctypes, "WinDLL"):              # only on Windows
        _player.play(sound)
