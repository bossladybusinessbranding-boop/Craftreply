# CraftReply AI Receptionist

CraftReply is an AI receptionist designed for small crafting businesses. It handles inbound DMs from platforms like Instagram and Etsy, answering questions about pricing, turnaround time, and custom orders, and sending payment links to close sales.

## Features

- **Automated DM Handling**: Real-time response to customer inquiries.
- **Intent Classification**: Uses LLMs to classify messages (pricing, turnaround, custom order, etc.).
- **Payment Integration**: Generates Stripe payment links for easy checkout.
- **Multi-Platform Support**: Webhook handlers for Instagram and Etsy.
- **Escalation Logic**: Automatically detects when a human crafter needs to step in.

## Project Structure

```
.
├── bot/
│   ├── main.py              # FastAPI entry point & Webhook routes
│   ├── models.py            # Pydantic models for profiles, messages, etc.
│   ├── processor.py         # LLM processing logic (intent & response)
│   ├── webhook_handler.py   # Platform-specific payload translation
│   ├── platform_client.py   # Outgoing message clients (Instagram/Etsy)
│   ├── stripe_client.py     # Stripe payment link generation
│   ├── requirements.txt     # Python dependencies
│   └── tests/               # Test suite
├── INTEGRATION.md           # Integration design specification
└── architecture.md          # Core bot architecture design
```

## Setup

1. **Clone the repository**:
   ```bash
   git clone https://github.com/your-username/craftreply.git
   cd craftreply/bot
   ```

2. **Set up a virtual environment**:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

3. **Environment Variables**:
   Create a `.env` file in the `bot/` directory:
   ```
   OPENAI_API_KEY=your_key_here
   STRIPE_API_KEY=your_key_here
   ETSY_API_KEY=your_key_here
   ```

4. **Run the server**:
   ```bash
   uvicorn main:app --host 0.0.0.0 --port 8000
   ```

## API Endpoints

- `POST /configure`: Set up a shop's profile (products, tone, policies).
- `POST /chat`: Internal endpoint for testing conversation flow.
- `POST /webhooks/instagram`: Handle incoming Instagram DMs.
- `POST /webhooks/etsy`: Handle incoming Etsy messages.

## Testing

Run the end-to-end test suite:
```bash
python tests/test_flow.py
```

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
