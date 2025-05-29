from dataclasses import dataclass
from typing import Dict, Any, Optional, List
from datetime import datetime

@dataclass
class WhatsAppMessage:
    """WhatsApp message model"""
    id: str
    from_number: str
    timestamp: str
    type: str
    content: Dict[str, Any]
    context: Optional[Dict[str, Any]] = None

@dataclass
class BotActivity:
    """Bot Framework activity model"""
    type: str
    id: str
    timestamp: datetime
    from_user: Dict[str, str]
    text: Optional[str] = None
    attachments: Optional[List[Dict[str, Any]]] = None
    channel_data: Optional[Dict[str, Any]] = None

@dataclass
class ConversationMapping:
    """Conversation mapping between WhatsApp user and bot conversation"""
    whatsapp_user: str
    conversation_id: str
    created_at: datetime
    last_activity: datetime
    watermark: Optional[str] = None
