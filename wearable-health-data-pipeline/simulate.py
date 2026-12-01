import json, random
from datetime import datetime, timezone
from urllib.request import Request, urlopen
random.seed(42)
for i in range(20):
    p={"device_id":"demo_watch_01","recorded_at":datetime.now(timezone.utc).isoformat(),"heart_rate":random.choice([65,72,85,130]),"spo2":random.choice([91,97,98]),"accel_x":0.1,"accel_y":0.2,"accel_z":9.8}
    req=Request('http://localhost:8000/api/v1/readings',data=json.dumps(p).encode(),headers={'Content-Type':'application/json'},method='POST')
    with urlopen(req,timeout=5) as response: print(i+1,response.status)
