class BonusError(Exception):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


class OrderContractError(Exception):
    def __init__(self, field: str) -> None:
        super().__init__(field)
        self.field = field
