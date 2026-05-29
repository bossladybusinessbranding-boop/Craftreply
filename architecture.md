# CraftReply Architecture Design

## 1. System Overview
CraftReply is an AI-driven receptionist for small crafting businesses. It automates customer interactions on messaging platforms (Instagram, Etsy, etc.) by answering common questions and facilitating sales via payment links.

## 2. Core Components

### 2.1 Intent Classifier
Uses an LLM to categorize incoming messages into:
- `pricing`: Inquiry about product costs.
- `turnaround`: Inquiry about production/shipping time.
- `custom_order`: Inquiry about personalized or unique items.
- `payment_request`: Customer is ready to purchase.
- `order_status`: Inquiry about an existing order.
- `general`: Greetings, thanks, or simple info.
- `human_needed`: Complex requests requiring manual intervention.

### 2.2 Response Engine
Generates context-aware replies using:
- **Business Profile**: Shop name, tone (friendly, professional, etc.), and general policies.
- **Product Catalog**: List of items, prices, and standard turnaround times.
- **Customer History**: Previous interactions (if available).

### 2.3 Payment Integration (Stripe)
When a customer confirms they want to buy:
1. Bot identifies the product/price.
2. Bot calls Stripe API to generate a one-time payment link.
3. Bot sends the link to the customer.

### 2.4 Configuration System
Each crafter has a configuration file/record containing:
- `shop_name`
- `welcome_message`
- `products`: List of `{name, price, description, turnaround_days}`
- `custom_order_policy`
- `stripe_api_key` (or connected account info)

## 3. Data Flow
1. **Inbound Message**: Webhook receives message.
2. **Context Retrieval**: Fetch crafter config and conversation history.
3. **Intent Classification**: LLM determines what the user wants.
4. **Action Selection**:
   - If `pricing`/`turnaround`: LLM generates response using catalog data.
   - If `payment_request`: Trigger Stripe link generation.
   - If `custom_order`: Ask clarifying questions or escalate.
5. **Outbound Message**: Send the generated response/link.

## 4. Tech Stack
- **Backend**: Python 3.11+ with FastAPI.
- **LLM**: OpenAI GPT-4o-mini (via LiteLLM for flexibility).
- **Database**: SQLite (via `team-db` for shared state).
- **Payments**: Stripe Python SDK.

## 5. State Machine
| Current State | Event | Next State | Action |
|---------------|-------|------------|--------|
| Idle | New Message | Processing | Classify Intent |
| Processing | Pricing/Turnaround | Responding | Generate Response from Config |
| Processing | Payment Req | Creating Link | Call Stripe API |
| Processing | Custom Req | Clarifying | Ask for details (material, size, etc.) |
| Processing | Complex Req | Escalated | Notify Crafter |
