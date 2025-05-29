import hashlib
import hmac
import logging
import os
from azure.functions import HttpRequest

def verify_webhook_signature(req: HttpRequest) -> bool:
    """Verify WhatsApp webhook signature"""
    try:
        app_secret = os.getenv("WHATSAPP_APP_SECRET")
        if not app_secret:
            logging.warning("WHATSAPP_APP_SECRET not configured, skipping signature verification")
            return True
        
        signature = req.headers.get("X-Hub-Signature-256", "")
        if not signature:
            logging.warning("No signature provided in webhook")
            return False
        
        # Remove 'sha256=' prefix
        expected_signature = signature.replace("sha256=", "")
        
        # Calculate signature
        body = req.get_body()
        calculated_signature = hmac.new(
            app_secret.encode(),
            body,
            hashlib.sha256
        ).hexdigest()
        
        # Compare signatures
        if hmac.compare_digest(expected_signature, calculated_signature):
            logging.info("Webhook signature verified successfully")
            return True
        else:
            logging.warning("Webhook signature verification failed")
            return False
            
    except Exception as e:
        logging.error(f"Error verifying webhook signature: {str(e)}")
        return False
