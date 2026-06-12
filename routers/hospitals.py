from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from models.database import get_db, Hospital
from models.schemas import HospitalCreate, HospitalResponse, HospitalUpdate
from routers.auth import require_admin, get_current_user
from typing import List

router = APIRouter()

@router.get("/", response_model=List[HospitalResponse])
def get_all(db: Session = Depends(get_db), _=Depends(get_current_user)):
    return db.query(Hospital).filter(Hospital.is_active == True).all()

@router.post("/", response_model=HospitalResponse)
def create(data: HospitalCreate, db: Session = Depends(get_db), _=Depends(require_admin)):
    h = Hospital(**data.model_dump(), icu_available=data.icu_beds, general_available=data.general_beds)
    db.add(h); db.commit(); db.refresh(h)
    return h

@router.put("/{hid}", response_model=HospitalResponse)
def update(hid: int, data: HospitalUpdate, db: Session = Depends(get_db), _=Depends(require_admin)):
    h = db.query(Hospital).filter(Hospital.id == hid).first()
    if not h: raise HTTPException(404, "Hospital not found")
    for k, v in data.model_dump(exclude_none=True).items():
        setattr(h, k, v)
    db.commit(); db.refresh(h)
    return h

@router.get("/seed-demo")
def seed(db: Session = Depends(get_db)):
    if db.query(Hospital).count() > 0:
        return {"message": "Already seeded"}
    hospitals = [
        {"name": "Manipal Hospital",       "address": "HAL Airport Road, Bengaluru",  "lat": 12.9634, "lng": 77.6484, "icu_beds": 20, "general_beds": 80,  "phone": "080-25023344"},
        {"name": "Narayana Health City",    "address": "Bommasandra, Bengaluru",       "lat": 12.8327, "lng": 77.6713, "icu_beds": 30, "general_beds": 120, "phone": "1800-309-0309"},
        {"name": "Fortis Hospital",         "address": "Cunningham Road, Bengaluru",   "lat": 12.9925, "lng": 77.5999, "icu_beds": 15, "general_beds": 60,  "phone": "080-66214444"},
        {"name": "Apollo Hospital",         "address": "Jayanagar, Bengaluru",         "lat": 12.9279, "lng": 77.5937, "icu_beds": 25, "general_beds": 100, "phone": "080-26304050"},
        {"name": "Sakra World Hospital",    "address": "Marathahalli, Bengaluru",      "lat": 12.9560, "lng": 77.7010, "icu_beds": 18, "general_beds": 70,  "phone": "080-49690066"},
        {"name": "Victoria Hospital",       "address": "K R Road, Bengaluru",          "lat": 12.9620, "lng": 77.5740, "icu_beds": 40, "general_beds": 200, "phone": "080-26701150"},
    ]
    for h in hospitals:
        db.add(Hospital(**h, icu_available=h["icu_beds"], general_available=h["general_beds"]))
    db.commit()
    return {"message": f"Seeded {len(hospitals)} hospitals ✅"}
