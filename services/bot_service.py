import aiohttp
import json
import logging
import os
from typing import Dict, Any, Optional, List

class BotService:
    def __init__(self):
        self.direct_line_secret = os.getenv("BOT_DIRECT_LINE_SECRET")
        self.direct_line_endpoint = os.getenv("BOT_DIRECT_LINE_ENDPOINT", "https://directline.botframework.com/v3/directline")
        self.conversations = {}  # In production, use proper storage
        
    async def start_conversation(self) -> Dict[str, Any]:
        """Start a new conversation with the bot"""
        try:
            url = f"{self.direct_line_endpoint}/conversations"
            headers = {
                "Authorization": f"Bearer {self.direct_line_secret}",
                "Content-Type": "application/json"
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(url, headers=headers) as response:
                    if response.status == 200:
                        conversation = await response.json()
                        logging.info(f"Started conversation: {conversation.get('conversationId')}")
                        return conversation
                    else:
                        error_text = await response.text()
                        logging.error(f"Failed to start conversation: {error_text}")
                        return {}
                        
        except Exception as e:
            logging.error(f"Error starting conversation: {str(e)}")
            return {}
    
    async def send_message(self, conversation_id: str, message: Dict[str, Any]) -> bool:
        """Send message to bot via Direct Line"""
        try:
            url = f"{self.direct_line_endpoint}/conversations/{conversation_id}/activities"
            headers = {
                "Authorization": f"Bearer {self.direct_line_secret}",
                "Content-Type": "application/json"
            }
            
            activity = {
                "type": "message",
                "from": {"id": "user"},
                "text": message.get("text", ""),
                **message
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(url, headers=headers, json=activity) as response:
                    if response.status == 200:
                        logging.info(f"Message sent to bot in conversation {conversation_id}")
                        return True
                    else:
                        error_text = await response.text()
                        logging.error(f"Failed to send message to bot: {error_text}")
                        return False
                        
        except Exception as e:
            logging.error(f"Error sending message to bot: {str(e)}")
            return False
    
    async def get_activities(self, conversation_id: str, watermark: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get activities from bot conversation"""
        try:
            url = f"{self.direct_line_endpoint}/conversations/{conversation_id}/activities"
            if watermark:
                url += f"?watermark={watermark}"
                
            headers = {
                "Authorization": f"Bearer {self.direct_line_secret}",
                "Content-Type": "application/json"
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers) as response:
                    if response.status == 200:
                        data = await response.json()
                        activities = data.get("activities", [])
                        logging.info(f"Retrieved {len(activities)} activities from conversation {conversation_id}")
                        return activities
                    else:
                        error_text = await response.text()
                        logging.error(f"Failed to get activities: {error_text}")
                        return []
                        
        except Exception as e:
            logging.error(f"Error getting activities: {str(e)}")
            return []