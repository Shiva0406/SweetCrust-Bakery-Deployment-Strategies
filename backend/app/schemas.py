"""Request/response schemas validate incoming API data."""
from pydantic import BaseModel, Field, EmailStr
class CustomerIn(BaseModel): name: str=Field(min_length=2,max_length=120); email: EmailStr
class OrderLineIn(BaseModel): product_id: int; quantity: int=Field(ge=1,le=50)
class OrderIn(BaseModel): customer_name: str=Field(min_length=2,max_length=120); email: EmailStr; items: list[OrderLineIn]=Field(min_length=1)
class ReviewIn(BaseModel): product_id: int; customer_name: str=Field(min_length=2,max_length=120); rating: int=Field(ge=1,le=5); comment: str=Field(min_length=3,max_length=1500)
