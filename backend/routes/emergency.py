"""Emergency route — works without any AI/network dependency."""

from fastapi import APIRouter
from backend.models.contracts import EmergencyRequest, EmergencyResponse

router = APIRouter()


@router.post("/emergency", response_model=EmergencyResponse)
async def trigger_emergency(request: EmergencyRequest):
    """
    Emergency endpoint — always works, no AI dependency.
    Logs the emergency and returns confirmation.
    """
    print(f"[EMERGENCY] ⚠️  EMERGENCY TRIGGERED at {request.timestamp}")
    if request.location:
        print(f"[EMERGENCY] Location: {request.location}")

    return EmergencyResponse(
        status="triggered",
        message="Emergency alert activated. Help is being notified.",
    )
