import json
import os
from datetime import datetime, timedelta, timezone
from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.orm import Session
import redis
from .db import Base, engine, get_db, SessionLocal
from .models import Reading, Alert
from .schemas import ReadingIn, ReadingOut, AlertOut
app = FastAPI(title="Wearable Health Data Pipeline", description="Simulated data only. Educational demo, not medical monitoring.")
@app.on_event("startup")
def startup():
    Base.metadata.create_all(engine)
def cache():
    return redis.Redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0"), socket_connect_timeout=.2, socket_timeout=.2)
def cache_get(key):
    try:
        data = cache().get(key)
        return json.loads(data) if data else None
    except redis.RedisError:
        return None
def cache_set(key, data):
    try:
        cache().setex(key, 30, json.dumps(data))
    except redis.RedisError:
        pass
def cache_invalidate(device_id):
    try:
        cache().delete(*(f"summary:{device_id}:{n}" for n in (5,15,30,60,1440)))
    except redis.RedisError:
        pass
def generate_alerts(reading_id):
    with SessionLocal() as db:
        r = db.get(Reading, reading_id)
        if not r: return
        kinds = []
        if r.heart_rate > 120: kinds.append(("high_heart_rate", "Above demo heart rate threshold"))
        if r.heart_rate < 50: kinds.append(("low_heart_rate", "Below demo heart rate threshold"))
        if r.spo2 < 92: kinds.append(("low_spo2", "Below demo oxygen threshold"))
        for kind, message in kinds:
            db.add(Alert(reading_id=r.id, device_id=r.device_id, kind=kind, message=message))
        db.commit()
@app.get("/health")
def health(): return {"status":"ok"}
@app.post("/api/v1/readings", response_model=ReadingOut, status_code=201)
def ingest(payload: ReadingIn, background_tasks: BackgroundTasks, db: Session=Depends(get_db)):
    if payload.recorded_at.utcoffset() is None:
        raise HTTPException(422, "recorded_at requires timezone")
    r = Reading(**payload.model_dump())
    db.add(r); db.commit(); db.refresh(r)
    cache_invalidate(r.device_id)
    background_tasks.add_task(generate_alerts, r.id)
    return r
@app.get("/api/v1/devices/{device_id}/readings", response_model=list[ReadingOut])
def readings(device_id: str, limit: int=Query(50, ge=1, le=500), db: Session=Depends(get_db)):
    return db.scalars(select(Reading).where(Reading.device_id==device_id).order_by(Reading.recorded_at.desc(), Reading.id.desc()).limit(limit)).all()
@app.get("/api/v1/devices/{device_id}/summary")
def summary(device_id: str, minutes: int=Query(60, ge=1, le=10080), db: Session=Depends(get_db)):
    key = f"summary:{device_id}:{minutes}"
    cached = cache_get(key) if minutes in (5,15,30,60,1440) else None
    if cached is not None: return cached
    since = datetime.now(timezone.utc)-timedelta(minutes=minutes)
    count, hr, oxygen = db.execute(select(func.count(Reading.id),func.avg(Reading.heart_rate),func.avg(Reading.spo2)).where(Reading.device_id==device_id, Reading.recorded_at>=since)).one()
    result = {"device_id":device_id,"sample_count":count,"avg_heart_rate":round(hr,2) if hr is not None else None,"avg_spo2":round(oxygen,2) if oxygen is not None else None,"window_minutes":minutes}
    if minutes in (5,15,30,60,1440): cache_set(key,result)
    return result
@app.get("/api/v1/devices/{device_id}/alerts", response_model=list[AlertOut])
def alerts(device_id: str, limit: int=Query(50,ge=1,le=500), db: Session=Depends(get_db)):
    return db.scalars(select(Alert).where(Alert.device_id==device_id).order_by(Alert.id.desc()).limit(limit)).all()
