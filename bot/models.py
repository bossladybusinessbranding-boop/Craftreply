from pydantic import BaseModel, Field
from typing import List, Optional

class Product(BaseModel):
    name: str
    price: float
    description: str
    turnaround_days: int

class BusinessProfile(BaseModel):
    shop_name: str
    tone: str = "friendly"
    welcome_message: str
    products: List[Product]
    custom_order_policy: str
    stripe_api_key: Optional[str] = None
    instagram_page_access_token: Optional[str] = None
    instagram_business_account_id: Optional[str] = None
    etsy_access_token: Optional[str] = None
    etsy_refresh_token: Optional[str] = None
    etsy_token_expires_at: Optional[int] = None

class Message(BaseModel):
    role: str # 'customer' or 'bot'
    content: str

class Conversation(BaseModel):
    customer_id: str
    messages: List[Message]

class IntentResponse(BaseModel):
    intent: str
    response: str
    payment_link_requested: bool = False
    product_name: Optional[str] = None
    escalation_needed: bool = False

class InternalMessage(BaseModel):
    platform: str
    shop_id: str
    customer_id: str
    message_id: str
    text: str
    timestamp: Optional[str] = None
