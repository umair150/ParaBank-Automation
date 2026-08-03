async def call_operation(api, operation: str, **params):
    """Calls the named async method on `api` (e.g. a ParaBankApi instance)
    with `params`. Raises KeyError if `api` has no such method."""
    if not hasattr(api, operation):
        raise KeyError(f"Unknown API operation: {operation}")
    method = getattr(api, operation)
    return await method(**params)
