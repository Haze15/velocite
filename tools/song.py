# musiques de Vélocité : breakcore / jungle atmosphérique et bande-annonce, entièrement synthétisées (aucun extrait) -> <nom>.mp3
import numpy as np,scipy.signal as sg,scipy.io.wavfile as wf,subprocess,sys,json
SR=44100;TAU=2*np.pi
def flt(x,k,f,o=2):return sg.sosfilt(sg.butter(o,f,k,fs=SR,output='sos'),x,axis=0)
def T(d):return np.arange(int(d*SR))/SR
hz=lambda m:440*2**((m-69)/12)
class Song:
    def __init__(s,bpm,bars,seed):
        s.bpm=bpm;s.bar=240/bpm;s.s16=s.bar/16;s.N=int(round(s.bar*bars*SR));s.bars=bars;s.R=np.random.default_rng(seed);s.bus={k:np.zeros((s.N,2)) for k in('dr','ba','pa','le','fx')};s.kicks=[];s.c={}
    def put(s,b,x,t,g=1,pan=0): # écriture circulaire : la fin des notes déborde sur le début, la boucle est parfaite
        i=int(t*SR)%s.N;x=x if x.ndim>1 else np.stack([x*np.cos((pan+1)*np.pi/4)*1.2,x*np.sin((pan+1)*np.pi/4)*1.2],1);y=s.bus[b];n=len(x);k=0
        while k<n: m=min(n-k,s.N-i);y[i:i+m]+=x[k:k+m]*g;k+=m;i=0
R0=np.random.default_rng(5);nz=lambda d:R0.standard_normal(int(d*SR))
# ---------- batterie
def kick(f=52,d=.32,cl=.5,dr=1.6):
    t=T(d);x=np.sin(TAU*np.cumsum(f+190*np.exp(-t*46)+60*np.exp(-t*14))/SR)*np.exp(-t*9.5);x+=cl*flt(nz(d),'high',2400)*np.exp(-t*260)*.5;return np.tanh(x*dr)*np.minimum(1,(d-t)*60)
def snare(p=1.,d=.26,ton=.8,br=1.,crk=1.):
    t=T(d);b=np.sin(TAU*np.cumsum((188+120*np.exp(-t*60))*p)/SR)*np.exp(-t*24)+.6*np.sin(TAU*331*p*t)*np.exp(-t*30);n=flt(nz(d),'band',[900*p,8200])*np.exp(-t*17)*.55+crk*flt(nz(d),'band',[2800,6500])*np.exp(-t*70)*.8;return np.tanh((ton*b+br*n)*1.7)*np.minimum(1,(d-t)*50)
def hat(d=.05,g=1.):t=T(d);x=sum(sg.square(TAU*f*t) for f in(3170,4120,5390,6110,7430,8240))*.1+nz(d)*.6;return flt(x,'high',7600,3)*np.exp(-t*(3.2/d))*g*.5
def ride(d=.35):t=T(d);x=sum(np.sin(TAU*f*t+3*np.sin(TAU*f*1.41*t)) for f in(3420,4710,5980,7350))*.12+flt(nz(d),'high',6000)*.12;return flt(x,'high',3800)*np.exp(-t*9)
def crash(d=2.2):t=T(d);x=flt(nz(d),'high',3200)*.6+sum(np.sin(TAU*f*t+4*np.sin(TAU*f*.73*t)) for f in(3900,5130,6620,8010))*.08;return x*np.exp(-t*2.1)*np.minimum(1,t*400)
def tom(f,d=.5):t=T(d);return np.tanh((np.sin(TAU*np.cumsum(f*(1+.7*np.exp(-t*22)))/SR)*np.exp(-t*6.5)+.25*flt(nz(d),'low',900)*np.exp(-t*30))*1.5)
def rev(d,dec,lo,hi,seed):
    r=np.random.default_rng(seed);t=T(d);x=r.standard_normal((len(t),2))*np.exp(-t*dec)[:,None];x=flt(flt(x,'low',hi),'high',lo);x[:int(.004*SR)]=0;return x/np.sqrt((x**2).sum(0))
def wet(x,ir):n=len(x);y=np.stack([sg.fftconvolve(x[:,c],ir[:,c]) for c in(0,1)],1);o=y[:n].copy();m=len(y)-n;o[:m]+=y[n:];return o # queue repliée au début
def breakloop(S,style):
    """deux mesures de batterie jouée, collées par la pièce et la saturation, prêtes à être découpées"""
    s=S.s16;n=int(round(32*s*SR));y=np.zeros(n+SR);R=S.R;hard=style=='hard';soft=style=='soft'
    def a(x,st,g): i=int((st*s+R.normal(0,.0016))*SR);i=max(0,i);y[i:i+len(x)]+=x*g*R.uniform(.92,1.06)
    K=[0,2,10,11,16,18,26,27.0] if not soft else [0,10,16,22,26];Sn=[4,12,20,28];G=[7,9,15,23,25,30,31] if not soft else [7,15,23,31]
    for k in K:a(kick(56 if not hard else 60,.26,.6,1.6 if not hard else 3),k,1.)
    for k in Sn:a(snare(1.08,.24,.75,1.),k,.95)
    for k in G:a(snare(1.2,.12,.35,.8,.5),k,.27)
    for k in range(0,32,2):a(ride(.3) if not soft else hat(.06),k,.42 if k%4 else .55)
    for k in range(1,32,2):
        if R.random()<.5:a(hat(.035),k,.3)
    a(hat(.28),30,.5);w=sg.fftconvolve(y,rev(.35,16,250,7000,2)[:,0])[:len(y)];y=y+.22*w;y=np.tanh(y*(1.5 if not hard else 3.4));q=2**11;y=np.round(y*q)/q;y=flt(flt(y,'high',70),'low',12500);y[:SR]+=0;return y[:n+int(.05*SR)]/np.abs(y).max()
def chop(S,L,bar,mode,g=1.):
    """une mesure re-découpée ; mode : 'plain', 'mid', 'mad', 'fill', 'half'"""
    s=S.s16;R=S.R;st=0;sl=lambda k,n:L[int(k*s*SR):int((k+n)*s*SR)+int(.004*SR)].copy();off=16*(bar%2)
    def play(x,at,gg=1,pan=0):
        f=int(.0025*SR);x=x.copy();f=min(f,len(x)//3);x[:f]*=np.linspace(0,1,f);x[-f:]*=np.linspace(1,0,f);S.put('dr',x,bar*S.bar+at*s,g*gg,pan)
    rs=lambda x,r:np.interp(np.arange(0,len(x)-1,r),np.arange(len(x)),x)
    while st<16:
        p=R.random();n=[2,4][int(R.random()<.5)];n=min(n,16-st)
        if mode=='plain' or mode in('mid',) and p<.62 or mode=='mad' and p<.30 or mode=='fill' and st<8:play(sl(off+st,n),st)
        elif mode=='half':
            if st%8==0:play(sl(off+(0 if st==0 else 4),2),st)
            elif p<.3:play(sl(off+st,n),st,.5)
        else:
            src=[0,2,4,7,10,12,20,26,28][int(R.integers(9))]
            if p<.72:play(sl(src,min(n,2)),st);n>2 and play(sl([4,12,9,30][int(R.integers(4))],2),st+2)
            elif p<.90: # roulement : la même tranche redéclenchée, hauteur qui glisse
                k=int(R.choice([4,6,8,8,12] if n>2 else [3,4,6]));d=n/k;up=R.choice([-1,1]);src=[4,4,12,0,7][int(R.integers(5))]
                for j in range(k):x=rs(sl(src,max(1,d*1.6)),2**(up*j/k*R.uniform(.3,1)));play(x[:int(d*s*SR)],st+j*d,.55+.45*j/k,.5*np.sin(j*1.7))
            else:play(sl(src,n)[::-1],st,.8)
        st+=n
    for k in(0,10) if mode!='half' else (0,):S.kicks.append(bar*S.bar+k*s)
# ---------- instruments
def env(t,d,a,r):return np.minimum(1,t/a)*np.minimum(1,np.maximum(0,(d-t)/r))
def pad(m,d,cut=1600,a=.35,r=.8,det=.012,v=5):
    t=T(d+r);x=np.zeros((len(t),2));f=hz(m);q=np.random.default_rng(int(m*7+v))
    for i in range(v):
        ph=q.random();dt=1+det*(i-(v-1)/2)/v*2+.0012*np.sin(TAU*(.13+.07*i)*t+i);w=sg.sawtooth(TAU*(np.cumsum(f*dt)/SR+ph));p=(i/(v-1)*2-1)*.8;x[:,0]+=w*(1-p)/2;x[:,1]+=w*(1+p)/2
    x=flt(flt(x,'low',cut),'high',max(90,f*.7));return x*env(t,d+r,a,r)[:,None]*.22
def choir(m,d,a=.4,r=.9,vow=0):
    t=T(d+r);f=hz(m);x=np.zeros((len(t),2));F=[(660,1150,2700),(420,900,2500),(330,1500,2600)][vow]
    for i in range(6):
        vb=1+.006*np.sin(TAU*(4.7+.23*i)*t+i*2)*np.minimum(1,t*1.4)+.004*(i-2.5);w=sg.sawtooth(TAU*np.cumsum(f*vb)/SR+i)+.05*R0.standard_normal(len(t));p=np.sin(i*2.1)*.8;x[:,0]+=w*(1-p)/2;x[:,1]+=w*(1+p)/2
    y=sum(sg.sosfilt(sg.butter(1,[q*.86,q*1.16],'band',fs=SR,output='sos'),x,axis=0)*g for q,g in zip(F,(1,.6,.28)));return y*env(t,d+r,a,r)[:,None]*.40
def bell(m,d=1.6,k=1.):t=T(d);f=hz(m);x=np.sin(TAU*f*t+2.2*np.exp(-t*7)*np.sin(TAU*f*3.5*t))*np.exp(-t*3.4)+.35*np.sin(TAU*f*2.002*t+.8*np.exp(-t*12)*np.sin(TAU*f*7.1*t))*np.exp(-t*6);return x*np.minimum(1,t*600)*np.minimum(1,(d-t)*8)*.3*k
def ep(m,d):t=T(d+.35);f=hz(m);x=np.sin(TAU*f*t+(1.5*np.exp(-t*5)+.3)*np.sin(TAU*f*t))+.22*np.sin(TAU*f*t+.7*np.exp(-t*30)*np.sin(TAU*f*14*t));return np.tanh(x*np.exp(-t*1.6)*env(t,d+.35,.004,.35)*1.2)*.3
def reese(m,d,cut=520,dr=2.2):
    t=T(d);f=hz(m);x=sum(sg.sawtooth(TAU*np.cumsum(f*(1+k)*np.ones(len(t)))/SR+i) for i,k in enumerate((-.009,-.003,.004,.010)))*.3;x=flt(x,'low',[cut][0],3);x=np.tanh(x*dr)+.8*np.sin(TAU*f*t);return x*env(t,d,.006,.04)*.42
def lead(m,d,cut=3200):t=T(d+.15);f=hz(m)*(1+.005*np.sin(TAU*5.4*t)*np.minimum(1,t*3));x=sum(sg.sawtooth(TAU*np.cumsum(f*(1+k))/SR) for k in(-.005,0,.006));return flt(x,'low',cut)*env(t,d+.15,.008,.15)*.13
def string(m,d,g=1.):t=T(d+.10);f=hz(m);x=sum(sg.sawtooth(TAU*f*(1+k)*t+i*2) for i,k in enumerate((-.006,-.002,.003,.007)))+.25*nz(d+.10)*np.exp(-t*60);x=flt(flt(x,'low',3400),'high',160);return x*env(t,d+.10,.006,.10)*np.exp(-t*3.2)*.16*g
def braam(m,d=3.2,g=1.):
    t=T(d);f=hz(m);bend=1+.012*np.exp(-t*8);x=np.stack([sum(sg.sawtooth(TAU*np.cumsum(f*k*bend*(1+dt*(c*2-1)))/SR+i) for i,(k,dt) in enumerate(((1,.003),(1.004,.005),(2,.004),(.5,.001),(1.5,.004),(3.01,.006)))) for c in(0,1)],1)*.2;e=np.minimum(1,t/.05)*np.exp(-t*.95)*np.minimum(1,(d-t)*3)
    lo=flt(x,'low',420);hi=flt(x,'band',[420,2600]);x=lo*1.3+hi*(np.minimum(1,t/.12)*np.exp(-t*1.9))[:,None]*1.5;x=np.tanh(x*2.6);return x*e[:,None]*.62*g
def riser(d,lo=300,hi=9000):
    t=T(d);u=t/d;n=nz(d);o=np.zeros(len(t));B=2048
    for i in range(0,len(t),B):
        pass
    x=flt(n,'band',[lo,hi])*u**2.2*.35+np.sin(TAU*np.cumsum(90+700*u**2)/SR)*u**2*.10*np.sin(TAU*np.cumsum(4+18*u)/SR)**2;return x
def boom(d=2.6,f=38):t=T(d);return np.tanh((np.sin(TAU*np.cumsum(f+70*np.exp(-t*10))/SR)*np.exp(-t*1.7)+.4*flt(nz(d),'low',300)*np.exp(-t*7))*2)*np.minimum(1,(d-t)*4)
def rm(l):return l
# ---------- mixage
def master(S,name,mixd,ir,side=.55,rms=.158):
    N=S.N;duck=np.ones(N);t=T(.24);e=1-side*np.exp(-t*13)*np.minimum(1,t*500)
    for k in S.kicks:
        i=int(k*SR)%N;m=min(len(e),N-i);duck[i:i+m]=np.minimum(duck[i:i+m],e[:m])
    b=S.bus;w=wet(b['pa']*.5+b['le']*.55+b['fx']*.5+b['dr']*mixd.get('drv',.05),ir);d=int(S.s16*3*SR);ec=np.zeros((N,2));z=b['le']
    for j in range(1,5):r=np.roll(z,d*j,0)*(.42**j);ec+=r[:,::-1] if j%2 else r
    x=b['dr']*mixd['dr']+(b['ba']*mixd['ba']+(b['pa']*mixd['pa']+(b['le']+ec*.8)*mixd['le']+w*mixd.get('wet',.8)))*duck[:,None]+b['fx']*mixd.get('fx',.6)
    x=flt(np.concatenate([x[-SR:],x]),'high',28)[SR:];lo=flt(np.concatenate([x[-SR:],x]),'low',130)[SR:];x=x-lo+lo.mean(1,keepdims=True) # graves au centre
    fq=np.fft.rfftfreq(N,1/SR)+1;g=lambda f0,w,db:db*np.exp(-(np.log2(fq/f0)/w)**2);db=6/(1+(fq/105)**4)+g(360,.75,-5)+g(800,.6,-1.5)+3.5/(1+(2600/fq)**2);x=np.stack([np.fft.irfft(np.fft.rfft(x[:,c])*10**(db/20),N) for c in(0,1)],1) # moins de boue, plus de graves et d'air
    x*=rms*1.25/np.sqrt((x**2).mean());en=np.sqrt(sg.fftconvolve((x**2).mean(1),np.hanning(4410)/np.hanning(4410).sum(),'same')+1e-9);x*=(1/np.maximum(1,(en/.24))**.45)[:,None];x=np.tanh(x*1.25)/1.02;x*=.93/np.abs(x).max()
    pre=int(.5*SR);y=np.concatenate([x[-pre:],x,x[:pre]]);wf.write(name+'.wav',SR,(y*32767).astype(np.int16));subprocess.run(f'ffmpeg -y -v error -i {name}.wav -c:a libmp3lame -b:a 112k {name}.mp3',shell=True,check=True)
    print(name,'boucle %.4f s'%(N/SR),'rms %.3f'%np.sqrt((x**2).mean()),'raccord %.4f'%np.abs(x[0]-x[-1]).max(),flush=True);return N/SR
def breakcore(name,bpm,bars,seed,ch,style='mid',arr=None,lead_i='bell',basscut=520,mel=None,padcut=1700,mixd=None,irp=(2.6,2.3,220,6500)):
    S=Song(bpm,bars,seed);R=S.R;L=breakloop(S,style if style in('hard','soft') else 'mid');B=S.bar;s=S.s16;H=2 # accord tenu 2 mesures
    arr=arr or ['i']*8+['a']*16+['b']*8+['c']*16+['d']*8+['c']*8;arr=(arr*4)[:bars]
    for b in range(bars):
        sec=arr[b];c=ch[(b//H)%len(ch)];last=b+1<bars and arr[b+1]!=sec or b==bars-1
        if b%H==0:
            for k,m in enumerate(c[1:]):S.put('pa',pad(m,B*H-.1,padcut*(.55 if sec in'ib' else 1),.25,.7),b*B,.9)
            if sec in'bcd':S.put('pa',choir(c[-1]+(0 if sec!='b' else -12),B*H-.1,.5,.8,(b//H)%2),b*B,.55 if sec!='b' else .85)
        # batterie
        if sec=='i':chop(S,L,b,'half' if b<4 else 'plain',.55 if b<4 else .8)
        elif sec=='a':chop(S,L,b,'fill' if last or b%8==7 else 'mid' if b%4 else 'plain')
        elif sec=='b':b>arr.index('b')+3 and chop(S,L,b,'half',.7)
        elif sec=='c':chop(S,L,b,'mad' if b%4 in(1,3) or last else 'mid')
        elif sec=='d':chop(S,L,b,'half' if b%2 else 'mad',.95)
        if sec in'acd':
            pat={'a':[(0,3),(3,3),(6,2),(10,4),(14,2)],'c':[(0,2),(3,1),(4,3),(8,2),(10,3),(14,1),(15,1)],'d':[(0,10),(12,4)]}[sec]
            for j,(st,n) in enumerate(pat):S.put('ba',reese(c[0]+(12 if j%5==3 else 0)+(R.choice([0,0,7]) if sec=='c' else 0),n*s*.95,basscut*(1+.6*np.sin(b*.7+j)),2.2 if style!='hard' else 4.5),b*B+st*s,.9 if style!='soft' else .7)
        # arpège et mélodie
        nt=c[1:]
        if sec in'iabc' and lead_i!='none':
            for j in range(0,16,2 if sec!='i' else 4):
                if R.random()<(.72 if sec!='c' else .5):m=nt[[0,2,1,3,2,1,3,0][(j//2+b)%8]%len(nt)]+12*(1+(j%6==4));S.put('le',bell(m,1.5) if lead_i=='bell' else ep(m,s*3) if lead_i=='ep' else string(m,s*1.8,1.5),b*B+j*s,.55 if lead_i!='ep' else .75,.6*np.sin(j*1.3+b))
        if mel and sec in'bcd':
            for st,n,dg in mel[b%len(mel)]:S.put('le',lead(dg,n*s*.95) if sec!='b' else ep(dg,n*s*.95),b*B+st*s,.85)
        if last:S.put('fx',riser(B),b*B,.8)
        if b and arr[b]!=arr[b-1] or b==0:S.put('fx',crash(),b*B,.55,.2);S.put('fx',boom(2.2,44),b*B,.6)
    return master(S,name,mixd or dict(dr=.95,ba=.75,pa=.55,le=.62),rev(*irp,seed))
def cine(name,bpm,bars,seed,ch,brk=False):
    """bande-annonce : cordes en ostinato, taikos, cuivres graves, chœur ; brk : ajoute la batterie découpée"""
    S=Song(bpm,bars,seed);R=S.R;B=S.bar;s=S.s16;L=breakloop(S,'hard') if brk else None;q=bars//8
    for b in range(bars):
        k=b//8;lv=[0,1,2,3,1,2,3,3][k*8//q%8] if not brk else [2,3,3,1,3,3,2,3][k*8//q%8];c=ch[(b//2)%len(ch)];last=b%8==7
        if b%2==0:
            S.put('pa',pad(c[0]+12,B*2,700,.6,.8,.016),b*B,.9)
            if lv>=1:
                for m in c[1:]:S.put('pa',choir(m,B*2-.1,.5,.9,k%2),b*B,.40+.16*lv)
            if lv>=2:S.put('ba',braam(c[0],B*1.7),b*B,.75)
            elif b%4==0:S.put('ba',braam(c[0],B*2.2),b*B,.42)
        if lv>=1: # ostinato
            for j in range(16):
                if j%(1 if lv>=2 else 2)==0:n=c[1:];m=n[[0,0,1,0,2,0,1,0,0,0,1,0,3,2,1,2][j]%len(n)];S.put('le',string(m,s*.9,1.35 if j%4==0 else .85),b*B+j*s,.62+.1*lv,-.35+.1*(j%4));lv>=3 and S.put('le',string(m+12,s*.8,.7),b*B+j*s,.5,.4)
        P={0:[(0,60,1)],1:[(0,58,1),(6,70,.5),(10,70,.6)],2:[(0,56,1.1),(3,68,.5),(6,68,.7),(8,60,.9),(11,74,.5),(14,68,.7)],3:[(0,54,1.2),(2,70,.5),(3,70,.5),(4,60,.8),(6,68,.7),(8,54,1.1),(10,70,.6),(11,70,.6),(12,60,.9),(14,74,.7),(15,78,.7)]}[lv]
        if brk and lv<3:P=P[:2]
        for st,f,g in P:S.put('dr',tom(f*R.uniform(.98,1.02),.6),b*B+st*s,.85*g,.25*np.sin(st));st%8==0 and S.kicks.append(b*B+st*s)
        if last and lv:
            for j in range(8):S.put('dr',tom(62+j*5,.35),b*B+(8+j)*s,.45+.07*j,.6*np.sin(j*2))
        if brk:lv>=2 and chop(S,L,b,'mad' if b%2 else 'mid',.62 if lv<3 else .72);lv==1 and chop(S,L,b,'half',.5)
        if last:S.put('fx',riser(B*1.0),b*B,1.)
        if b%8==0:S.put('fx',boom(3.4,34),b*B,1.);S.put('fx',crash(2.8),b*B,.45)
        if lv>=3 and b%2==0: # thème aux cuivres
            for st,n,i in[(0,6,0),(6,2,1),(8,8,2),(16,6,3),(22,2,2),(24,8,1)]:m=c[1:][i%len(c[1:])]+12;S.put('le',lead(m,n*s*.96,2100),b*B+st*s,.9);S.put('le',lead(m-12,n*s*.96,1500),b*B+st*s,.8)
    return master(S,name,dict(dr=.80,ba=.72,pa=.62,le=.62,fx=.62,drv=.35,wet=.9),rev(3.6,1.7,140,5200,seed),.35,.150)
mel1=[[(0,3,78),(3,3,76),(6,4,73),(12,4,71)],[(0,6,73),(8,2,71),(10,6,68)],[(0,3,76),(3,3,78),(6,6,80),(12,4,78)],[(0,10,73),(12,4,71)]]
J={
 'neon':lambda:breakcore('neon',172,64,11,[[30,61,64,68,71],[26,57,61,66,69],[33,59,64,68,73],[28,59,63,66,71]],'mid',mel=mel1),
 'orbital':lambda:breakcore('orbital',168,64,23,[[28,59,64,66,71],[33,61,64,68,71],[31,59,62,66,71],[33,60,64,67,71]],'soft',['i']*8+['b']*8+['a']*16+['b']*8+['a']*16+['i']*8,'bell',380,None,1100,dict(dr=.62,ba=.7,pa=.75,le=.75,wet=1.1),(3.6,1.5,200,5200)),
 'helio':lambda:breakcore('helio',170,64,37,[[29,60,64,67,72],[34,62,65,69,74],[26,60,65,69,72],[31,59,65,69,74]],'soft',['i']*4+['a']*20+['b']*8+['c']*16+['a']*16,'ep',460,[[(0,4,77),(4,4,76),(8,8,72)],[(0,6,74),(6,2,76),(8,8,77)],[(0,4,81),(4,4,79),(8,8,77)],[(0,12,74)]],2100,dict(dr=.75,ba=.66,pa=.6,le=.9)),
 'forge':lambda:breakcore('forge',174,64,41,[[28,59,64,67,71],[29,60,65,68,72],[28,59,64,67,71],[24,60,63,67,70]],'hard',['i']*8+['c']*16+['d']*8+['b']*8+['c']*24,'string',900,None,1300,dict(dr=1.0,ba=.85,pa=.42,le=.55)),
 'cryo':lambda:breakcore('cryo',164,64,53,[[33,60,64,67,71],[29,60,64,69,72],[31,59,62,67,74],[28,59,64,67,71]],'mid',['i']*8+['a']*16+['b']*8+['a']*16+['b']*8+['a']*8,'bell',420,None,1300,dict(dr=.72,ba=.7,pa=.72,le=.8,wet=1.15),(4.2,1.3,260,7000)),
 'synth':lambda:breakcore('synth',160,64,67,[[33,60,64,69,71],[29,60,65,69,72],[24,60,64,67,74],[31,59,62,67,71]],'mid',['i']*8+['a']*16+['b']*8+['c']*16+['d']*4+['c']*12,'ep',700,[[(0,4,76),(4,2,79),(6,6,81),(12,4,79)],[(0,8,77),(8,8,76)],[(0,4,79),(4,4,83),(8,8,84)],[(0,6,83),(6,2,79),(8,8,74)]],2600,dict(dr=.85,ba=.75,pa=.62,le=.8)),
 'skarn':lambda:cine('skarn',100,40,71,[[26,57,62,65,69],[22,58,62,65,70],[29,60,65,69,72],[27,58,63,67,70]]),
 'evasion':lambda:cine('evasion',174,64,83,[[26,57,62,65,69],[22,58,62,65,70],[31,58,62,67,70],[33,57,61,64,69]],True)}
if __name__=='__main__':
    for k in sys.argv[1:] or J: d=J[k]();json.dump(d,open(k+'.len','w'))
