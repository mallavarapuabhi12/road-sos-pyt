from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import User, Vehicle
from app.schemas.user import VehicleCreateRequest, VehicleUpdateRequest

router = APIRouter(prefix="/api/v1/vehicles", tags=["Vehicles"])


def _serialize(v: Vehicle) -> dict:
    return {
        "id": v.id,
        "user_id": v.user_id,
        "manufacturer": v.manufacturer,
        "model": v.model,
        "registration_number": v.registration_number,
        "vehicle_type": v.vehicle_type,
        "fuel_type": v.fuel_type,
        "description": v.description,
        "created_at": v.created_at.isoformat() if v.created_at else None,
        "updated_at": v.updated_at.isoformat() if v.updated_at else None,
    }


@router.get("")
def list_vehicles(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    vehicles = (
        db.query(Vehicle)
        .filter(Vehicle.user_id == user.id)
        .order_by(Vehicle.created_at.desc())
        .all()
    )
    return [_serialize(v) for v in vehicles]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_vehicle(
    payload: VehicleCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    reg = payload.registration_number.strip().upper()
    dup = (
        db.query(Vehicle)
        .filter(Vehicle.user_id == user.id, Vehicle.registration_number == reg)
        .first()
    )
    if dup:
        raise HTTPException(status_code=409, detail="You already have a vehicle with this registration number.")

    vehicle = Vehicle(
        user_id=user.id,
        manufacturer=payload.manufacturer.strip(),
        model=payload.model.strip(),
        registration_number=reg,
        vehicle_type=payload.vehicle_type,
        fuel_type=payload.fuel_type,
        description=payload.description.strip() if payload.description else None,
    )
    db.add(vehicle)
    db.commit()
    db.refresh(vehicle)
    return _serialize(vehicle)


@router.put("/{vehicle_id}")
def update_vehicle(
    vehicle_id: str,
    payload: VehicleUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    vehicle = db.query(Vehicle).filter(Vehicle.id == vehicle_id, Vehicle.user_id == user.id).first()
    if not vehicle:
        raise HTTPException(status_code=404, detail="Vehicle not found.")
    if payload.registration_number is not None:
        reg = payload.registration_number.strip().upper()
        dup = (
            db.query(Vehicle)
            .filter(
                Vehicle.user_id == user.id,
                Vehicle.registration_number == reg,
                Vehicle.id != vehicle.id,
            )
            .first()
        )
        if dup:
            raise HTTPException(status_code=409, detail="Another vehicle already uses this registration number.")
        vehicle.registration_number = reg
    for field in ("manufacturer", "model", "vehicle_type", "fuel_type", "description"):
        val = getattr(payload, field)
        if val is not None:
            setattr(vehicle, field, val.strip() if isinstance(val, str) else val)
    db.commit()
    db.refresh(vehicle)
    return _serialize(vehicle)


@router.delete("/{vehicle_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_vehicle(
    vehicle_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    vehicle = db.query(Vehicle).filter(Vehicle.id == vehicle_id, Vehicle.user_id == user.id).first()
    if not vehicle:
        raise HTTPException(status_code=404, detail="Vehicle not found.")
    db.delete(vehicle)
    db.commit()
    return None
