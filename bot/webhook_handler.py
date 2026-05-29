import hmac
import hashlib
import json
from typing import Optional, Dict, Any, List
from models import InternalMessage, Message, IntentResponse, Conversation
from processor import BotProcessor
from stripe_client import StripeClient

class WebhookHandler:
    def __init__(self, get_profile_func, get_history_func, save_history_func):
        self.get_profile = get_profile_func
        self.get_history = get_history_func
        self.save_history = save_history_func

    async def handle_instagram(self, shop_id: str, payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        for entry in payload.get('entry', []):
            for messaging_event in entry.get('messaging', []):
                if 'message' in messaging_event and not messaging_event['message'].get('is_echo'):
                    sender_id = messaging_event['sender']['id']
                    message_text = messaging_event['message'].get('text')
                    message_id = messaging_event['message'].get('mid')
                    
                    if message_text:
                        internal_msg = InternalMessage(
                            platform="instagram",
                            shop_id=shop_id,
                            customer_id=sender_id,
                            message_id=message_id,
                            text=message_text
                        )
                        return await self._process_internal(internal_msg)
        return None

    async def handle_etsy(self, shop_id: str, payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        data = payload.get('data', {})
        message_text = data.get('message_text')
        sender_id = str(data.get('sender_id'))
        message_id = str(data.get('message_id'))
        
        if message_text and sender_id:
            internal_msg = InternalMessage(
                platform="etsy",
                shop_id=shop_id,
                customer_id=sender_id,
                message_id=message_id,
                text=message_text
            )
            return await self._process_internal(internal_msg)
        return None

    async def _process_internal(self, msg: InternalMessage) -> Dict[str, Any]:
        profile = self.get_profile(msg.shop_id)
        if not profile:
            return {"error": "Shop not found"}

        # Fetch history
        history = self.get_history(msg.shop_id, msg.customer_id)
        
        # Check if escalated - if the conversation is already in escalated state, 
        # we might want to skip bot processing.
        # For simplicity, we check if the last message was marked as escalated or if we have a flag.
        # Here we just check if it's already escalated in the history if we had that info.
        
        # Append new message
        history.append(Message(role="customer", content=msg.text))
        
        # Process with Bot
        processor = BotProcessor(profile)
        conversation = Conversation(
            customer_id=msg.customer_id,
            messages=history
        )
        
        result: IntentResponse = processor.process_message(conversation)
        
        if result.escalation_needed:
            # Save the customer message but don't append bot response to history if we want to stop it
            self.save_history(msg.shop_id, msg.customer_id, history)
            return {
                "platform": msg.platform,
                "customer_id": msg.customer_id,
                "response": result.response,
                "escalated": True,
                "shop_id": msg.shop_id
            }

        # Append bot response to history
        history.append(Message(role="bot", content=result.response))
        self.save_history(msg.shop_id, msg.customer_id, history)
        
        # Handle payment links
        payment_link = None
        if result.payment_link_requested and result.product_name:
            stripe_client = StripeClient(profile.stripe_api_key)
            product = next((p for p in profile.products if p.name.lower() == result.product_name.lower()), None)
            if product:
                payment_link = stripe_client.create_payment_link(product.name, product.price)
                if payment_link:
                    result.response += f"\n\nHere is your payment link: {payment_link}"
                    # Update history with the link
                    history[-1].content = result.response
                    self.save_history(msg.shop_id, msg.customer_id, history)

        return {
            "platform": msg.platform,
            "customer_id": msg.customer_id,
            "response": result.response,
            "payment_link": payment_link,
            "escalated": False,
            "shop_id": msg.shop_id
        }

    def verify_instagram_signature(self, payload: bytes, signature: str, app_secret: str) -> bool:
        if not signature:
            return False
        try:
            sha_name, signature_hash = signature.split('=')
            if sha_name != 'sha1':
                return False
            mac = hmac.new(app_secret.encode('utf-8'), msg=payload, digestmod=hashlib.sha1)
            return hmac.compare_digest(mac.hexdigest(), signature_hash)
        except Exception:
            return False

    def verify_etsy_signature(self, payload: bytes, signature: str, shared_secret: str) -> bool:
        if not signature:
            return False
        mac = hmac.new(shared_secret.encode('utf-8'), msg=payload, digestmod=hashlib.sha256)
        return hmac.compare_digest(mac.hexdigest(), signature)
