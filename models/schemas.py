from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime
from models.database import SeverityLevel, RequestStatus, AmbulanceStatus, UserRole

# ── Auth ───────────────────────────────────────────────
class UserCreate(BaseModel):
    name: str
    email: EmailStr
    phone: str
    password: str
    role: UserRole = UserRole.USER

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int
    name: str
    role: str

# ── Hospital ───────────────────────────────────────────
class HospitalCreate(BaseModel):
    name: str
    address: str
    lat: float
    lng: float
    icu_beds: int
    general_beds: int
    phone: str

class HospitalResponse(BaseModel):
    id: int
    name: str
    address: str
    lat: float
    lng: float
    icu_beds: int
    general_beds: int
    icu_available: int
    general_available: int
    phone: str
    is_active: bool
    class Config:
        from_attributes = True

class HospitalUpdate(BaseModel):
    icu_available: Optional[int] = None
    general_available: Optional[int] = None
    is_active: Optional[bool] = None

# ── Ambulance ──────────────────────────────────────────
class AmbulanceCreate(BaseModel):
    vehicle_no: str
    driver_name: str
    driver_phone: str
    hospital_id: int

class AmbulanceResponse(BaseModel):
    id: int
    vehicle_no: str
    driver_name: str
    driver_phone: str
    current_lat: Optional[float]
    current_lng: Optional[float]
    status: AmbulanceStatus
    hospital_id: Optional[int]
    class Config:
        from_attributes = True

class AmbulanceLocationUpdate(BaseModel):
    lat: float
    lng: float
    ambulance_id: int

# ── Emergency ──────────────────────────────────────────
class EmergencyCreate(BaseModel):
    patient_name: str
    emergency_type: str
    severity: SeverityLevel
    location_lat: float
    location_lng: float
    location_address: str

class EmergencyResponse(BaseModel):
    id: int
    patient_name: str
    emergency_type: str
    severity: SeverityLevel
    location_lat: float
    location_lng: float
    location_address: str
    status: RequestStatus
    assigned_hospital_id: Optional[int] = None
    assigned_ambulance_id: Optional[int] = None
    estimated_arrival: Optional[int] = None
    distance_km: Optional[float] = None
    created_at: datetime
    class Config:
        from_attributes = True

class EmergencyStatusUpdate(BaseModel):
    status: RequestStatus
