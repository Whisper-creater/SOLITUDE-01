"""Original 18-second ambient cue. 48 kHz. No recorded sources or samples.
Run in Blender's bundled python.exe (NumPy only). No Blender GUI needed.
"""
from pathlib import Path
import numpy as np, wave,sys,json
root=Path(__file__).resolve().parents[2]
out=root/'assets/B04/audio';out.mkdir(parents=True,exist_ok=True)
rate=48000
N=18*rate
t=np.arange(N,dtype=float)/rate
rng=np.random.default_rng(2170)
tau=np.pi*2
def smooth(s):
    x=np.clip(s,0,1)
    return x*x*(3-2*x)
def contour(a,b,c,d):
    return smooth((t-a)/(b-a))*smooth((d-t)/(d-c))
def stereo(x,pan=0):
    k=(np.asarray(pan)+1)*np.pi/4
    return np.array([x*np.cos(k),x*np.sin(k)])
def band(n,f0,f1):
    freq=np.fft.rfftfreq(n,1/rate)
    a=1/np.sqrt(1+(freq/f1)**8)/np.sqrt(1+(f0/np.maximum(.001,freq))**8)
    x=np.fft.irfft(np.fft.rfft(rng.normal(size=n))*a,n=n)
    return x/x.std()
def voice(f,amp,life,pos=0,drift=.16,phase=0):
    # Vibrato in cents, very slow. A few breathing low partials.
    p=t*tau*f+drift*np.sin(.99*t+phase)+.07*np.sin(2.67*t+2*phase)+phase
    y=np.sin(p)+.26*np.sin(2*p+.55)+.108*np.sin(3*p-.12)+.048*np.sin(4*p+.3)
    return stereo(amp*y*contour(*life),pos)
def ensemble(f,amp,life,pan):
    buf=np.zeros((2,N))
    for detune,w in [(-2,-.32),(0,.12),(3,.39)]:
        k=tau*f*2**(detune/1200)
        phase=rng.uniform(0,tau)
        p=k*t+.3*np.sin(t*1.93+phase)+.07*np.sin(3.1*t)+phase
        y=np.zeros(N)
        for i,x in enumerate([1,.31,.275,.09,.075,.046,.015],1):
            y+=x*np.sin(i*p+np.sin(t*(.25+.09*i)+phase)*.34)*(.73+.27*np.sin(t*1.58+phase*i))
        y+=band(N,f*.75,f*3.5)*.027
        buf+=stereo(y,(pan+w)+.085*np.sin(.48*t+phase))
    return buf*.48*amp*contour(*life)
def frost(f,second,level,pan,decay):
    # Excite a small collection of inharmonic resonances, with slow damped tails.
    u=np.maximum(0,t-second)
    buf=np.zeros((2,N))
    for freq,amp,t60 in [(1,.8,1),(.9981,.23,1.3),(2.005,.23,.76),(2.991,.17,.67),(4.025,.031,.52),(6.186,.027,.27)]:
        q=tau*freq*f*u+.095*np.sin(tau*.8*u)
        sig=amp*np.sin(q)*smooth(u/.168)*np.exp(-u/(decay*t60))
        buf+=stereo(sig,pan+.12*np.sin(1.5*u+freq))
    return buf*level
def reverb(dry,seconds,top):
    length=int(rate*seconds)
    v=np.arange(length)/rate
    # Stereo diffuse late field, sparse quiet pre-reflections.
    l=1<<(length+N-1).bit_length()
    wet=np.zeros((2,N))
    for i in range(2):
        h=band(length,112,top)*np.exp(-6*v/seconds)*smooth((v-.053)/.09)
        h=h/np.linalg.norm(h)
        for delay,value in [(.067,.13),(.133,.19),(.29,.15),(.467,.11)]:
            h[int(rate*(delay+.029*i))]+=value
        source=dry[i]*.62+dry[1-i]*.38
        wet[i]=np.fft.irfft(np.fft.rfft(source,n=l)*np.fft.rfft(h,n=l),n=l)[:N]
    return wet
# D pedal. The low half appears only when the wing clears the frame.
base=voice(73.4162,.29,(.13,4,11.6,17.8),-.03,.22)
base+=voice(36.7081,.19,(3.5,8,11.3,16.9),0,.12,1.8)
base+=voice(110.0,.114,(.7,4.9,9.6,15.6),.12,.21,2.4)
base+=voice(55,.115,(9.5,12.7,14.4,17.75),-.09,.12,.4)
pad=ensemble(146.8324,.188,(.36,3.5,6.2,12),-.19)
pad+=ensemble(220,.142,(1.46,5.8,10.24,16.68),.03)
pad+=ensemble(329.6276,.091,(.64,3.36,5.2,8.5),.33)
pad+=ensemble(174.6141,.178,(4.62,7.56,9.47,13.57),-.24)
pad+=ensemble(261.6256,.094,(7.62,9.8,10.7,13.55),.24)
pad+=ensemble(293.6648,.166,(9.43,12.2,13.5,17.85),.2)
pad+=ensemble(164.8138,.102,(11.51,13.76,14.52,17.22),-.28)
# A high distant answer to the single telemetry flash at 9.1 s.
chime=frost(659.255,2.46,.045,.53,1.48)+frost(440,4.95,.063,-.32,1.7)
chime+=frost(879.8,9.04,.067,-.23,1.58)+frost(587.33,10.56,.085,.22,2.14)
chime+=frost(293.66,13.64,.056,-.31,1.82)
air=np.zeros_like(pad)
for side in range(2):
    air[side]+=.018*band(N,45,163)*contour(0,4.15,10.94,17.94)
    air[side]+=.008*band(N,292,1250)*contour(1.96,4.93,6.66,9.1)
    air[side]+=.011*band(N,183,627)*contour(5,9.12,10.8,15)
    air[side]+=.0028*band(N,910,3350)*contour(.7,4.5,12.3,16.23)
# Thin glass harmonics recede behind the brighter beat at the transmitter.
chime+=frost(1318.51,2.71,.009,.12,1.25)+frost(1174.66,9.38,.013,-.09,1.84)
chime+=frost(880,12.36,.018,.38,1.26)
base*=.82
tail=reverb(.43*pad+chime+air,4.9,2650)
stems={'01_Pedal':base,'02_Harmonics':pad,'03_Link':chime,'04_Frost':air,'05_Return':.66*tail}
full=sum(stems.values())
taper=smooth((t-.056)/1.24)*smooth((17.92-t)/2.66)
gain=10**(float(sys.argv[1])/20) if len(sys.argv)>1 else .457
def encode(path,data):
    data=data.T*(gain*taper[:,None])
    assert np.isfinite(data).all() and abs(data).max()<.995
    q=np.rint(data*8388607+(rng.random(data.shape)-rng.random(data.shape))*.5).astype('<i4')
    with wave.open(str(path),'wb') as f:
        f.setparams((2,3,rate,N,'NONE','not compressed'))
        f.writeframes(q.view(np.uint8).reshape(-1,4)[:,:3].tobytes())
    return dict(peak_dB=round(float(20*np.log10(abs(data).max())),2),
                RMS_dB=round(float(20*np.log10(np.mean(data**2)**.5)),2),
                LR=round(float(np.corrcoef(data.T)[0,1]),4))
stats={name:encode(out/(name+'.wav'),val) for name,val in stems.items()}
stats['Master']=encode(out/'The_Return.wav',full)
print(stats)
(out/'mix.json').write_text(json.dumps(stats,indent=2))
