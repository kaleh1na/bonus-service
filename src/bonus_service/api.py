from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, FastAPI, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, PlainSerializer

from bonus_service.errors import BonusError, OrderContractError
from bonus_service.service import BonusService, OperationResult


def amount_as_number(amount: Decimal) -> int | float:
    if amount == amount.to_integral_value():
        return int(amount)
    return float(amount)


JsonAmount = Annotated[Decimal, PlainSerializer(amount_as_number, when_used="json")]


class OrderRequest(BaseModel):
    operationId: str = Field(min_length=1)
    orderId: str = Field(min_length=1)


class WithdrawalRequest(OrderRequest):
    amount: Decimal


class BalanceResponse(BaseModel):
    userId: str
    balance: JsonAmount


class OperationResponse(OrderRequest):
    amount: JsonAmount
    balance: JsonAmount


def register_routes(app: FastAPI, service: BonusService) -> None:
    router = APIRouter()
    replay_response = {200: {"model": OperationResponse, "description": "Operation replay"}}

    @router.get("/users/{userId}/balance")
    def get_balance(userId: str) -> BalanceResponse:
        return BalanceResponse(userId=userId, balance=service.get_balance(userId))

    @router.post("/bonuses/topup", status_code=201, responses=replay_response)
    def topup(body: OrderRequest, response: Response) -> OperationResponse:
        result = service.apply("topup", body.operationId, body.orderId)
        if result.replayed:
            response.status_code = 200
        return operation_payload(result)

    @router.post("/bonuses/withdrawals", status_code=201, responses=replay_response)
    def withdraw(body: WithdrawalRequest, response: Response) -> OperationResponse:
        result = service.apply("withdrawal", body.operationId, body.orderId, body.amount)
        if result.replayed:
            response.status_code = 200
        return operation_payload(result)

    @router.post("/bonuses/refunds")
    def refund(body: OrderRequest) -> OperationResponse:
        return operation_payload(service.apply("refund", body.operationId, body.orderId))

    @app.exception_handler(BonusError)
    def bonus_error(_request: Request, error: BonusError) -> JSONResponse:
        status_code = {"ORDER_NOT_FOUND": 404, "ORDER_UNAVAILABLE": 503}.get(error.code, 422)
        return JSONResponse({"code": error.code}, status_code=status_code)

    @app.exception_handler(OrderContractError)
    def contract_error(_request: Request, _error: OrderContractError) -> JSONResponse:
        return JSONResponse({"code": "ORDER_UNAVAILABLE"}, status_code=503)

    app.include_router(router)


def operation_payload(result: OperationResult) -> OperationResponse:
    return OperationResponse(
        operationId=result.operation.operation_id,
        orderId=result.operation.order_id,
        amount=result.operation.amount,
        balance=result.balance,
    )
