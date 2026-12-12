class InsufficientStockError(Exception):

    def __init__(
        self,
        product_id,
        product_name,
        requested,
        available
    ):
        self.details = {
            "product_id": product_id,
            "product_name": product_name,
            "requested": requested,
            "available": available
        }

        super().__init__("Insufficient stock")