import stripe
from django.conf import settings
stripe.api_key = settings.STRIPE_SECRET_KEY 
def StripeMakePayment(amount,currency,package,reference_id):
    session = stripe.checkout.Session.create(
    line_items=[{
      'price_data': {
        'currency': 'usd',
        'product_data': {
          'name': package,
        },
        'unit_amount': amount*100,
      },
      'quantity': 1,
    }],
    mode='payment',
    success_url='http://localhost:4242/success',
    cancel_url='http://localhost:4242/cancel',
    metadata={
            'reference_id': reference_id,
        }
  )

    return session.url, 303