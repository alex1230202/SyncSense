"""OFDM baseband, timestamping and localization. Units: seconds, metres, Hz."""
import numpy as np
from scipy.optimize import least_squares

C = 299792458.
RX = np.array([[0,0],[80,0],[80,60],[0,60],[40,0],[40,60]],float)
N, CP, OS = 128, 64, 16
K = np.r_[-48:0,1:49]
LEVEL = np.array([-3,-1,3,1])/np.sqrt(10)  # Gray labels 00 01 11 10


def mod(bits):
    idx = bits.reshape(*bits.shape[:-1],2,2) @ [2,1]
    return LEVEL[idx] @ np.array([1,1j])


def demod(x):
    iq = np.stack([x.real,x.imag],-1)
    idx = abs(iq[...,None]-LEVEL).argmin(-1)
    return np.stack([idx//2,idx%2],-1).reshape(*x.shape,4)


def estimate_delay(h, fs):
    """Circular matched filter, then quadratic refinement around peak."""
    spectrum = np.zeros((len(h),OS*N),complex)
    spectrum[:,K] = h
    p = abs(np.fft.ifft(spectrum))**2
    i = p.argmax(1)
    a,b,d = p[np.arange(len(h)),(i[:,None]+np.arange(-1,2)).T % p.shape[1]]
    offset = .5*(a-d)/np.minimum(a-2*b+d,-1e-20)
    return ((i+offset+OS*N/2)%(OS*N)-OS*N/2)/(OS*fs)


def receive(seed, xy, mhz, channel='los', snr=22):
    """Known FFT window, static channel over pilot + four payload symbols."""
    rng = np.random.default_rng(seed)
    fs = mhz*1e6*N/len(K)
    delay = np.linalg.norm(RX-xy,axis=1)/C
    if channel in ('nlos','mixed'):
        delay[1] += 45e-9
    echo = channel in ('echo','mixed')
    if np.max(delay)+(18e-9 if echo else 0) >= CP/fs:
        raise ValueError('Channel exceeds cyclic prefix')
    f = K*fs/N
    h = np.exp(-2j*np.pi*delay[:,None]*f)
    if echo:
        phase = rng.uniform(-np.pi,np.pi,(len(RX),1))
        h *= 1+.60*np.exp(1j*phase-2j*np.pi*f*18e-9)
    bits = rng.integers(2,size=(4,len(K),4))
    pilot = rng.choice([1,-1],len(K))
    x = np.vstack([pilot,mod(bits)])
    # Exact cyclic channel inside CP. Generate time samples and add complex AWGN.
    bins = np.zeros((len(RX),len(x),N),complex)
    bins[:,:,K] = h[:,None,:]*x
    wave = np.fft.ifft(bins,norm='ortho')
    wave = np.concatenate([wave[:,:,-CP:],wave],axis=-1)
    noise = rng.normal(size=wave.shape)+1j*rng.normal(size=wave.shape)
    y = np.fft.fft((wave+noise*10**(-snr/20)/np.sqrt(2))[:,:,CP:],norm='ortho')[:,:,K]
    ls = y[:,0]/pilot
    data = y[:,1:]/ls[:,None,:]
    errors = np.count_nonzero(demod(data)!=bits)
    evm = np.linalg.norm(data-x[1:])/np.sqrt(len(RX))/np.linalg.norm(x[1:])
    return estimate_delay(ls,fs),errors,bits.size*len(RX),evm


def locate(t, robust=False):
    """Fit a nuisance transmit epoch alongside x,y. No access to true position."""
    ranges = (t-np.median(t))*C
    def residual(z):
        return np.linalg.norm(RX-z[:2],axis=1)+z[2]-ranges
    r = least_squares(residual,[40,30,-45],bounds=([0,0,-np.inf],[80,60,np.inf]),
                      loss='soft_l1' if robust else 'linear',f_scale=.35)
    if not r.success:
        raise RuntimeError(r.message)
    return r.x[:2]
