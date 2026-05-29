# CraftReply Integration Layer Design

This document outlines the design for connecting CraftReply to messaging platforms, specifically Instagram and Etsy.

## 1. Webhook Endpoints

The bot will expose a unified webhook listener with platform-specific paths.

### Instagram Graph API
- **Endpoint**: `POST /webhooks/instagram`
- **Verification**: `GET /webhooks/instagram` (Standard Facebook Webhook verification using `hub.mode`, `hub.verify_token`, and `hub.challenge`).
- **Object**: `instagram`
- **Field**: `messages`

### Etsy Messaging API
- **Endpoint**: `POST /webhooks/etsy`
- **Verification**: Etsy uses an `X-Etsy-Signature` header for request verification. The bot will compute the HMAC-SHA256 signature using the shared secret and compare it.
- **Event**: `shop_message.created` (Etsy v3 API).

---

## 2. Authentication Flow

### Instagram (via Meta)
1. **Initial Setup**: Crafter logs in via Facebook, granting `instagram_manage_messages` and `pages_manage_metadata` permissions.
2. **Token Exchange**: Exchange short-lived user token for a long-lived Page Access Token.
3. **Storage**: Store `page_access_token` and `instagram_business_account_id` in the `profiles` table in `team-db`.
4. **Renewal**: Page Access Tokens are valid for ~60 days; the system should proactively refresh them or notify the user.

### Etsy
1. **Initial Setup**: Crafter authorizes CraftReply via Etsy OAuth 2.0 (Authorization Code Flow) with `messages_r` and `messages_w` scopes.
2. **Token Exchange**: Exchange authorization code for access and refresh tokens.
3. **Storage**: Store `access_token`, `refresh_token`, and `expires_at` in the `profiles` table.
4. **Renewal**: Automatically use the `refresh_token` when the `access_token` expires.

---

## 3. Message Format Translation

To maintain a platform-agnostic core, all messages are translated into a unified schema.

### Internal Message Schema
```json
{
  "platform": "instagram" | "etsy",
  "shop_id": "string",
  "customer_id": "string",
  "message_id": "string",
  "text": "string",
  "timestamp": "iso-8601"
}
```

### Instagram -> Internal
- **Input**: `entry[0].messaging[0].message.text`
- **Customer ID**: `entry[0].messaging[0].sender.id`
- **Message ID**: `entry[0].messaging[0].message.mid`

### Etsy -> Internal
- **Input**: `data.message_text` (from webhook payload)
- **Customer ID**: `data.sender_id`
- **Message ID**: `data.message_id`

---

## 4. Rate Limiting and Retries

### Rate Limiting
- **Outgoing**: Implement a per-shop rate limit (e.g., 5 messages/second) to stay within platform quotas.
- **Incoming**: Use a message queue (e.g., Redis or a lightweight DB-based queue) to handle bursts of DMs without blocking the webhook response.

### Retries
- **Webhook Failures**: Return a 200 OK immediately after receiving the message. If processing fails, retry internally.
- **Outgoing Failures**: Use exponential backoff (1s, 2s, 4s, 8s) for 5xx errors or network timeouts.
- **Handling 429s**: If a platform returns a "Too Many Requests" error, pause outgoing messages for that shop based on the `Retry-After` header.

---

## 5. Escalation Notification

When the bot identifies an intent that requires human intervention (e.g., "escalate", "talk to human", or complex custom orders beyond catalog logic), it triggers an escalation.

### Escalation Logic
1. **Intent Classification**: The LLM processor identifies a `human_needed` intent or fails to resolve a customer query after multiple turns.
2. **Flagging**: The processor sets `escalated: true` in the API response.
3. **Bot Suppression**: Once `escalated` is true for a specific `(shop_id, customer_id)`, the integration layer will ignore further incoming messages from that customer and instead forward them to the escalation channel until a "Resolve" action is taken by the crafter.

### Notification Channels
- **WhatsApp/SMS**: Integration with Twilio to send a summary of the customer's request and a link to the chat history.
- **In-App/Platform DM**: The bot sends a message to the *crafter's* primary account (if different from the business account) with the alert.
- **Email**: Fallback channel with a direct login link to the CraftReply admin dashboard.

---

## 6. Platform Limitations

To ensure compliance and avoid account suspension, the system must adhere to platform-specific constraints.

### Instagram (Meta)
- **Initiating Conversations**: Bots cannot initiate a DM with a user who has not messaged the business account first. 
- **24-Hour Window**: Responses can only be sent within 24 hours of the user's last message. Outside this window, only specific "Human Agent" tags can be used (manually by the crafter).
- **Opt-Out**: The bot must respect "Stop" or "Unsubscribe" keywords immediately.

### Etsy
- **API Availability**: Messaging API access is often restricted to "Commercial Access" apps; personal apps may face tighter rate limits.
- **Content Restrictions**: Messages cannot contain excessive marketing or external links that bypass Etsy's marketplace (excluding the approved Stripe payment links if they don't violate Etsy's fee avoidance policies).
- **Feedback**: Bots cannot solicit reviews or feedback in an automated way that violates Etsy's anti-spam policies.
