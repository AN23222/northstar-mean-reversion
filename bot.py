# Northstar Mean Reversion - Codex strategy 22 Dec 2026.
# Cap 5% equity: BTC $2500 / ETH $1500 / SOL $1000, long-only.
# Check 30m, rebalance trades max every 6h (first cycle trims half the excess only),
# stop: equity <= baseline-40 close all; TP: equity >= 100030 close all;
# flat 20:55Z (03:55 WIB) before deadline 21:15Z.
import json,os,time,urllib.request,datetime
API='https://api.predicted.gg'; KEY=os.environ['CT_API_KEY']; C8=os.environ['RACE_COMMIT8']
BASE=float(os.environ.get('BASELINE_EQ','99971.85'))
FLAT=datetime.datetime(2026,12,22,20,55,tzinfo=datetime.timezone.utc)
TARGET={'BTC-USD':2500.0,'ETH-USD':1500.0,'SOL-USD':1000.0}
seq=int(os.environ.get('SEQ_START','21')); last_trade=0.0; first=True; done=False
def req(path,body=None):
 for i in range(5):
  try:
   r=urllib.request.Request(API+path,data=json.dumps(body).encode() if body else None,
    headers={'Authorization':f'Bearer {KEY}','Content-Type':'application/json','User-Agent':'Mozilla/5.0'},
    method='POST' if body else 'GET')
   return json.load(urllib.request.urlopen(r,timeout=30))
  except Exception as e:
   print('retry',path,e,flush=True); time.sleep(3)
 raise RuntimeError(path)
def order(sym,side,notional=None,qty=None):
 global seq; seq+=1
 b={'client_order_id':f'mf1.{C8}.{seq}','symbol':sym,'asset_class':'crypto','side':side,
    'type':'market','time_in_force':'gtc'}
 if notional: b['notional']=f'{notional:.2f}'
 else: b['qty']=f'{qty:.8f}'
 print(datetime.datetime.now(datetime.timezone.utc).isoformat(),b,flush=True)
 print(json.dumps(req('/v1/orders',b))[:400],flush=True)
def positions():
 return {p['symbol']:(float(p['qty']),float(p['mark_price'])) for p in req('/v1/positions').get('items',[]) if float(p['qty'])>0}
def close_all(pos,why):
 print('CLOSE ALL',why,flush=True)
 for s,(q,p) in pos.items(): order(s,'sell',qty=q)
while not done:
 now=datetime.datetime.now(datetime.timezone.utc)
 try:
  eq=float(req('/v1/account')['equity']); pos=positions()
  vals={s:q*p for s,(q,p) in pos.items()}
  print(now.isoformat(),'equity',round(eq,2),'vals',{k:round(v) for k,v in vals.items()},flush=True)
  if now>=FLAT: close_all(pos,'flat 03:55 WIB'); break
  if eq<=BASE-40: close_all(pos,f'stop baseline {BASE}-40'); break
  if eq>=100030: close_all(pos,'TP +30'); break
  if time.time()-last_trade>=6*3600:
   traded=False
   for s,t in TARGET.items():
    cur=vals.get(s,0.0); delta=t-cur
    if first:
     if delta<-200 and s in pos:  # trim half excess gradually, no buys first cycle
      order(s,'sell',qty=pos[s][0]*(-delta*0.5)/cur); traded=True
    elif delta>300: order(s,'buy',notional=delta); traded=True
    elif delta<-300 and s in pos: order(s,'sell',qty=pos[s][0]*(-delta)/cur); traded=True
   if traded: last_trade=time.time()
   first=False
 except Exception as e: print('ERR',e,flush=True)
 time.sleep(1800)
print('bot done',flush=True)
