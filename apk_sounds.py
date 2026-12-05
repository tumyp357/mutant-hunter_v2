import os, wave, struct, math
from kivy.core.audio import SoundLoader

SFX_DIR = "sfx"
os.makedirs(SFX_DIR, exist_ok=True)
_cache = {}
_bgm = None

def _write_wav(path, samples, rate=22050):
    if os.path.exists(path): return
    frames = bytearray()
    for v in samples:
        frames += struct.pack("<h", int(max(-32000, min(32000, v * 32000))))
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(rate); wf.writeframes(frames)

def _tone(freq, dur, kind="bell", slide=0.0, rate=22050):
    n = int(rate * dur)
    out = []
    for i in range(n):
        t, p = i / rate, i / n
        env = math.sin(math.pi * min(1.0, p * 8)) * ((1.0 - p) ** 1.5)
        f = freq + slide * p
        if kind == "zap":
            mod = math.sin(2*math.pi*45*t) * 180
            val = 0.7 * (1 if math.sin(2*math.pi*(f+mod)*t) >= 0 else -1)
        elif kind == "synth":
            val = 0.5 * math.sin(2*math.pi*f*t) + 0.3 * (1 if math.sin(2*math.pi*f*t) >= 0 else -1)
        else:
            val = 0.65 * math.sin(2*math.pi*f*t) + 0.35 * math.sin(2*math.pi*f*2*t)
        out.append(val * env * 0.55)
    return out

def init_audio():
    _write_wav(f"{SFX_DIR}/click.wav", _tone(720, 0.06, "bell", 60))
    _write_wav(f"{SFX_DIR}/hit.wav", _tone(190, 0.16, "synth", -130))
    _write_wav(f"{SFX_DIR}/shock.wav", _tone(650, 0.12, "zap", 220) + _tone(920, 0.14, "zap", -300))
    _write_wav(f"{SFX_DIR}/heal.wav", sum([_tone(f, 0.09) for f in (440, 554, 659, 880)], []))
    _write_wav(f"{SFX_DIR}/catch.wav", sum([_tone(f, 0.11) for f in (523, 659, 784, 1046)], []))
    _write_wav(f"{SFX_DIR}/boss.wav", _tone(120, 0.35, "zap", -55))
    _write_wav(f"{SFX_DIR}/door.wav", _tone(1046, 0.14) + _tone(1318, 0.22))
    _write_wav(f"{SFX_DIR}/coin.wav", _tone(987, 0.07) + _tone(1318, 0.18))
    _write_wav(f"{SFX_DIR}/pc_beep.wav", _tone(587, 0.06, "synth") + _tone(880, 0.08))
    rate = 22050
    notes = [146.83, 146.83, 174.61, 196.00, 146.83, 220.00, 196.00, 174.61] * 4
    step = int(rate * 0.125)
    samples = []
    for idx, f in enumerate(notes):
        lead = f * 2 if idx % 2 == 0 else f * 1.5
        for j in range(step):
            t, p = j / rate, j / step
            env = 1.0 - p * 0.55
            bass = 0.28 * (1 if math.sin(2*math.pi*f*t) >= 0 else -1)
            mel = 0.22 * math.sin(2*math.pi*lead*t)
            samples.append((bass + mel) * env)
    _write_wav(f"{SFX_DIR}/bgm_battle.wav", samples, rate)

def play_sfx(name):
    p = f"{SFX_DIR}/{name}.wav"
    if not os.path.exists(p): return
    if name not in _cache: _cache[name] = SoundLoader.load(p)
    if _cache[name]: _cache[name].play()

def start_bgm():
    global _bgm
    p = f"{SFX_DIR}/bgm_battle.wav"
    if not os.path.exists(p): return
    if not _bgm:
        _bgm = SoundLoader.load(p)
        if _bgm: _bgm.loop = True
    if _bgm and _bgm.state != "play": _bgm.play()

def stop_bgm():
    if _bgm and _bgm.state == "play": _bgm.stop()
