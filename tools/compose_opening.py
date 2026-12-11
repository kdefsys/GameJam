"""Render the prologue's original, timed score and ambience to a stereo WAV."""
from array import array
import math
from pathlib import Path
from random import Random
import sys
import wave


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from opening import OPENING_DURATION, SHOTS

RATE = 24000
SAMPLES = round(RATE * OPENING_DURATION)


def render():
    left, right = ([0.0] * SAMPLES for _ in range(2))
    random = Random(217)

    def mix(start, duration, pan, voice):
        base = round(start * RATE)
        for i in range(min(round(duration * RATE), SAMPLES - base)):
            sample = voice(i / RATE)
            left[base + i] += sample * (1 - .65 * pan)
            right[base + i] += sample * (.35 + .65 * pan)

    def pluck(start, midi, gain, pan, decay=2.65):
        pitch = 440 * 2 ** ((midi - 69) / 12)

        def voice(t):
            phase = math.tau * pitch * t + .037 * math.sin(t * 37)
            envelope = (1 - math.exp(-t * 520)) * math.exp(-t * decay)
            tone = (math.sin(phase) + .35 * math.sin(phase * 2.001) * math.exp(-t * 2)
                    + .20 * math.sin(phase * 3.005) * math.exp(-t * 5))
            string = math.sin(phase * 6.03) * math.exp(-t * 37) * .09
            return gain * envelope * (tone + string)

        mix(start, 2.6, pan, voice)
        mix(start + .145, 1.9, 1 - pan, lambda t: voice(t) * .13)
        mix(start + .318, 1.4, pan, lambda t: voice(t) * .073)

    def breath(start, duration, gain, low, high, pan):
        slow = fast = 0.0

        def voice(t):
            nonlocal slow, fast
            noise = random.uniform(-1, 1)
            slow += (noise - slow) * low
            fast += (noise - fast) * high
            swell = math.sin(math.pi * t / duration) ** 1.65
            return (fast - slow) * swell * gain

        mix(start, duration, pan, voice)

    def drum(start, gain, tone, pan):
        def voice(t):
            envelope = (1 - math.exp(-540 * t)) * math.exp(-8.4 * t)
            body = math.sin(math.tau * (tone * t + 1.7 * (1 - math.exp(-t * 43))))
            skin = random.uniform(-1, 1) * .22 * math.exp(-36 * t)
            return gain * envelope * (body + skin)

        mix(start, 1.25, pan, voice)
        mix(start + .19, .8, 1 - pan, lambda t: voice(t) * .16)

    cuts = [round(sum(shot.seconds for shot in SHOTS[:i]), 2) for i in range(len(SHOTS))]
    breath(0, 8.1, .20, .017, .11, .42)
    breath(cuts[1] - .12, 1.0, .43, .032, .19, .76)
    breath(cuts[2], 1.36, .31, .019, .083, .33)
    breath(cuts[4], 8.9, .12, .012, .052, .52)
    breath(cuts[-1] - .25, 4.8, .22, .012, .093, .62)
    for t, pitch, gain, pan in (
        (.14, 50, .13, .45), (.42, 62, .26, .59), (1.00, 66, .21, .40), (1.41, 69, .22, .53),
        (2.18, 64, .16, .42), (2.75, 66, .14, .58), (3.09, 62, .16, .48),
        (4.35, 45, .16, .64), (5.16, 50, .11, .28), (6.42, 51, .095, .67),
        (9.76, 45, .12, .55), (10.91, 50, .13, .38), (11.52, 57, .11, .52),
        (12.98, 50, .16, .47), (13.84, 57, .17, .64), (14.58, 60, .18, .38), (15.6, 62, .15, .57),
        (16.82, 57, .15, .37), (16.98, 69, .20, .54), (17.31, 74, .15, .45), (17.72, 76, .14, .63),
        (18.55, 74, .17, .48), (19.51, 69, .15, .57), (20.09, 74, .12, .43),
        (21.19, 50, .16, .47), (21.28, 62, .21, .49), (21.88, 66, .15, .60), (22.29, 69, .18, .45),
        (23.06, 74, .17, .53), (23.76, 62, .13, .47),
    ):
        pluck(t, pitch, gain, pan)
    drum(cuts[1], .50, 71, .64)
    drum(cuts[1] + .58, .26, 82, .27)
    drum(cuts[2], .66, 48, .47)
    for i, t in enumerate((9.91, 10.22, 10.65, 11.10)):
        drum(t, .091 - i * .014, 86, .67 - .06 * i)
    for t, strength in ((16.76, .11), (20.96, .34), (21.28, .17)):
        drum(t, strength, 52, .51)

    samples = array("h")
    for i, (a, b) in enumerate(zip(left, right)):
        edge = min(1, (SAMPLES - i) / (RATE * .54))
        samples.extend(round(28000 * math.tanh(channel * 1.23) * edge) for channel in (a, b))
    path = ROOT / "assets/audio/music/opening.wav"
    with wave.open(str(path), "wb") as file:
        file.setparams((2, 2, RATE, 0, "NONE", "not compressed"))
        file.writeframes(samples.tobytes())


if __name__ == "__main__":
    render()
