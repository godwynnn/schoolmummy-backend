from decouple import config

ENV = config("ENV", default="dev")

def get_paystack_keys():
    if ENV == "prod":
        return {
            "public_key": config("PAYSTACK_PUBLIC_KEY"),
            "secret_key": config("PAYSTACK_SECRET_KEY"),   
        }
    return  {
        "public_key": config("PAYSTACK_TEST_PUBLIC_KEY"),
        "secret_key": config("PAYSTACK_TEST_SECRET_KEY"),}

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
        'client_id':config('FLUTTERWAVE_TEST_CLIENT_ID'),
        'client_secret':config('FLUTTERWAVE_TEST_CLIENT_SECRET'),
    }

