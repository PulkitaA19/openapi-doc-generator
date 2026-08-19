from typing import List, Optional
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field

app = FastAPI(title="Warehouse Inventory API", version="2.1.0")


class ProductItem(BaseModel):
    sku: str = Field(..., description="Stock keeping unit code")
    name: str = Field(..., description="Item display name")
    quantity: int = Field(default=0, ge=0)
    unit_price: float = Field(..., gt=0)


class ProductOut(ProductItem):
    id: int


_IN_MEMORY_DB: dict[int, ProductOut] = {}


@app.get(
    "/api/v1/products",
    response_model=List[ProductOut],
    status_code=status.HTTP_200_OK,
)
def list_products(limit: int = 50, offset: int = 0):
    """Retrieve all stored inventory items with pagination."""
    items = list(_IN_MEMORY_DB.values())
    return items[offset : offset + limit]


@app.post(
    "/api/v1/products",
    response_model=ProductOut,
    status_code=status.HTTP_201_CREATED,
)
def create_product(payload: ProductItem):
    """Register a new product in the inventory catalog."""
    new_id = len(_IN_MEMORY_DB) + 1
    record = ProductOut(id=new_id, **payload.model_dump())
    _IN_MEMORY_DB[new_id] = record
    return record


@app.delete(
    "/api/v1/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT
)
def remove_product(product_id: int):
    """Delete a product by primary key."""
    if product_id not in _IN_MEMORY_DB:
        raise HTTPException(status_code=404, detail="Product not found")
    del _IN_MEMORY_DB[product_id]