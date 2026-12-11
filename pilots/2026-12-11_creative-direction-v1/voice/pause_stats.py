import subprocess, sys, numpy as np, json
def stats(p):
    raw = subprocess.run(["ffmpeg","-loglevel","error","-i",p,"-ac","1","-ar","16000","-f","f32le","-"],capture_output=True).stdout
    a = np.frombuffer(raw, np.float32); fr = 160
    r = np.sqrt((a[:len(a)//fr*fr].reshape(-1,fr)**2).mean(1)+1e-12); q = r < r.max()*10**(-35/20)
    gaps=[]; i=0
    while i < len(q):
        if q[i]:
            j=i
            while j<len(q) and q[j]: j+=1
            if i>0 and j<len(q) and j-i>=12: gaps.append((j-i)*0.01)
            i=j
        else: i+=1
    g=np.array(gaps); dur=len(a)/16000
    return {"file":p,"seconds":round(dur,1),"pauses>=120ms":len(g),"pause_total_s":round(g.sum(),1),"pause_share":round(g.sum()/dur,3),
            "pause_mean_ms":int(g.mean()*1000) if len(g) else 0,"pause_cv":round(g.std()/g.mean(),2) if len(g) else 0,
            "pauses_per_10s":round(len(g)/dur*10,1)}
for p in sys.argv[1:]: print(json.dumps(stats(p)))
