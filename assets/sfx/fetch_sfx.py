"""Download and prep the channel's sound effects into assets/sfx/*.wav (run by setup.sh).

The effects come from Mixkit (Sound Effects Free License: free for commercial videos, no credit needed,
but the raw files may not be redistributed). That's why the .wav files are git-ignored and fetched here
instead of living in this public repo. If a download fails, engine_v2 falls back to its synthesized sounds.

The set (Hudson, Dec 16 2026, from two viral "5 sound effects" TikToks):
  synth_hit  frame-1 hit under the headline, ticker landings, big words
  riser      builds into the twist scene (the beat goes lowpass/muffled under it)
  whoosh     dramatic whoosh into a new photo / b-roll scene
  flash      quick-cut swoosh on other scene changes
  shutter    camera shutter on the hook photo and on proof cards (with a white flash)
  click      things popping up on screen (cutouts, cards, bars)
  pop        stickers and emoji
  glitch     the twist cut (with an RGB-split glitch on screen)
"""
import os, subprocess, sys, urllib.request
import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 24000
URL = "https://assets.mixkit.co/active_storage/sfx/{0}/{0}-preview.mp3"
# name: (mixkit id, mixkit title, max seconds, fade-out seconds, peak dBFS)
PICK = {
    "riser": (790, "Cinematic trailer riser", 2.6, 0.05, -3),
    "synth_hit": (677, "Cinematic glass hit suspense", 2.2, 1.2, -4),
    "whoosh": (1492, "Cinematic whoosh fast transition", 1.35, 0.15, -5),
    "shutter": (1434, "Nikon camera shutter", 0.4, 0.05, -6),
    "click": (1117, "Classic click", 0.25, 0.03, -8),
    "pop": (3005, "Explainer video pops whoosh light pop", 0.18, 0.03, -7),
    "flash": (166, "Fast small sweep transition", 0.7, 0.15, -6),
    "glitch": (2951, "Digital glitch break", 0.6, 0.12, -6),
}


def prep(name, mid, mx, fo, pk):
    out = os.path.join(HERE, f"{name}.wav")
    if os.path.exists(out):
        return "kept"
    mp3 = os.path.join(HERE, f".{mid}.mp3")
    urllib.request.urlretrieve(URL.format(mid), mp3)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", mp3, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    os.remove(mp3)
    x = np.frombuffer(raw, np.float32).copy()
    th = np.abs(x).max() * 10 ** (-40 / 20)  # trim leading silence
    st = max(0, int(np.argmax(np.abs(x) > th)) - int(0.005 * SR))
    x = x[st:st + int(mx * SR)]
    n = int(fo * SR)
    x[-n:] *= np.linspace(1, 0, n) ** 1.5
    a = int(0.003 * SR)
    x[:a] *= np.linspace(0, 1, a)
    x *= 10 ** (pk / 20) / np.abs(x).max()
    sf.write(out, x, SR, subtype="PCM_16")
    return "fetched"


if __name__ == "__main__":
    bad = 0
    for name, (mid, title, mx, fo, pk) in PICK.items():
        try:
            print(f"sfx {name}: {prep(name, mid, mx, fo, pk)} (mixkit {mid}, {title})")
        except Exception as e:  # noqa: BLE001
            bad += 1
            print(f"sfx {name}: FAILED ({e}); engine will use its synthesized fallback", file=sys.stderr)
    sys.exit(0)
