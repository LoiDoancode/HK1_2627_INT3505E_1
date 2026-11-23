def v1_create_order(body):
    return {
        "version": "v1",
        "order_id": "ord_v1_101",
        "account_id": body.get("account_id"),
        "status": "created"
    }


def v2_create_order(body):
    return {
        "version": "v2",
        "order_id": "ord_v2_202",
        "account_id": body.get("account_id"),
        "status": "created",
        "features": ["instant_settlement"]
    }
