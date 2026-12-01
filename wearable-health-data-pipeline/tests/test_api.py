from datetime import datetime, timezone
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.db import Base, get_db
from app.main import app
import app.main as main
import pytest
@pytest.fixture
def client(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}", connect_args={"check_same_thread":False})
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine,expire_on_commit=False)
    def override():
        with Session() as db: yield db
    app.dependency_overrides[get_db] = override
    monkeypatch.setattr(main,"SessionLocal",Session)
    monkeypatch.setattr(main,"cache_get",lambda key:None)
    monkeypatch.setattr(main,"cache_set",lambda *args:None)
    monkeypatch.setattr(main,"cache_invalidate",lambda device:None)
    with TestClient(app) as c: yield c
    app.dependency_overrides.clear()
    engine.dispose()
def payload(**changes):
    p={"device_id":"watch_1","recorded_at":datetime.now(timezone.utc).isoformat(),"heart_rate":75,"spo2":98,"accel_x":0.1,"accel_y":0.2,"accel_z":9.8}
    p.update(changes)
    return p
def test_health(client):
    assert client.get('/health').json()=={'status':'ok'}
def test_ingest_and_read(client):
    r=client.post('/api/v1/readings',json=payload())
    assert r.status_code==201, r.text
    assert len(client.get('/api/v1/devices/watch_1/readings').json())==1
def test_validation(client):
    assert client.post('/api/v1/readings',json=payload(spo2=120)).status_code==422
    assert client.post('/api/v1/readings',json=payload(recorded_at='2026-12-01T10:00:00')).status_code==422
def test_summary(client):
    for hr in (60,80): assert client.post('/api/v1/readings',json=payload(heart_rate=hr)).status_code==201
    s=client.get('/api/v1/devices/watch_1/summary').json()
    assert s['sample_count']==2 and s['avg_heart_rate']==70 and s['avg_spo2']==98
def test_alerts(client):
    assert client.post('/api/v1/readings',json=payload(heart_rate=130,spo2=89)).status_code==201
    assert {a['kind'] for a in client.get('/api/v1/devices/watch_1/alerts').json()}=={'high_heart_rate','low_spo2'}
