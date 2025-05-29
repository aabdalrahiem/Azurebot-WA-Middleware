import azure.functions as func
import json
import logging
import os
import asyncio
from typing import Dict, Any, Optional
from .services.whatsapp_service import WhatsAppService
from .services.bot_service import BotService
from .services.message_transformer import MessageTransformer
from .utils.auth import verify_webhook_signature

app = func.FunctionApp()

# Initialize services
whatsapp_service = WhatsAppService()
bot_service = BotService()
message_transformer = MessageTransformer()

@app.route(route="webhook", auth_level=func.AuthLevel.ANONYMOUS, methods=["GET", "POST"])
async def webhook(req: func.HttpRequest) -> func.HttpResponse:
    """
    Main webhook endpoint for WhatsApp Business API
    Handles both verification (GET) and message processing (POST)
    """
    try:
        if req.method == "GET":
            return handle_verification(req)
        elif req.method == "POST":
            return await handle_webhook_post(req)
    except Exception as e:
        logging.error(f"Webhook error: {str(e)}")
        return func.HttpResponse("Error processing request", status_code=500)

def handle_verification(req: func.HttpRequest) -> func.HttpResponse:
    """Handle WhatsApp webhook verification"""
    verify_token = os.getenv("WHATSAPP_VERIFY_TOKEN")
    mode = req.params.get("hub.mode")
    token = req.params.get("hub.verify_token")
    challenge = req.params.get("hub.challenge")
    
    if mode == "subscribe" and token == verify_token:
        logging.info("Webhook verified successfully")
        return func.HttpResponse(challenge, status_code=200)
    else:
        logging.warning("Webhook verification failed")
        return func.HttpResponse("Verification failed", status_code=403)

async def handle_webhook_post(req: func.HttpRequest) -> func.HttpResponse:
    """Handle incoming WhatsApp messages"""
    try:
        # Verify webhook signature (optional but recommended)
        # if not verify_webhook_signature(req):
        #     return func.HttpResponse("Unauthorized", status_code=401)
        
        body = req.get_json()
        logging.info(f"Received webhook: {json.dumps(body, indent=2)}")
        
        # Process WhatsApp webhook
        if body.get("object") == "whatsapp_business_account":
            await process_whatsapp_messages(body)
        
        return func.HttpResponse("OK", status_code=200)
    
    except Exception as e:
        logging.error(f"Error processing webhook: {str(e)}")
        return func.HttpResponse("Error", status_code=500)

async def process_whatsapp_messages(webhook_data: Dict[str, Any]):
    """Process incoming WhatsApp messages and forward to bot"""
    try:
        entries = webhook_data.get("entry", [])
        
        for entry in entries:
            changes = entry.get("changes", [])
            
            for change in changes:
                if change.get("field") == "messages":
                    value = change.get("value", {})
                    messages = value.get("messages", [])
                    
                    for message in messages:
                        await handle_single_message(message, value)
                        
    except Exception as e:
        logging.error(f"Error processing WhatsApp messages: {str(e)}")

async def handle_single_message(message: Dict[str, Any], context: Dict[str, Any]):
    """Handle a single WhatsApp message"""
    try:
        # Extract message details
        from_number = message.get("from")
        message_type = message.get("type")
        
        # Transform WhatsApp message to Bot Framework format
        bot_message = message_transformer.whatsapp_to_bot(message, context)
        
        # Send to bot via Direct Line
        conversation_id = await get_or_create_conversation(from_number)
        bot_response = await bot_service.send_message(conversation_id, bot_message)
        
        # Get bot response and send back to WhatsApp
        if bot_response:
            await poll_and_forward_bot_responses(conversation_id, from_number)
            
    except Exception as e:
        logging.error(f"Error handling single message: {str(e)}")

async def get_or_create_conversation(user_id: str) -> str:
    """Get existing conversation or create new one for user"""
    # In production, you might want to store conversation mappings in a database
    # For simplicity, we'll create a new conversation each time
    conversation = await bot_service.start_conversation()
    return conversation.get("conversationId")

async def poll_and_forward_bot_responses(conversation_id: str, whatsapp_user: str):
    """Poll for bot responses and forward to WhatsApp"""
    try:
        # Wait a moment for bot to process
        await asyncio.sleep(1)
        
        # Get activities from bot
        activities = await bot_service.get_activities(conversation_id)
        
        for activity in activities:
            if activity.get("from", {}).get("id") != "user":  # Bot response
                # Transform bot message to WhatsApp format
                whatsapp_message = message_transformer.bot_to_whatsapp(activity)
                
                # Send to WhatsApp
                await whatsapp_service.send_message(whatsapp_user, whatsapp_message)
                
    except Exception as e:
        logging.error(f"Error polling bot responses: {str(e)}")

@app.timer_trigger(schedule="0 */5 * * * *", arg_name="myTimer", run_on_startup=False)
async def keep_alive(myTimer: func.TimerRequest) -> None:
    """Keep the function warm and handle any pending operations"""
    if myTimer.past_due:
        logging.info('The timer is past due!')
    
    logging.info('Keep alive function executed.')

# services/whatsapp_service.py
import aiohttp
import json
import logging
import os
from typing import Dict, Any, Optional

class WhatsAppService:
    def __init__(self):
        self.access_token = os.getenv("WHATSAPP_ACCESS_TOKEN")
        self.phone_number_id = os.getenv("WHATSAPP_PHONE_NUMBER_ID")
        self.base_url = f"https://graph.facebook.com/v18.0/{self.phone_number_id}"
        
    async def send_message(self, to: str, message: Dict[str, Any]) -> bool:
        """Send message to WhatsApp user"""
        try:
            url = f"{self.base_url}/messages"
            headers = {
                "Authorization": f"Bearer {self.access_token}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "messaging_product": "whatsapp",
                "to": to,
                **message
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(url, headers=headers, json=payload) as response:
                    if response.status == 200:
                        logging.info(f"Message sent successfully to {to}")
                        return True
                    else:
                        error_text = await response.text()
                        logging.error(f"Failed to send message: {error_text}")
                        return False
                        
        except Exception as e:
            logging.error(f"Error sending WhatsApp message: {str(e)}")
            return False
    
    async def send_text_message(self, to: str, text: str) -> bool:
        """Send text message to WhatsApp user"""
        message = {
            "type": "text",
            "text": {"body": text}
        }
        return await self.send_message(to, message)
    
    async def send_template_message(self, to: str, template_name: str, language_code: str = "en") -> bool:
        """Send template message to WhatsApp user"""
        message = {
            "type": "template",
            "template": {
                "name": template_name,
                "language": {"code": language_code}
            }
        }
        return await self.send_message(to, message)
    
    async def mark_message_as_read(self, message_id: str) -> bool:
        """Mark message as read"""
        try:
            url = f"{self.base_url}/messages"
            headers = {
                "Authorization": f"Bearer {self.access_token}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "messaging_product": "whatsapp",
                "status": "read",
                "message_id": message_id
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(url, headers=headers, json=payload) as response:
                    return response.status == 200
                    
        except Exception as e:
            logging.error(f"Error marking message as read: {str(e)}")
            return False