import numpy as np
import wave
import struct

sr = 44100

def make_sound(freq, duration, filename):
    t = np.linspace(0, duration, int(sr*duration), False)
    wave_data = np.sin(2*np.pi*freq*t) * np.exp(-3*t)   # soft realistic thump
    wave_data = (wave_data * 32767).astype(np.int16)

    with wave.open(filename, 'w') as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(sr)
        for sample in wave_data:
            f.writeframes(struct.pack('h', sample))

make_sound(200, 0.20, "assets/jump.wav")
make_sound(120, 0.25, "assets/hit.wav")

print("DONE — WAV files created in assets ✅")
