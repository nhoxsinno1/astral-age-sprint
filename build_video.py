#!/usr/bin/env python3
"""Build the Astral Age pilot video.

Reads shots/shot-1..8.webp (AI-generated original stills, 1080x1920),
assembles a 60 s vertical MP4 (8 shots x 7.5 s, slow Ken Burns zoom so
every still is a frame of a shot that plays), synthesizes an original
ambient synth-pad soundtrack (layered sines, no borrowed music), and
writes video.mp4 (H.264 + AAC, 1080x1920, 60 s).

Run from the repository root:  python3 build_video.py
Requires: ffmpeg + ffprobe on PATH. Deterministic given the same shots.
"""
import math
import os
import struct
import subprocess
import wave

ROOT = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.path.join(ROOT, "shots")
WORK = os.path.join(ROOT, ".build")
FPS = 30
SHOT_SEC = 7.5
N_SHOTS = 8
W, H = 1080, 1920
DURATION = N_SHOTS * SHOT_SEC  # 60 s


def run(cmd):
    print("+", " ".join(cmd))
    subprocess.run(cmd, check=True)


def build_audio(path):
    """Original ambient pad: 4 chords x 15 s, layered sines + tremolo."""
    sr = 44100
    n = int(DURATION * sr)
    # chords: (root, fifth, octave, third) frequencies
    chords = [
        (110.00, 164.81, 220.00, 261.63),  # Am
        (87.31, 130.81, 174.61, 220.00),   # F
        (130.81, 196.00, 261.63, 329.63),  # C
        (98.00, 146.83, 196.00, 246.94),   # G
    ]
    frames = bytearray()
    for i in range(n):
        t = i / sr
        seg = min(int(t / 15.0), 3)
        # 2 s crossfade between chords
        nxt = min(seg + 1, 3)
        ft = (t - seg * 15.0)
        w_next = max(0.0, (ft - 13.0) / 2.0) if seg < 3 else 0.0
        w_cur = 1.0 - w_next
        val_l = val_r = 0.0
        for j, f in enumerate(chords[seg]):
            lfo = 0.75 + 0.25 * math.sin(2 * math.pi * (0.07 + 0.03 * j) * t + j)
            val_l += 0.22 * lfo * math.sin(2 * math.pi * f * t)
            val_r += 0.22 * lfo * math.sin(2 * math.pi * (f * 1.003) * t)
        for j, f in enumerate(chords[nxt]):
            lfo = 0.75 + 0.25 * math.sin(2 * math.pi * (0.07 + 0.03 * j) * t + j + 1)
            val_l += 0.22 * lfo * math.sin(2 * math.pi * f * t) * w_next
            val_r += 0.22 * lfo * math.sin(2 * math.pi * (f * 1.003) * t) * w_next
        # shimmer: quiet high sine, slow swell
        shimmer = 0.05 * (0.5 + 0.5 * math.sin(2 * math.pi * t / 30.0))
        val_l += shimmer * math.sin(2 * math.pi * 880.0 * t)
        val_r += shimmer * math.sin(2 * math.pi * 882.0 * t)
        # master fade in/out + soft clip
        fade = min(1.0, t / 2.0, (DURATION - t) / 2.0)
        val_l = math.tanh(val_l * 0.9) * fade * 0.8
        val_r = math.tanh(val_r * 0.9) * fade * 0.8
        frames += struct.pack(
            "<hh",
            max(-32767, min(32767, int(val_l * 32767))),
            max(-32767, min(32767, int(val_r * 32767))),
        )
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(bytes(frames))
    print("wrote", path)


def build_segments():
    os.makedirs(WORK, exist_ok=True)
    seg_paths = []
    for i in range(1, N_SHOTS + 1):
        src = os.path.join(SHOTS, f"shot-{i}.webp")
        seg = os.path.join(WORK, f"seg-{i}.mp4")
        frames = int(SHOT_SEC * FPS)
        vf = (
            f"zoompan=z='1+0.10*on/{frames - 1}':d={frames}:"
            f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
            f"s={W}x{H}:fps={FPS},format=yuv420p"
        )
        run([
            "ffmpeg", "-v", "error", "-y",
            "-loop", "1", "-i", src,
            "-vf", vf, "-t", str(SHOT_SEC),
            "-c:v", "libx264", "-preset", "medium", "-crf", "20",
            seg,
        ])
        seg_paths.append(seg)
    return seg_paths


def main():
    os.makedirs(WORK, exist_ok=True)
    audio = os.path.join(WORK, "audio.wav")
    build_audio(audio)
    segs = build_segments()
    lst = os.path.join(WORK, "concat.txt")
    with open(lst, "w") as fh:
        for s in segs:
            fh.write(f"file '{s}'\n")
    out = os.path.join(ROOT, "video.mp4")
    run([
        "ffmpeg", "-v", "error", "-y",
        "-f", "concat", "-safe", "0", "-i", lst,
        "-i", audio,
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart",
        "-shortest", out,
    ])
    print("wrote", out)


if __name__ == "__main__":
    main()
