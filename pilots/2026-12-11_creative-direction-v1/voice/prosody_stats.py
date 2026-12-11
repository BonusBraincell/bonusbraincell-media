import sys, json, numpy as np, librosa
for p in sys.argv[1:]:
    y, sr = librosa.load(p, sr=16000)
    f0, vf, _ = librosa.pyin(y, fmin=60, fmax=300, sr=sr, frame_length=1024, hop_length=160)
    f = f0[vf & ~np.isnan(f0)]; st = 12*np.log2(f/np.median(f))
    # per-voiced-run mean pitch, to see how much the pitch "resets" between phrases
    runs=[]; cur=[]
    for v,x in zip(vf,f0):
        if v and not np.isnan(x): cur.append(x)
        elif cur:
            if len(cur)>8: runs.append(12*np.log2(np.mean(cur)/np.median(f)))
            cur=[]
    print(json.dumps({"file":p[:40],"f0_median_hz":round(float(np.median(f)),1),"range_p10_p90_st":round(float(np.percentile(st,90)-np.percentile(st,10)),2),
      "f0_sd_st":round(float(st.std()),2),"phrase_pitch_sd_st":round(float(np.std(runs)),2),"voiced_runs":len(runs)}))
