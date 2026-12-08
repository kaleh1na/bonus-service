from decimal import Decimal

from fastapi import APIRouter, FastAPI, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from bonus_service.errors import BonusError, OrderContractError
from bonus_service.service import BonusService, OperationResult


class OrderRequest(BaseModel):
    operationId: str = Field(min_length=1)
    orderId: str = Field(min_length=1)


class WithdrawalRequest(OrderRequest):
    amount: Decimal


def register_routes(app: FastAPI, service: BonusService) -> None:
    router = APIRouter()

    @router.get("/users/{user_id}/balance", response_model=None)
    def get_balance(user_id: str) -> dict[str, str | Decimal]:
        return {"userId": user_id, "balance": service.get_balance(user_id)}

    @router.post("/bonuses/topup", status_code=201, response_model=None)
    def topup(body: OrderRequest, response: Response) -> dict[str, str | Decimal]:
        result = service.apply("topup", body.operationId, body.orderId)
        if result.replayed:
            response.status_code = 200
        return operation_payload(result)

    @router.post("/bonuses/withdrawals", status_code=201, response_model=None)
    def withdraw(body: WithdrawalRequest, response: Response) -> dict[str, str | Decimal]:
        result = service.apply("withdrawal", body.operationId, body.orderId, body.amount)
        if result.replayed:
            response.status_code = 200
        return operation_payload(result)

    @router.post("/bonuses/refunds", response_model=None)
    def refund(body: OrderRequest) -> dict[str, str | Decimal]:
        return operation_payload(service.apply("refund", body.operationId, body.orderId))

    @app.exception_handler(BonusError)
    def bonus_error(_request: Request, error: BonusError) -> JSONResponse:
        status_code = {"ORDER_NOT_FOUND": 404, "ORDER_UNAVAILABLE": 503}.get(error.code, 422)
        return JSONResponse({"code": error.code}, status_code=status_code)

    @app.exception_handler(OrderContractError)
    def contract_error(_request: Request, _error: OrderContractError) -> JSONResponse:
        return JSONResponse({"code": "ORDER_UNAVAILABLE"}, status_code=503)

    app.include_router(router)


def operation_payload(result: OperationResult) -> dict[str, str | Decimal]:
    return {
        "operationId": result.operation.operation_id,
        "orderId": result.operation.order_id,
        "amount": result.operation.amount,
        "balance": result.balance,
    }
