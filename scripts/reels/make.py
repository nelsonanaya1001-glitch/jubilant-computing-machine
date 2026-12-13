"""Render the reels: a silent cut and a voiced cut of each, plus covers.

    python3 scripts/reels/make.py --shots SHOTS_DIR --out OUT_DIR [name ...] [--jobs 4] [--no-qa]

SHOTS_DIR holds the full-page phone captures from capture.cjs (and
investinghouse-desktop.png for the browser shot). With no names, renders
every reel. The voiced cut runs at the pace of the voiceover, laid over an
original music bed (music.py) that ducks under him, loudness-normalised; the
silent cut is the same reel on a compressed
timeline (kit.Pace), 11-15 s, made to have music laid under it.

The voice is Kokoro (open weights, runs locally -- scripts never leave the
machine): pip install kokoro-onnx soundfile scipy. With faster-whisper
installed, every voiced cut (voice over music, as posted) is transcribed back
and printed next to its script, because nobody listening is the only other way
to catch a mispronounced name or music that buries a word.
"""
import argparse
import difflib
import re
import subprocess
import sys
import traceback
from multiprocessing import Pool
from pathlib import Path

import soundfile as sf

from kit import Checker, Voice, encode, mux_voice
import looks_sites
import music
import looks_brand

REELS = {**looks_sites.REELS, **looks_brand.REELS}


def silent_target(full):
    """Music-only cuts run 11-15 s: about half the spoken length."""
    return min(15.0, max(11.0, full * 0.55))


def build(args):
    name, shots, out = args
    try:
        cls = REELS[name]
        vo = Voice(cls.VOICE)
        chk = Checker(name)
        reel = cls(vo, chk, Path(shots))
        chk.verify()
        pace = vo.paced(silent_target(vo.dur))
        short = cls(pace, Checker(name), Path(shots))
        silent, voiced, wav = out / f"{name}-silent.mp4", out / f"{name}-voice.mp4", out / f"{name}-vo.wav"
        full = out / f".{name}-full.mp4"
        covers = [(t, str(out / f"{name}-{suffix}.png")) for t, suffix in reel.covers()]
        encode(reel.frame, vo.dur, str(full), covers)
        vo.write(str(wav))
        cfg = dict(music.STYLE_FOR[name])
        drop = cfg.pop("intro_until", None)
        track = music.render(cfg.pop("style"), vo.dur, intro_until=vo[drop][0] - 0.2 if drop else None, **cfg)
        mixed = out / f".{name}-mix.wav"
        sf.write(str(mixed), music.bed(vo.track(), Voice.SR, track).T, music.SR)
        mux_voice(str(full), str(mixed), str(voiced))
        full.unlink()
        mixed.unlink()
        encode(short.frame, pace.dur, str(silent))
        return name, (vo.dur, pace.dur), None
    except Exception:
        return name, 0, traceback.format_exc()


def words(s):
    return re.sub(r"[^a-z0-9 ]", " ", s.lower()).split()


def qa(out, names):
    try:
        import numpy as np
        from faster_whisper import WhisperModel
    except ImportError:
        print("(faster-whisper not installed: skipping transcript check)")
        return
    m = WhisperModel("base.en", device="cpu", compute_type="int8")
    for name in names:
        wav = out / f"{name}-voice.mp4"
        if not wav.exists():
            continue
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(wav), "-ac", "1", "-ar", "16000",
                              "-f", "f32le", "-"], capture_output=True, check=True).stdout
        segs, _ = m.transcribe(np.frombuffer(raw, np.float32), beam_size=5)
        heard = " ".join(s.text.strip() for s in segs)
        said = " ".join(it["say"] for it in REELS[name].VOICE)
        r = difflib.SequenceMatcher(None, words(said), words(heard)).ratio()
        print(f"\n[{name}] word match {r:.0%}\n  script: {said}\n  heard:  {heard}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="*")
    ap.add_argument("--shots", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--no-qa", action="store_true")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    names = a.names or list(REELS)
    # Synthesise every line up front in this process, so the workers only
    # ever read the cache instead of each loading the voice model.
    for n in names:
        Voice(REELS[n].VOICE)
    failed = False
    with Pool(min(a.jobs, len(names))) as pool:
        for name, dur, err in pool.imap_unordered(build, [(n, a.shots, out) for n in names]):
            if err:
                failed = True
                print(f"FAIL {name}\n{err}", file=sys.stderr)
            else:
                print(f"ok   {name:<15} voiced {dur[0]:5.1f}s   silent {dur[1]:5.1f}s")
    if not a.no_qa:
        qa(out, names)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
