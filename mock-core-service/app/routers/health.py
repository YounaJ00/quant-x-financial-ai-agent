from fastapi import APIRouter

router = APIRouter(prefix="/core", tags=["health"])


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "healthy"}
