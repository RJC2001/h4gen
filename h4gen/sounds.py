"""The click of the installed game's own buttons.

Like the pictures it is read from the player's copy of the game.  A sound entry
is fifteen bytes (among them the bits of a sample, the channels, the rate and
the number of samples) and then plain samples.
"""

from __future__ import annotations

import io
import struct
import threading
import wave

try:
    import winsound
except ImportError:                    # not on Windows
    winsound = None

CLICK = "sound.miscellaneous.button.h4d"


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


def play(sound: bytes | None) -> None:
    """Plays without making the window wait."""
    if winsound is None or not sound:
        return

    def run():
        try:
            winsound.PlaySound(sound, winsound.SND_MEMORY | winsound.SND_NODEFAULT)
        except RuntimeError:
            pass                       # no sound card, or it is busy
    threading.Thread(target=run, daemon=True).start()
