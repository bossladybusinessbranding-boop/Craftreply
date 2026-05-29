import httpx
import asyncio
from typing import Optional

class PlatformClient:
    def __init__(self):
        # We'll use a single client for efficiency
        self.client = httpx.AsyncClient()

    async def send_instagram_message(self, page_access_token: str, instagram_business_id: str, recipient_id: str, text: str):
        # https://developers.facebook.com/docs/messenger-platform/instagram/features/send-api
        url = f"https://graph.facebook.com/v17.0/{instagram_business_id}/messages"
        params = {
            "access_token": page_access_token
        }
        payload = {
            "recipient": {"id": recipient_id},
            "message": {"text": text}
        }
        
        # Simple retry logic with exponential backoff
        for attempt in range(4):
            try:
                response = await self.client.post(url, params=params, json=payload)
                if response.status_code == 200:
                    return response.json()
                elif response.status_code == 429:
                    # Rate limited
                    wait_time = 2 ** attempt
                    await asyncio.sleep(wait_time)
                else:
                    print(f"Error sending Instagram message: {response.text}")
                    break
            except Exception as e:
                print(f"Exception sending Instagram message: {e}")
                await asyncio.sleep(2 ** attempt)
        return None

    async def send_etsy_message(self, access_token: str, shop_id: str, recipient_id: str, text: str):
        # Etsy V3 API - Create member message
        # In a real app, 'shop_id' for the URL might be different from the one in our DB if our DB uses a custom slug.
        # Assuming shop_id passed here is the Etsy Shop ID.
        url = f"https://openapi.etsy.com/v3/application/shops/{shop_id}/messages"
        headers = {
            "Authorization": f"Bearer {access_token}",
            "x-api-key": "YOUR_ETSY_API_KEY" # This should be passed or from env
        }
        payload = {
            "to_user_id": int(recipient_id),
            "message": text
        }
        
        for attempt in range(4):
            try:
                response = await self.client.post(url, headers=headers, json=payload)
                if response.status_code in [200, 201]:
                    return response.json()
                elif response.status_code == 429:
                    await asyncio.sleep(2 ** attempt)
                else:
                    print(f"Error sending Etsy message: {response.text}")
                    break
            except Exception as e:
                print(f"Exception sending Etsy message: {e}")
                await asyncio.sleep(2 ** attempt)
        return None

    async def close(self):
        await self.client.aclose()
