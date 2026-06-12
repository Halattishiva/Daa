from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from models.database import get_db, EmergencyRequest, Hospital, Ambulance, AmbulanceStatus, RequestStatus, SeverityLevel
from models.schemas import EmergencyCreate, EmergencyResponse, EmergencyStatusUpdate
from services.algorithms import select_best_hospital, get_shortest_route, emergency_scheduler, haversine_distance, score_hospitals
from routers.auth import get_current_user, require_admin
from typing import List

router = APIRouter()

@router.post("/report", response_model=EmergencyResponse)
async def report_emergency(data: EmergencyCreate, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    # 1. Create request
    req = EmergencyRequest(user_id=current_user.id, **data.model_dump(), status=RequestStatus.PENDING)
    db.add(req); db.commit(); db.refresh(req)

    # 2. Add to Priority Queue
    emergency_scheduler.add(req.id, data.severity)

    # 3. Greedy hospital selection
    hospitals = db.query(Hospital).filter(Hospital.is_active == True).all()
    best = select_best_hospital(data.location_lat, data.location_lng, data.severity, hospitals)
    if not best:
        raise HTTPException(503, "No hospitals with available beds")

    # 4. Dijkstra route via OSRM
    route = await get_shortest_route(data.location_lat, data.location_lng, best.lat, best.lng)

    # 5. Nearest available ambulance
    ambulances = db.query(Ambulance).filter(Ambulance.status == AmbulanceStatus.AVAILABLE).all()
    ambulance = None
    if ambulances:
        ambulance = min(ambulances, key=lambda a: haversine_distance(
            data.location_lat, data.location_lng,
            a.current_lat or best.lat, a.current_lng or best.lng
        ))
        ambulance.status = AmbulanceStatus.BUSY

    # 6. Allocate bed
    if data.severity == SeverityLevel.CRITICAL:
        best.icu_available = max(0, best.icu_available - 1)
    else:
        best.general_available = max(0, best.general_available - 1)

    req.assigned_hospital_id  = best.id
    req.assigned_ambulance_id = ambulance.id if ambulance else None
    req.estimated_arrival     = route["duration_seconds"]
    req.distance_km           = route["distance_km"]
    req.status                = RequestStatus.ASSIGNED
    db.commit(); db.refresh(req)
    return req

@router.get("/my-requests", response_model=List[EmergencyResponse])
def my_requests(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return db.query(EmergencyRequest).filter(EmergencyRequest.user_id == user.id).order_by(EmergencyRequest.created_at.desc()).all()

@router.get("/all", response_model=List[EmergencyResponse])
def all_requests(db: Session = Depends(get_db), _=Depends(require_admin)):
    return db.query(EmergencyRequest).order_by(EmergencyRequest.created_at.desc()).all()

@router.get("/queue")
def queue_state(_=Depends(require_admin)):
    return {"pending": emergency_scheduler.size(), "next": emergency_scheduler.peek(), "order": emergency_scheduler.all_ordered()}

@router.get("/{rid}/route")
async def get_route(rid: int, db: Session = Depends(get_db)):
    req = db.query(EmergencyRequest).filter(EmergencyRequest.id == rid).first()
    if not req: raise HTTPException(404, "Not found")
    if not req.assigned_hospital_id: raise HTTPException(400, "No hospital assigned")
    h = db.query(Hospital).filter(Hospital.id == req.assigned_hospital_id).first()
    route = await get_shortest_route(req.location_lat, req.location_lng, h.lat, h.lng)
    return {"request_id": rid, "hospital": h.name, "route": route}

@router.get("/{rid}/options")
def hospital_options(rid: int, db: Session = Depends(get_db), _=Depends(require_admin)):
    req = db.query(EmergencyRequest).filter(EmergencyRequest.id == rid).first()
    if not req: raise HTTPException(404, "Not found")
    hospitals = db.query(Hospital).filter(Hospital.is_active == True).all()
    return [{"id": s["hospital"].id, "name": s["hospital"].name, "distance_km": s["distance_km"],
             "icu_available": s["hospital"].icu_available, "general_available": s["hospital"].general_available,
             "score": s["composite_score"]} for s in score_hospitals(req.location_lat, req.location_lng, req.severity, hospitals)]

@router.put("/{rid}/status")
def update_status(rid: int, body: EmergencyStatusUpdate, db: Session = Depends(get_db), _=Depends(require_admin)):
    req = db.query(EmergencyRequest).filter(EmergencyRequest.id == rid).first()
    if not req: raise HTTPException(404, "Not found")
    if body.status == RequestStatus.COMPLETED and req.assigned_ambulance_id:
        amb = db.query(Ambulance).filter(Ambulance.id == req.assigned_ambulance_id).first()
        if amb: amb.status = AmbulanceStatus.AVAILABLE
    req.status = body.status
    db.commit()
    return {"status": body.status}
