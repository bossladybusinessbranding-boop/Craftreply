import json
import os
from typing import List, Optional
from litellm import completion
from models import BusinessProfile, Conversation, IntentResponse, Message

SYSTEM_PROMPT = """You are an AI receptionist for a crafting business named {shop_name}.
Your goal is to help customers with their inquiries and close sales.

Business Context:
- Tone: {tone}
- Welcome Message: {welcome_message}
- Products: {products_json}
- Custom Order Policy: {custom_order_policy}

Guidelines:
1. Classify the customer's intent.
2. If they ask about pricing or turnaround time, use the product list provided.
3. If they want to buy a specific product, set `payment_link_requested` to true and provide the `product_name`.
4. If the request is complex or they ask for something not covered by policies, set `escalation_needed` to true.
5. Keep responses friendly and helpful.

Response Format (JSON):
{{
    "intent": "string",
    "response": "string",
    "payment_link_requested": boolean,
    "product_name": "string or null",
    "escalation_needed": boolean
}}
"""

class BotProcessor:
    def __init__(self, business_profile: BusinessProfile):
        self.profile = business_profile

    def process_message(self, conversation: Conversation) -> IntentResponse:
        products_json = json.dumps([p.dict() for p in self.profile.products], indent=2)
        
        prompt = SYSTEM_PROMPT.format(
            shop_name=self.profile.shop_name,
            tone=self.profile.tone,
            welcome_message=self.profile.welcome_message,
            products_json=products_json,
            custom_order_policy=self.profile.custom_order_policy
        )

        messages = [{"role": "system", "content": prompt}]
        for msg in conversation.messages:
            role = "user" if msg.role == "customer" else "assistant"
            messages.append({"role": role, "content": msg.content})

        if not os.getenv("OPENAI_API_KEY"):
            # Mock response for testing
            content = self._mock_response(conversation)
        else:
            response = completion(
                model="openai/gpt-4o-mini",
                messages=messages,
                response_format={"type": "json_object"}
            )
            content = response.choices[0].message.content
        
        try:
            data = json.loads(content)
            return IntentResponse(**data)
        except Exception as e:
            # Fallback in case LLM outputs invalid JSON or missing fields
            return IntentResponse(
                intent="error",
                response="I'm sorry, I'm having trouble processing that right now.",
                escalation_needed=True
            )

    def _mock_response(self, conversation: Conversation) -> str:
        last_msg = conversation.messages[-1].content.lower()
        
        # Check for product specific mentions
        matching_product = None
        for p in self.profile.products:
            if p.name.lower() in last_msg:
                matching_product = p
                break
        
        if "price" in last_msg or "how much" in last_msg or "cost" in last_msg:
            if matching_product:
                resp = f"The {matching_product.name} is ${matching_product.price:.2f}."
            else:
                product_list = ", ".join([f"{p.name} (${p.price:.2f})" for p in self.profile.products])
                resp = f"We have several items: {product_list}. Which one are you interested in?"
            
            return json.dumps({
                "intent": "pricing",
                "response": resp,
                "payment_link_requested": False,
                "product_name": None,
                "escalation_needed": False
            })
            
        elif "buy" in last_msg or "purchase" in last_msg or "order" in last_msg:
            if matching_product:
                return json.dumps({
                    "intent": "payment_request",
                    "response": f"Great! I can help you purchase the {matching_product.name}. Here is the payment link.",
                    "payment_link_requested": True,
                    "product_name": matching_product.name,
                    "escalation_needed": False
                })
            else:
                return json.dumps({
                    "intent": "payment_request",
                    "response": "Which product would you like to buy? We have " + ", ".join([p.name for p in self.profile.products]),
                    "payment_link_requested": False,
                    "product_name": None,
                    "escalation_needed": False
                })
        elif "turnaround" in last_msg or "how long" in last_msg or "shipping" in last_msg:
            if matching_product:
                resp = f"The turnaround time for {matching_product.name} is {matching_product.turnaround_days} days."
            else:
                resp = "Most of our items take 3-7 days to produce."
            return json.dumps({
                "intent": "turnaround",
                "response": resp,
                "payment_link_requested": False,
                "product_name": None,
                "escalation_needed": False
            })
        elif "human" in last_msg or "help" in last_msg or "talk to" in last_msg:
             return json.dumps({
                "intent": "escalate",
                "response": "I'm connecting you with the shop owner right away.",
                "payment_link_requested": False,
                "product_name": None,
                "escalation_needed": True
            })
        else:
            return json.dumps({
                "intent": "general",
                "response": f"Hello! Welcome to {self.profile.shop_name}. How can I help you today?",
                "payment_link_requested": False,
                "product_name": None,
                "escalation_needed": False
            })
