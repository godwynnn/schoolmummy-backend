from decouple import config

ENV = config("ENV", default="dev")

def get_paystack_keys():
    if ENV == "prod":
        return (
            config("PAYSTACK_PUBLIC_KEY"),
            config("PAYSTACK_SECRET_KEY"),
        )
    return (
        config("PAYSTACK_TEST_PUBLIC_KEY"),
        config("PAYSTACK_TEST_SECRET_KEY"),
    )

def get_stripe_key():
    return (
        config("STRIPE_SECRET_KEY")
        if ENV == "prod"
        else config("STRIPE_TEST_SECRET_KEY")
    )

def get_paypal_keys():
    if ENV == "prod":
        return {
            "client_id": config("PAYPAL_CLIENT_ID"),
            "secret": config("PAYPAL_SECRET"),
            "base": "https://api-m.paypal.com",
        }
    return {
        "client_id": config("PAYPAL_SANDBOX_CLIENT_ID"),
        "secret": config("PAYPAL_SANDBOX_SECRET"),
        "base": "https://api-m.sandbox.paypal.com",
    }


def get_flutterwave_keys():
    if ENV == "prod":
        return {
            "public_key": config("FLUTTERWAVE_PUBLIC_KEY"),
            "secret_key": config("FLUTTERWAVE_SECRET_KEY"),
            "encryption_key": config("FLUTTERWAVE_ENCRYPTION_KEY"),
            "base": "https://api.flutterwave.com/v3",
        }
    return {
        "public_key": config("FLUTTERWAVE_TEST_PUBLIC_KEY"),
        "secret_key": config("FLUTTERWAVE_TEST_SECRET_KEY"),
        "encryption_key": config("FLUTTERWAVE_TEST_ENCRYPTION_KEY"),
        "base": "https://api.flutterwave.com/v3",
    }

