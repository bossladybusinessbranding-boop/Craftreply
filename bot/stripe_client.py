import stripe
import os
from typing import Optional

class StripeClient:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("STRIPE_API_KEY")
        if self.api_key:
            stripe.api_key = self.api_key

    def create_payment_link(self, product_name: str, price: float) -> str:
        if not self.api_key:
            return f"https://mock-payment-link.com/{product_name.replace(' ', '-').lower()}"
        
        try:
            # First, find or create the product
            # In a real app, you'd probably sync your catalog to Stripe
            # For this demo, we'll create a simple price on the fly
            
            stripe_product = stripe.Product.create(name=product_name)
            stripe_price = stripe.Price.create(
                product=stripe_product.id,
                unit_amount=int(price * 100),
                currency="usd",
            )
            
            payment_link = stripe.PaymentLink.create(
                line_items=[{"price": stripe_price.id, "quantity": 1}],
            )
            return payment_link.url
        except Exception as e:
            print(f"Stripe error: {e}")
            return f"https://mock-payment-link.com/error?msg={str(e)}"
