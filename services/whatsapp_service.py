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