from decimal import Decimal

from fastapi import APIRouter, FastAPI, Path, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, StrictFloat, StrictInt

from bonus_service.errors import BonusError, OrderContractError
from bonus_service.service import BonusService, OperationResult

JsonAmount = StrictInt | StrictFloat


class OrderRequest(BaseModel):
    operation_id: str = Field(alias="operationId", min_length=1)
    order_id: str = Field(alias="orderId", min_length=1)


class WithdrawalRequest(OrderRequest):
    amount: Decimal


class BalanceResponse(BaseModel):
    user_id: str = Field(alias="userId")
    balance: JsonAmount


class OperationResponse(BaseModel):
    operation_id: str = Field(alias="operationId")
    order_id: str = Field(alias="orderId")
    amount: JsonAmount
    balance: JsonAmount


class ErrorResponse(BaseModel):
    code: str


def register_api(app: FastAPI, service: BonusService) -> None:
    router = APIRouter()
    order_errors = {
        404: {"model": ErrorResponse, "description": "Order not found"},
        503: {"model": ErrorResponse, "description": "Order Service unavailable"},
    }
    new_operation_responses = {
        200: {"model": OperationResponse, "description": "Operation replay"},
        **order_errors,
    }

    @router.get("/users/{userId}/balance")
    def get_balance(user_id: str = Path(alias="userId")) -> BalanceResponse:
        return BalanceResponse(
            userId=user_id, balance=_json_amount(service.get_balance(user_id))
        )

    @router.post("/bonuses/topup", status_code=201, responses=new_operation_responses)
    def topup(body: OrderRequest, response: Response) -> OperationResponse:
        result = service.apply("topup", body.operation_id, body.order_id)
        if result.replayed:
            response.status_code = 200
        return _operation_response(result)

    @router.post(
        "/bonuses/withdrawals", status_code=201, responses=new_operation_responses
    )
    def withdraw(body: WithdrawalRequest, response: Response) -> OperationResponse:
        result = service.apply("withdrawal", body.operation_id, body.order_id, body.amount)
        if result.replayed:
            response.status_code = 200
        return _operation_response(result)

    @router.post("/bonuses/refunds", responses=order_errors)
    def refund(body: OrderRequest) -> OperationResponse:
        return _operation_response(
            service.apply("refund", body.operation_id, body.order_id)
        )

    @app.exception_handler(BonusError)
    async def bonus_error(_request: Request, error: BonusError) -> JSONResponse:
        status = {"ORDER_NOT_FOUND": 404, "ORDER_UNAVAILABLE": 503}.get(error.code, 422)
        return JSONResponse(status_code=status, content={"code": error.code})

    @app.exception_handler(OrderContractError)
    async def contract_error(
        _request: Request, _error: OrderContractError
    ) -> JSONResponse:
        return JSONResponse(status_code=503, content={"code": "ORDER_UNAVAILABLE"})

    app.include_router(router)


def _operation_response(result: OperationResult) -> OperationResponse:
    operation = result.operation
    return OperationResponse(
        operationId=operation.operation_id,
        orderId=operation.order_id,
        amount=_json_amount(operation.amount),
        balance=_json_amount(result.balance),
    )


def _json_amount(amount: Decimal) -> int | float:
    if amount == amount.to_integral_value():
        return int(amount)
    return float(amount)
