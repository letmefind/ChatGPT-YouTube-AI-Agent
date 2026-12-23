"""Original instrumental bed. Place transitions on picture cuts before ducking and mastering."""
import wave


def compose(target, data, shots, pace):
    try:
        import numpy as np
    except ImportError:
        raise ValueError("Install numpy for --music score, or choose glow or off") from None
    rate = 24000
    duration = data[-1][1]
    out = np.zeros((round(rate*duration), 2), dtype=np.float32)
    rng = np.random.default_rng(59)
    phase = 2*np.pi

    def times(s):
        return np.arange(round(s*rate))/rate

    def place(at, signal, pan=0):
        i = round(at*rate)
        start, end = max(0, i), min(i+len(signal), len(out))
        if end > start:
            out[start:end, 0] += signal[start-i:end-i]*(1-pan)**.5
            out[start:end, 1] += signal[start-i:end-i]*(1+pan)**.5

    def hz(note):
        return 440*2**((note-69)/12)

    def pluck(at, note, gain, pan):
        t = times(2.6)
        a = phase*hz(note)*t
        felt = np.sin(a) + .32*np.sin(2.003*a) + .17*np.sin(3.008*a)*np.exp(-5*t)
        place(at, gain*felt*np.exp(-2.7*t)*(1-np.exp(-75*t)), pan)

    def air(at, length, gain):
        t = times(length)
        noise = rng.normal(size=len(t))
        band = np.convolve(noise, np.ones(29)/5.4, 'same')-np.convolve(noise, np.ones(91)/17,'same')
        place(at, band*np.sin(np.pi*t/length)**2*gain, .32)

    beat = {"measured": .88, "balanced": .763, "brisk": .61}[pace]
    chords = [(38,57,62,64,65), (34,53,60,62,65), (41,57,60,65,69), (36,55,60,62,67)]
    for bar in range(int(duration/(beat*8))+1):
        a = bar*beat*8
        chord = chords[bar%4]
        t = times(beat*10)
        env = np.minimum(1,t/1.35)*np.minimum(1,(beat*10-t)/1.8)
        for k, note in enumerate(chord):
            x = phase*hz(note)*t
            pad = np.sin(x+.22*np.sin(3*t))+.55*np.sin(x*1.003)
            place(a, pad*env*(.094 if k==0 else .024), (-1)**k*.31)
        for j in range(8):
            pos = a + beat*j
            if pos < 5 or pos > duration-4:
                continue
            t = times(.46)
            if j%2==0:
                place(pos,.19*np.sin(phase*(hz(chord[0])*t-1.6*np.exp(-45*t)))*np.exp(-9*t))
            if j in (0,3,5,6) and bar%4!=3:
                pluck(pos,chord[(j+bar)%4+1]+(12 if j==5 else 0),.070,(-1)**j*.39)
            if bar%4 in (1,2):
                air(pos+.5*beat,.075,.016)
    for i, ((a,b,_),shot) in enumerate(zip(data,shots)):
        kind = shot["kind"]
        if kind in ("map","document") or shot.get("transition") in ("fade","wipe"):
            air(a-.5,.82,.055)
        if i==0 or kind in ("map","stock") and shots[i-1]["kind"]!=kind:
            t=times(2.1)
            place(a,.31*np.sin(phase*(48*t-2*np.exp(-32*t)))*np.exp(-2.2*t))
        if kind=="chart":
            for j in range(len(shot["points"])):
                k = j/(len(shot["points"])-1)
                pluck(a+(b-a)*(.14+.69*k),[74,69,65,62][j%4],.13,k-.5)
        if shot.get("pin"):
            pluck(a+.13,81,.068,0)
    # A short stereo echo. Keep the final fade in the shared mixer.
    for delay, gain in [(.29,.19),(.48,.1),(.73,.06)]:
        n=round(delay*rate)
        out[n:] += out[:-n,::-1]*gain
    with wave.open(str(target),"wb") as file:
        file.setparams((2,2,rate,0,"NONE","NONE"))
        file.writeframes((np.tanh(out)*32767).astype("<i2").tobytes())
