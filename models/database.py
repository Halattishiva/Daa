from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, DateTime, Enum, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
from dotenv import load_dotenv
import enum, os

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./emergency_healthcare.db")

# SQLite needs check_same_thread=False
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ── Enums ──────────────────────────────────────────────
class SeverityLevel(str, enum.Enum):
    CRITICAL = "CRITICAL"   # Priority 1 – ICU required
    SERIOUS  = "SERIOUS"    # Priority 2 – ICU or General
    MODERATE = "MODERATE"   # Priority 3 – General bed
    NORMAL   = "NORMAL"     # Priority 4 – OPD

class RequestStatus(str, enum.Enum):
    PENDING   = "PENDING"
    ASSIGNED  = "ASSIGNED"
    EN_ROUTE  = "EN_ROUTE"
    ARRIVED   = "ARRIVED"
    COMPLETED = "COMPLETED"

class AmbulanceStatus(str, enum.Enum):
    AVAILABLE = "AVAILABLE"
    BUSY      = "BUSY"
    OFFLINE   = "OFFLINE"

class UserRole(str, enum.Enum):
    USER  = "USER"
    ADMIN = "ADMIN"

# ── Models ─────────────────────────────────────────────
class User(Base):
    __tablename__ = "users"
    id         = Column(Integer, primary_key=True, index=True)
    name       = Column(String, nullable=False)
    email      = Column(String, unique=True, index=True)
    phone      = Column(String, unique=True)
    password   = Column(String, nullable=False)
    role       = Column(Enum(UserRole), default=UserRole.USER)
    created_at = Column(DateTime, default=datetime.utcnow)

class Hospital(Base):
    __tablename__ = "hospitals"
    id                = Column(Integer, primary_key=True, index=True)
    name              = Column(String, nullable=False)
    address           = Column(String)
    lat               = Column(Float, nullable=False)
    lng               = Column(Float, nullable=False)
    icu_beds          = Column(Integer, default=0)
    general_beds      = Column(Integer, default=0)
    icu_available     = Column(Integer, default=0)
    general_available = Column(Integer, default=0)
    phone             = Column(String)
    is_active         = Column(Boolean, default=True)
    ambulances        = relationship("Ambulance", back_populates="hospital")

class Ambulance(Base):
    __tablename__ = "ambulances"
    id           = Column(Integer, primary_key=True, index=True)
    vehicle_no   = Column(String, unique=True)
    driver_name  = Column(String)
    driver_phone = Column(String)
    current_lat  = Column(Float, nullable=True)
    current_lng  = Column(Float, nullable=True)
    status       = Column(Enum(AmbulanceStatus), default=AmbulanceStatus.AVAILABLE)
    hospital_id  = Column(Integer, ForeignKey("hospitals.id"), nullable=True)
    hospital     = relationship("Hospital", back_populates="ambulances")

class EmergencyRequest(Base):
    __tablename__ = "emergency_requests"
    id                   = Column(Integer, primary_key=True, index=True)
    user_id              = Column(Integer, ForeignKey("users.id"))
    patient_name         = Column(String)
    emergency_type       = Column(String)
    severity             = Column(Enum(SeverityLevel))
    location_lat         = Column(Float)
    location_lng         = Column(Float)
    location_address     = Column(String)
    status               = Column(Enum(RequestStatus), default=RequestStatus.PENDING)
    assigned_hospital_id = Column(Integer, ForeignKey("hospitals.id"), nullable=True)
    assigned_ambulance_id= Column(Integer, ForeignKey("ambulances.id"), nullable=True)
    estimated_arrival    = Column(Integer, nullable=True)
    distance_km          = Column(Float, nullable=True)
    created_at           = Column(DateTime, default=datetime.utcnow)
    updated_at           = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    user                 = relationship("User")
    hospital             = relationship("Hospital", foreign_keys=[assigned_hospital_id])
    ambulance            = relationship("Ambulance", foreign_keys=[assigned_ambulance_id])
