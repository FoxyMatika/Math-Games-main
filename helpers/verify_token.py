from firebase_admin import auth

def verify_token(auth_header: str) -> str | None:
    
    if not auth_header or not auth_header.startswith("Bearer "):
        return None

    token = auth_header.split("Bearer ")[1].strip() 

    try:
        decoded = auth.verify_id_token(token)
        return decoded.get("uid")

    except auth.ExpiredIdTokenError:
        return None
    except auth.RevokedIdTokenError: 
        return None
    except auth.InvalidIdTokenError: 
        return None
    except Exception: 
        return None
