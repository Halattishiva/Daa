from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from models.database import get_db, Ambulance, AmbulanceStatus
from models.schemas import AmbulanceCreate, AmbulanceResponse, AmbulanceLocationUpdate
from routers.auth import require_admin, get_current_user
from typing import List

router = APIRouter()

@router.get("/", response_model=List[AmbulanceResponse])
def get_all(db: Session = Depends(get_db), _=Depends(get_current_user)):
    return db.query(Ambulance).all()

@router.post("/", response_model=AmbulanceResponse)
def create(data: AmbulanceCreate, db: Session = Depends(get_db), _=Depends(require_admin)):
    a = Ambulance(**data.model_dump())
    db.add(a); db.commit(); db.refresh(a)
    return a

@router.put("/location")
def update_location(data: AmbulanceLocationUpdate, db: Session = Depends(get_db)):
    a = db.query(Ambulance).filter(Ambulance.id == data.ambulance_id).first()
    if not a: raise HTTPException(404, "Ambulance not found")
    a.current_lat = data.lat
    a.current_lng = data.lng
    db.commit()
    return {"message": "Location updated"}

@router.get("/seed-demo")
def seed_ambulances(db: Session = Depends(get_db)):
    if db.query(Ambulance).count() > 0:
        return {"message": "Already seeded"}
    ambulances = [
        {"vehicle_no": "KA-01-AB-1234", "driver_name": "Ravi Kumar",   "driver_phone": "9876543210", "hospital_id": 1, "current_lat": 12.9634, "current_lng": 77.6484},
        {"vehicle_no": "KA-01-AB-5678", "driver_name": "Suresh Babu",  "driver_phone": "9876543211", "hospital_id": 2, "current_lat": 12.8327, "current_lng": 77.6713},
        {"vehicle_no": "KA-01-AB-9012", "driver_name": "Mahesh Reddy", "driver_phone": "9876543212", "hospital_id": 3, "current_lat": 12.9925, "current_lng": 77.5999},
    ]
    for a in ambulances:
        db.add(Ambulance(**a, status=AmbulanceStatus.AVAILABLE))
    db.commit()
    return {"message": f"Seeded {len(ambulances)} ambulances ✅"}

@router.get("/{aid}", response_model=AmbulanceResponse)
def get_one(aid: int, db: Session = Depends(get_db), _=Depends(get_current_user)):
    a = db.query(Ambulance).filter(Ambulance.id == aid).first()
    if not a: raise HTTPException(404, "Not found")
    return a
