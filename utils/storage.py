import json
import logging
import os
from typing import Dict, Any, Optional
import aiofiles

class SimpleStorage:
    """Simple file-based storage for conversation mapping"""
    
    def __init__(self, storage_path: str = "/tmp/conversations.json"):
        self.storage_path = storage_path
    
    async def get_conversation(self, whatsapp_user: str) -> Optional[str]:
        """Get conversation ID for WhatsApp user"""
        try:
            conversations = await self._load_conversations()
            return conversations.get(whatsapp_user)
        except Exception as e:
            logging.error(f"Error getting conversation: {str(e)}")
            return None
    
    async def save_conversation(self, whatsapp_user: str, conversation_id: str):
        """Save conversation ID for WhatsApp user"""
        try:
            conversations = await self._load_conversations()
            conversations[whatsapp_user] = conversation_id
            await self._save_conversations(conversations)
        except Exception as e:
            logging.error(f"Error saving conversation: {str(e)}")
    
    async def _load_conversations(self) -> Dict[str, str]:
        """Load conversations from storage"""
        try:
            if os.path.exists(self.storage_path):
                async with aiofiles.open(self.storage_path, 'r') as f:
                    content = await f.read()
                    return json.loads(content)
            return {}
        except Exception as e:
            logging.error(f"Error loading conversations: {str(e)}")
            return {}
    
    async def _save_conversations(self, conversations: Dict[str, str]):
        """Save conversations to storage"""
        try:
            async with aiofiles.open(self.storage_path, 'w') as f:
                await f.write(json.dumps(conversations, indent=2))
        except Exception as e:
            logging.error(f"Error saving conversations: {str(e)}")