"""B08 • Time Echo. NumPy only, no Blender session needed.

Run from the project tree using Blender's python.exe. Pass --ffmpeg <binary>
for integrated loudness, true peak and an in-memory AAC encode/decode check.
All cues are relative to the start of F1. Each picture frame spans 2000 samples.
"""
from pathlib import Path
import argparse
import hashlib
import json
import re
import subprocess
import wave
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "concepts/B07/Audio/The_Return.wav"
DEST = ROOT / "concepts/B08/Audio"
SOURCE_HASH = "ec6166c3cf2649bb78d6d376233f1756fa07c1b17cb6f448303068af137b4f39"
SR, FPS, N, MAX = 48000, 24, 864000, 8388608
PI2 = 2 * np.pi
RNG = np.random.default_rng(218701)


def at(frame):
    return (frame - 1) / FPS


PLATE, AGAIN, HIT, BLACK, RELAY = map(at, (93, 366, 385, 421, 426))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read24(path):
    with wave.open(str(path), "rb") as f:
        assert f.getparams()[:4] == (2, 3, SR, N)
        p = np.frombuffer(f.readframes(N), "u1").reshape(N, 2, 3)
        return ((p[:, :, 2].view("i1").astype("i4") << 16)
                + (p[:, :, 1].astype("i4") << 8) + p[:, :, 0])


def write24(path, q):
    assert q.shape == (N, 2) and abs(q).max() < MAX
    with wave.open(str(path), "wb") as f:
        f.setparams((2, 3, SR, N, "NONE", "not compressed"))
        f.writeframes(q.astype("<i4").view("u1").reshape(-1, 4)[:, :3].tobytes())


def db(amp):
    return round(float(20 * np.log10(max(amp, 1e-9))), 3)


def ramp(x):
    x = np.clip(x, 0, 1)
    return x*x*(3 - 2*x)


def timeline(length):
    return np.arange(round(length * SR)) / SR


def pan(x, p):
    a = (1 + p) * (np.pi / 4)
    return np.stack((np.cos(a)*x, np.sin(a)*x), axis=1)


def noise(t, lo, hi):
    f = np.fft.rfftfreq(len(t), 1/SR)
    bp = 1 / np.sqrt((1 + (lo / np.maximum(f, 1))**8) * (1 + (f/hi)**8))
    x = np.fft.irfft(np.fft.rfft(RNG.standard_normal(len(t))) * bp, n=len(t))
    return x / x.std()


def gain(x, peak_db):
    return x * (10**(peak_db/20) / abs(x).max())


def put(stem, start, x):
    i = round(start * SR)
    stop = min(i + len(x), N)
    stem[i:stop] += x[:stop-i]


def modal(t, modes, attack, position=0., width=.18, bend=0., tau=.09):
    """Decaying inharmonic modes driven by a common strike."""
    y = np.zeros((len(t), 2))
    u = t + bend * tau * (1 - np.exp(-t/tau))
    for freq, level, decay in modes:
        p = PI2 * freq * u + RNG.uniform(-.4, .4)
        a = np.sin(p) * level * np.exp(-t/decay)
        y += pan(a, position + RNG.uniform(-width, width))
    return y * ramp(t/attack)[:, None]


def build():
    # Keep the original music at unity through the first three shots. Hold
    # back its old end fade and stop it within the last five ms before F385.
    t = timeline(18)
    score = read24(SRC) / MAX
    hold = 1 + .09*ramp((t-12.8)/1.4) + 1.27*ramp((t-14.38)/1.78)
    score *= (hold * ramp((HIT-t)/.005))[:, None]

    # The scratch is identified by a two-part string harmonic, repeated
    # with the same resonances at the second appearance of the orange plate.
    motif = np.zeros_like(score)
    u = timeline(1.5)
    glint = modal(u, [(880, 1, .285), (883.7, .34, .46), (1318.51, .43, .2),
                      (2363, .18, .23), (3041, .11, .095), (5071, .03, .049)],
                  .032, .18, .35, .008, .04)
    glint += pan(noise(u, 1200, 5600) * .053 * ramp(u/.011) * np.exp(-u/.064), .35)
    glint *= ramp((1.5-u)/.2)[:, None]
    put(motif, PLATE, gain(glint, -28))
    put(motif, AGAIN-.20, gain(glint[:int(.25*SR)][::-1, ::-1], -35)
        * ramp((np.arange(int(.25*SR))/SR)/.097)[:, None])
    put(motif, AGAIN, gain(glint[:, ::-1], -24.5))
    motif *= ramp((HIT-t)/.024)[:, None]

    # A reversed, channel-swapped reflection of the station's own theme.
    # A lower, slowly diverging fifth becomes apparent as the orbit darkens.
    night = np.zeros_like(score)
    u = timeline(5.39)
    fade = ramp(u/1.52) * ramp((5.39-u)/.74)
    y = pan(.55*np.sin(PI2*55*u+.20*np.sin(PI2*.42*u))
            + .48*np.sin(PI2*110*u+.24*np.cos(PI2*.52*u)), 0.)
    for side in [-1, 1]:
        p = PI2 * (164.8138*u + side*(.14*u + .058*u**2))
        y += pan(np.sin(p)*.25 + np.sin(3*p+.8)*.053
                 + noise(u, 350, 1180)*.051, .79*side)
    ghost = score[round(4.8*SR):round(4.8*SR)+len(u)][::-1, ::-1]
    put(night, 10.61, gain((y + 4.1*ghost) * fade[:, None], -23))

    # Rising, narrowing bowed-steel texture. The shot of the 01 plate
    # resolves out of the higher frequencies before the low end falls away.
    approach = np.zeros_like(score)
    u = timeline(HIT-13.44)
    bowed = np.zeros((len(u), 2))
    for i, p in enumerate([.71, -.68]):
        s = ramp(u/2.48)
        ph = PI2 * (216*u + (16+i*1.15)*u**2)
        friction = (.33 * np.sin(ph + i) + .12 * np.sin(2.004*ph + i*1.4)
                    + .042 * np.sin(4.22*ph) + .13 * noise(u, 420, 2620)
                    + .037 * noise(u, 2600, 5750))
        bowed += pan(friction * ramp(u/1.37) * ramp((u[-1]-u)/.98), p*(1-s))
    bass = PI2 * (40*u + 7.2*u**2 + 1.85*u**3)
    bowed += pan((np.sin(bass) + .24*np.sin(2*bass)) * ramp(u/1.95)
                 * ramp((u[-1]-u)/.017), 0.)
    put(approach, 13.44, gain(bowed, -18.9))

    # Structural conduction inside the rear hub, with a short initial
    # contact, a resonant chassis and decreasing high-frequency fractures.
    body = np.zeros_like(score)
    u = timeline(BLACK-HIT)
    thump = modal(u, [(42, 1.3, .293), (71.5, .66, .222), (97, .38, .314),
                       (143.1, .29, .16), (197, .19, .08), (243.2, .26, .21)],
                  .003, 0, .052, .49, .019)
    thump += pan(noise(u, 38, 165)*.87 * ramp(u/.006)*np.exp(-u/.18), 0.)
    shell = modal(u, [(148, .61, .24), (293.4, .39, .238), (431, .3, .157),
                      (575.2, .24, .143), (748, .22, .14), (1082, .19, .088),
                      (1236, .14, .138), (2158.7, .16, .042), (3441, .1, .028)],
                  .00073, .09, .28, .023, .087)
    edge = pan((noise(u, 620, 9400)*.34 + noise(u, 210, 1510)*.53)
               * ramp(u/.0004)*np.exp(-u/.027), .09)
    y = .85*gain(thump, 0) + .43*gain(shell, 0) + .65*gain(edge, 0)
    for i, delay in enumerate((.009, .022, .035, .061, .087, .153)):
        n = round(delay * SR)
        y[n:] += (.17*.77**i) * (shell + edge)[:-n, ::-1]
    y = np.tanh(y * 1.25) * ramp((1.415-u)/.29)[:, None]
    put(body, HIT, gain(y, -6.3))

    splinters = np.zeros_like(score)
    # The ring walls carry the same long modes. Most of the fracture itself
    # is short, broadband friction rather than a pitched, per-piece chime.
    stress = modal(u, [(107.7, 1., .34), (292.1, .45, .42), (430.2, .28, .31),
                       (863.33, .08, .22), (869.4, .08, .201)],
                   .037, .06, .3, -.014, .19)
    stress *= ramp((1.345-u)/.33)[:, None]
    for p in (-.48, .51):
        layers = (.84*noise(u, 91, 317) + .38*noise(u, 325, 1030)
                  + .16*noise(u, 1070, 3760)*np.exp(-u/.25))
        grain = .65 + .34 * noise(u, 9, 63)
        stress += pan(layers * grain * ramp(u/.011) * np.exp(-u/.237)
                      * ramp((1.405-u)/.35), p)
    put(splinters, HIT, gain(stress, -15.3))
    for delay in sorted(RNG.uniform(.026, .87, size=71)**1.75):
        u = timeline(.228)
        f = RNG.uniform(430., 1730.)
        pos = RNG.uniform(-.45, .84)
        clink = modal(u, [(f, .65, .009), (1.711*f, .44, .015), (3.15*f, .18, .016),
                          (5.26*f, .07, .009)], .00043, pos, .075, .017, .025)
        clink += pan(noise(u, f*.7, 5890)*1.41*ramp(u/.0004)*np.exp(-u/.008), pos)
        put(splinters, HIT+delay, gain(clink, RNG.uniform(-32, -21) - delay*20)
            * ramp((.224-u)/.078)[:, None])

    # One latch, including an internal contact bounce. No music or bed under it.
    relay = np.zeros_like(score)
    u = timeline(.161)
    click = modal(u, [(507, .41, .013), (1079, .52, .021), (1683, .58, .017),
                      (2649, .38, .013), (3974, .31, .006), (5802, .12, .003)],
                  .00029, -.04, .14)
    click += pan(noise(u, 1250, 9600)*2.28*ramp(u/.00018)*np.exp(-u/.0023), .013)
    latch = modal(u, [(281, 1., .016), (595, .6, .022), (1212, .24, .018),
                      (2459, .37, .009)], .00037, -.045, .062, .08, .018)
    n = round(.0097*SR)
    click[n:] += latch[:-n] + .70*click[:-n, ::-1]
    put(relay, RELAY, gain(click * ramp((.16-u)/.044)[:, None], -20.5))

    return {"01_The_Return": score, "02_Scratch": motif, "03_Night": night,
            "04_Approach": approach, "05_Contact": body,
            "06_Fractures": splinters, "07_Relay": relay}


def measure(path, q):
    s = q/MAX
    live = np.flatnonzero(np.any(q != 0, axis=1))
    return {"sha256": digest(path), "peak_dBFS": db(abs(s).max()),
            "rms_dBFS": db(np.mean(s*s)**.5),
            "active_samples_inclusive": [int(live[0]), int(live[-1])]}


def inspect_ffmpeg(binary, path, q):
    p = subprocess.run([binary, "-hide_banner", "-i", str(path), "-af",
                        "ebur128=peak=true", "-f", "null", "-"],
                       check=True, stderr=subprocess.PIPE)
    s = p.stderr.decode(errors="replace").rsplit("Summary:", 1)[-1]
    report = {k: float(re.search(r"\b"+k+r":\s*(-?[\d.]+)", s)[1])
              for k in ("I", "LRA", "Peak")}
    # Fragmented MP4 is not used for delivery, so test raw AAC with its
    # one-frame encoder delay. MP4 timestamp compensation is up to the muxer.
    enc = subprocess.run([binary, "-v", "error", "-i", str(path), "-c:a", "aac",
                          "-b:a", "256k", "-f", "adts", "pipe:1"],
                         check=True, stdout=subprocess.PIPE)
    dec = subprocess.run([binary, "-v", "error", "-f", "aac", "-i", "pipe:0",
                          "-f", "f32le", "pipe:1"], input=enc.stdout,
                         check=True, stdout=subprocess.PIPE)
    x = np.frombuffer(dec.stdout, "<f4").reshape(-1, 2)[1024:N+1024]
    assert x.shape == (N, 2)
    report["AAC256_corr"] = round(float(np.corrcoef(x.ravel(), q.ravel())[0, 1]), 6)
    report["AAC256_peak_dBFS"] = db(abs(x).max())
    report["AAC256_last_75ms_dBFS"] = db(abs(x[-3600:]).max())
    report["AAC256_relay_peak_dBFS"] = db(abs(x[round(BLACK*SR):]).max())
    assert report["AAC256_corr"] > .985 and report["AAC256_peak_dBFS"] < -1
    assert report["AAC256_last_75ms_dBFS"] < -70
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ffmpeg")
    args = parser.parse_args()
    source = digest(SRC)
    if source != SOURCE_HASH:
        raise ValueError("B07 The_Return.wav differs from the authored master")
    stems = DEST/"Stems"
    stems.mkdir(exist_ok=True, parents=True)
    report = {"fps": FPS, "rate": SR, "channels": 2, "bits": 24, "samples": N,
              "source_sha256": source, "stems": {}}
    total = np.zeros((N, 2), dtype=np.int64)
    for name, audio in build().items():
        path = stems / (name+".wav")
        assert np.isfinite(audio).all()
        q = np.rint(audio * MAX).astype(np.int32)
        write24(path, q)
        check = read24(path)
        assert np.array_equal(check, q)
        report["stems"][name] = measure(path, check)
        total += check
    path = DEST/"Mix8.wav"
    write24(path, total)
    check = read24(path)
    assert np.array_equal(check, total)
    assert not check[round(BLACK*SR):round(RELAY*SR)].any()
    assert not check[-6000:].any()
    assert not read24(stems/"01_The_Return.wav")[round(HIT*SR):].any()
    assert abs(check).max() < .85*MAX
    report["master"] = measure(path, check)
    report["master"]["LR"] = round(float(np.corrcoef(check.T)[0, 1]), 6)
    report["master"]["sum_error_LSB"] = int(abs(check-total).max())
    if args.ffmpeg:
        report["ebur128_AAC"] = inspect_ffmpeg(args.ffmpeg, path, check)
    result = json.dumps(report, indent=2)
    (DEST/"mix8.json").write_text(result+"\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
