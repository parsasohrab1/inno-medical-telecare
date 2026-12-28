"""Research-only next recorded glucose regression; NOT a clinical alert/treatment tool."""
import argparse,hashlib,io,json,re,subprocess,tarfile,urllib.request,zipfile
from pathlib import Path
import numpy as np,pandas as pd,joblib
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error,mean_squared_error
URL="https://archive.ics.uci.edu/static/public/34/diabetes.zip"
SHA="dd5c95c4f125222d894a9478ee8d63983bc32581d53d79d02f1057ab1bcd39a9"
CODES={48,57,58,59,60,61,62,63,64}
def fetch(p):
    p.parent.mkdir(parents=True,exist_ok=True)
    if not p.exists(): urllib.request.urlretrieve(URL,p)
    if hashlib.sha256(p.read_bytes()).hexdigest()!=SHA: raise ValueError("archive checksum mismatch")
def windows(values):
    values=np.asarray(values,float); x=[];y=[]
    for i in range(3,len(values)):
        a,b,c=values[i-3:i]
        x.append([a,b,c,c-b,b-a,(a+b+c)/3])
        y.append(values[i])
    return np.asarray(x).reshape(-1,6),np.asarray(y)
def load(p):
    fetch(p)
    with zipfile.ZipFile(p) as z: raw=subprocess.check_output(["uncompress","-c"],input=z.read("diabetes-data.tar.Z"))
    counts={"glucose_records":0,"invalid_excluded":0,"same_timestamp_collapsed":0}; data={}
    with tarfile.open(fileobj=io.BytesIO(raw)) as t:
        for m in t.getmembers():
            if not m.isfile() or not re.fullmatch(r"Diabetes-Data/data-\d\d",m.name):continue
            entries=[]
            for line in t.extractfile(m).read().decode("ascii","replace").splitlines():
                p=line.split("\t")
                if len(p)!=4:continue
                try:code=int(p[2])
                except ValueError:continue
                if code not in CODES:continue
                counts["glucose_records"]+=1
                ts=pd.to_datetime(p[0]+" "+p[1],format="%m-%d-%Y %H:%M",errors="coerce")
                v=pd.to_numeric(p[3],errors="coerce")
                if pd.isna(ts) or not np.isfinite(v) or v<=0:
                    counts["invalid_excluded"]+=1;continue
                entries.append((ts,float(v)))
            df=pd.DataFrame(entries,columns=["t","v"])
            v=df.groupby("t",sort=True).v.median().to_numpy()
            counts["same_timestamp_collapsed"]+=len(df)-len(v)
            X,y=windows(v)
            if len(y):data[m.name]=(X,y)
    return data,counts
def concat(data,ids):
    return np.concatenate([data[i][0] for i in ids]),np.concatenate([data[i][1] for i in ids])
def metrics(y,p):
    return {"mae_mg_dl":float(mean_absolute_error(y,p)),"rmse_mg_dl":float(np.sqrt(mean_squared_error(y,p)))}
def run(path,out):
    d,counts=load(path); ids=np.array(sorted(d))
    rng=np.random.default_rng(20261228); ids=rng.permutation(ids)
    n=len(ids); a=int(.6*n);b=int(.8*n);tr,va,te=ids[:a],ids[a:b],ids[b:]
    assert not set(tr)&set(va) and not set(tr)&set(te) and not set(va)&set(te)
    X,y=concat(d,tr);Xv,yv=concat(d,va);Xt,yt=concat(d,te)
    models={"ridge":make_pipeline(StandardScaler(),Ridge(alpha=10)),"hgb":HistGradientBoostingRegressor(max_iter=100,max_leaf_nodes=15,min_samples_leaf=30,l2_regularization=2,random_state=20261228)}
    scores={}
    for name,m in models.items():
        m.fit(X,y);scores[name]=metrics(yv,m.predict(Xv))
    name=min(scores,key=lambda k:scores[k]["mae_mg_dl"]); model=models[name]
    result={"source":"UCI Diabetes (AAAI AIM 1994), historical electronic and paper logs","source_sha256":SHA,"source_records":counts,"patients":n,"train":{"patients":len(tr),"windows":len(y)},"validation":{"patients":len(va),"windows":len(yv)},"test":{"patients":len(te),"windows":len(yt)},"target":"next recorded glucose value in mg/dL; NOT fixed horizon or evidence of clinical deterioration","protocol":"Distinct patients across sets. Sort recorded/logical time within patient; median-collapse same timestamp; remove missing/nonpositive measurements, no future information in features. Validation selects algorithm using MAE. No patient IDs or raw rows in artifacts.","validation_results":scores,"selected":name,"test_metrics":{"selected":metrics(yt,model.predict(Xt)),"persistence":metrics(yt,Xt[:,2]),"mean_last3":metrics(yt,Xt[:,5])},"limitations":"Historical 1994 dataset includes fictitious scheduled paper timestamps. No CGM, no reliable exact forecast time, no treatment/deterioration label, no clinical deployment, no claim of benefit; TRL4 ceiling."}
    out.mkdir(parents=True,exist_ok=True)
    for k,m in models.items():joblib.dump(m,out/f"{k}.joblib",compress=3)
    (out/"report.json").write_text(json.dumps(result,indent=2)+"\n")
    return result
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--data",type=Path,default=Path("data/raw/diabetes.zip"));p.add_argument("--out",type=Path,default=Path("research/glucose_replay/results"));a=p.parse_args();print(json.dumps(run(a.data,a.out),indent=2))
