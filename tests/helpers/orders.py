def order_data(
    order_id: str = "o1",
    *,
    user_id: str = "u1",
    total_amount: int | float = 2000,
    bonus_paid: int | float = 0,
    status: str = "PAID",
) -> dict[str, object]:
    return {
        "orderId": order_id,
        "userId": user_id,
        "totalAmount": total_amount,
        "bonusPaid": bonus_paid,
        "status": status,
    }
