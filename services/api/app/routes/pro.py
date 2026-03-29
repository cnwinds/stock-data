from fastapi import APIRouter, Depends

from services.api.app.deps import get_store
from services.api.app.schemas import ProData, ProRequest, ProResponse
from services.api.app.store import MarketStore

router = APIRouter(prefix="/api/v1", tags=["pro"])


@router.post("/pro", response_model=ProResponse)
def pro_query(request: ProRequest, store: MarketStore = Depends(get_store)) -> ProResponse:
    fields, items = store.pro_query(request.api_name, request.params, request.fields)
    return ProResponse(data=ProData(fields=fields, items=items))
