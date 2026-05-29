from fastapi import FastAPI, HTTPException, Request, Header
from pydantic import BaseModel
from typing import Dict, List, Optional
import os
import json
import subprocess

from models import BusinessProfile, Conversation, Message, IntentResponse
from processor import BotProcessor
from stripe_client import StripeClient
from webhook_handler import WebhookHandler
from platform_client import PlatformClient

app = FastAPI()

platform_client = PlatformClient()

def run_db_cmd(cmd: str):
    """Utility to run team-db commands."""
    try:
        result = subprocess.run(
            ["team-db", cmd],
            capture_output=True, text=True, check=True
        )
        return json.loads(result.stdout)
    except subprocess.CalledProcessError as e:
        print(f"DB Error: {e.stderr}")
        raise HTTPException(status_code=500, detail="Database error")
    except Exception as e:
        print(f"Error: {e}")
        return []

def get_profile_from_db(shop_id: str) -> Optional[BusinessProfile]:
    # Use single-quote escaping for safe SQL
    safe_shop_id = shop_id.replace("'", "''")
    query = f"SELECT config FROM profiles WHERE shop_id = '{safe_shop_id}'"
    data = run_db_cmd(query)
    if data and len(data) > 0:
        config_str = data[0]["config"]
        return BusinessProfile(**json.loads(config_str))
    return None

def save_profile_to_db(shop_id: str, profile: BusinessProfile):
    config_json = profile.json()
    safe_shop_id = shop_id.replace("'", "''")
    safe_config = config_json.replace("'", "''")
    cmd = f"INSERT OR REPLACE INTO profiles (shop_id, config) VALUES ('{safe_shop_id}', '{safe_config}')"
    run_db_cmd(cmd)

def get_conversation_history(shop_id: str, customer_id: str) -> List[Message]:
    conv_id = f"{shop_id}:{customer_id}"
    safe_conv_id = conv_id.replace("'", "''")
    query = f"SELECT messages FROM conversations WHERE id = '{safe_conv_id}'"
    data = run_db_cmd(query)
    if data and len(data) > 0:
        msgs_json = data[0]["messages"]
        msgs_data = json.loads(msgs_json)
        return [Message(**m) for m in msgs_data]
    return []

def save_conversation_history(shop_id: str, customer_id: str, messages: List[Message]):
    conv_id = f"{shop_id}:{customer_id}"
    msgs_json = json.dumps([m.dict() for m in messages])
    safe_conv_id = conv_id.replace("'", "''")
    safe_msgs = msgs_json.replace("'", "''")
    cmd = f"INSERT OR REPLACE INTO conversations (id, messages) VALUES ('{safe_conv_id}', '{safe_msgs}')"
    run_db_cmd(cmd)

def log_escalation(shop_id: str, customer_id: str, reason: str):
    safe_shop_id = shop_id.replace("'", "''")
    safe_cust_id = customer_id.replace("'", "''")
    safe_reason = reason.replace("'", "''")
    cmd = f"INSERT INTO escalations (shop_id, customer_id, reason, status) VALUES ('{safe_shop_id}', '{safe_cust_id}', '{safe_reason}', 'open')"
    run_db_cmd(cmd)

# Initialize WebhookHandler with DB functions
webhook_handler = WebhookHandler(
    get_profile_func=get_profile_from_db,
    get_history_func=get_conversation_history,
    save_history_func=save_conversation_history
)

class ChatRequest(BaseModel):
    shop_id: str
    customer_id: str
    message: str

class ChatResponse(BaseModel):
    response: str
    payment_link: Optional[str] = None
    escalated: bool = False

@app.post("/configure")
async def configure_shop(shop_id: str, profile: BusinessProfile):
    save_profile_to_db(shop_id, profile)
    return {"status": "success", "shop_id": shop_id}

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    profile = get_profile_from_db(request.shop_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Shop not found")
    
    history = get_conversation_history(request.shop_id, request.customer_id)
    history.append(Message(role="customer", content=request.message))
    
    processor = BotProcessor(profile)
    stripe_client = StripeClient(profile.stripe_api_key)
    
    conversation = Conversation(
        customer_id=request.customer_id,
        messages=history
    )
    
    result: IntentResponse = processor.process_message(conversation)
    
    history.append(Message(role="bot", content=result.response))
    save_conversation_history(request.shop_id, request.customer_id, history)
    
    payment_link = None
    if result.payment_link_requested and result.product_name:
        product = next((p for p in profile.products if p.name.lower() == result.product_name.lower()), None)
        if product:
            payment_link = stripe_client.create_payment_link(product.name, product.price)
    
    return ChatResponse(
        response=result.response,
        payment_link=payment_link,
        escalated=result.escalation_needed
    )

@app.get("/webhooks/instagram")
async def verify_instagram(hub_mode: str = None, hub_challenge: str = None, hub_verify_token: str = None):
    # Standard query params for verification
    return hub_challenge

@app.post("/webhooks/instagram")
async def instagram_webhook(request: Request, shop_id: str):
    payload = await request.json()
    result = await webhook_handler.handle_instagram(shop_id, payload)
    
    if result and not result.get("error"):
        if result.get("escalated"):
            log_escalation(shop_id, result["customer_id"], result["response"])
            print(f"ESCALATION for shop {shop_id}: {result['response']}")
        else:
            profile = get_profile_from_db(shop_id)
            if profile and profile.instagram_page_access_token and profile.instagram_business_account_id:
                if profile.instagram_page_access_token == "mock_token":
                    print(f"MOCK SEND to Instagram ({result['customer_id']}): {result['response']}")
                else:
                    await platform_client.send_instagram_message(
                        profile.instagram_page_access_token,
                        profile.instagram_business_account_id,
                        result["customer_id"],
                        result["response"]
                    )
    return {"status": "ok"}

@app.post("/webhooks/etsy")
async def etsy_webhook(request: Request, shop_id: str):
    payload = await request.json()
    result = await webhook_handler.handle_etsy(shop_id, payload)
    
    if result and not result.get("error"):
        if result.get("escalated"):
            log_escalation(shop_id, result["customer_id"], result["response"])
            print(f"ESCALATION for shop {shop_id}: {result['response']}")
        else:
            profile = get_profile_from_db(shop_id)
            if profile and profile.etsy_access_token:
                if profile.etsy_access_token == "mock_token":
                    print(f"MOCK SEND to Etsy ({result['customer_id']}): {result['response']}")
                else:
                    await platform_client.send_etsy_message(
                        profile.etsy_access_token,
                        shop_id,
                        result["customer_id"],
                        result["response"]
                    )
    return {"status": "ok"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
