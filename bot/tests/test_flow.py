import requests
import json
import time
import subprocess
import os

def test_flow():
    # 1. Start the server in the background
    print("Starting server...")
    venv_python = "/home/team/shared/bot/venv/bin/python"
    env = os.environ.copy()
    env["PYTHONPATH"] = "/home/team/shared/bot"
    
    server_process = subprocess.Popen(
        [venv_python, "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"],
        cwd="/home/team/shared/bot",
        env=env
    )
    time.sleep(10) # Wait for server to start
    
    try:
        base_url = "http://localhost:8000"
        shop_id = "test-crafter-1"
        
        # 2. Configure the shop
        print("Configuring shop...")
        profile = {
            "shop_name": "Knotty Knits",
            "welcome_message": "Hi! Welcome to Knotty Knits.",
            "products": [
                {"name": "Blue Scarf", "price": 25.0, "description": "Hand-knitted wool scarf", "turnaround_days": 5},
                {"name": "Red Beanie", "price": 15.0, "description": "Warm winter beanie", "turnaround_days": 3}
            ],
            "custom_order_policy": "We take custom orders with a 2-week lead time.",
            "instagram_page_access_token": "mock_token",
            "instagram_business_account_id": "mock_biz_id",
            "etsy_access_token": "mock_token"
        }
        resp = requests.post(f"{base_url}/configure?shop_id={shop_id}", json=profile)
        print(f"Configure response: {resp.status_code} {resp.text}")
        
        # 3. Chat - Price inquiry
        print("\nTesting pricing inquiry...")
        chat_req = {
            "shop_id": shop_id,
            "customer_id": "cust-1",
            "message": "How much is the blue scarf?"
        }
        resp = requests.post(f"{base_url}/chat", json=chat_req)
        print(f"Pricing response: {resp.json()}")
        
        # 4. Webhooks - Instagram
        print("\nTesting Instagram Webhook...")
        payload_insta = {
            "object": "instagram",
            "entry": [
                {
                    "id": "mock_biz_id",
                    "time": int(time.time()),
                    "messaging": [
                        {
                            "sender": {"id": "insta_user_123"},
                            "recipient": {"id": "mock_biz_id"},
                            "message": {
                                "mid": "m_insta_1",
                                "text": "How long is turnaround for beanies?"
                            }
                        }
                    ]
                }
            ]
        }
        resp = requests.post(f"{base_url}/webhooks/instagram?shop_id={shop_id}", json=payload_insta)
        print(f"Instagram Webhook Status: {resp.status_code}")

        # 5. Webhooks - Etsy
        print("\nTesting Etsy Webhook...")
        payload_etsy = {
            "data": {
                "message_text": "I want to buy the red beanie",
                "sender_id": "etsy_user_456",
                "message_id": "e_msg_1"
            }
        }
        resp = requests.post(f"{base_url}/webhooks/etsy?shop_id={shop_id}", json=payload_etsy)
        print(f"Etsy Webhook Status: {resp.status_code}")

        # 6. Escalation Test
        print("\nTesting Escalation via Webhook...")
        payload_esc = {
            "data": {
                "message_text": "I need help from a human please",
                "sender_id": "cust_trouble",
                "message_id": "e_msg_esc"
            }
        }
        resp = requests.post(f"{base_url}/webhooks/etsy?shop_id={shop_id}", json=payload_esc)
        print(f"Escalation Webhook Status: {resp.status_code}")

        # Verify escalation in DB
        print("\nVerifying escalation in DB...")
        esc_check = subprocess.run(
            ["team-db", f"SELECT reason FROM escalations WHERE customer_id = 'cust_trouble'"],
            capture_output=True, text=True
        )
        print(f"DB Escalation check: {esc_check.stdout}")

    except Exception as e:
        print(f"Test failed with error: {e}")
    finally:
        print("\nShutting down server...")
        server_process.terminate()
        server_process.wait()

if __name__ == "__main__":
    test_flow()
