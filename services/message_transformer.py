import logging
from typing import Dict, Any

class MessageTransformer:
    """Transform messages between WhatsApp and Bot Framework formats"""
    
    def whatsapp_to_bot(self, whatsapp_message: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Transform WhatsApp message to Bot Framework format"""
        try:
            message_type = whatsapp_message.get("type")
            from_number = whatsapp_message.get("from")
            
            # Base bot message structure
            bot_message = {
                "type": "message",
                "from": {"id": from_number, "name": from_number},
                "channelId": "whatsapp",
                "channelData": {
                    "whatsapp": whatsapp_message,
                    "context": context
                }
            }
            
            # Transform based on message type
            if message_type == "text":
                bot_message["text"] = whatsapp_message.get("text", {}).get("body", "")
                
            elif message_type == "image":
                image = whatsapp_message.get("image", {})
                bot_message["attachments"] = [{
                    "contentType": "image/jpeg",
                    "contentUrl": image.get("id"),  # You'll need to download this using Media API
                    "name": "image.jpg"
                }]
                bot_message["text"] = image.get("caption", "")
                
            elif message_type == "document":
                document = whatsapp_message.get("document", {})
                bot_message["attachments"] = [{
                    "contentType": "application/octet-stream",
                    "contentUrl": document.get("id"),
                    "name": document.get("filename", "document")
                }]
                bot_message["text"] = document.get("caption", "")
                
            elif message_type == "audio":
                audio = whatsapp_message.get("audio", {})
                bot_message["attachments"] = [{
                    "contentType": "audio/ogg",
                    "contentUrl": audio.get("id"),
                    "name": "audio.ogg"
                }]
                
            elif message_type == "location":
                location = whatsapp_message.get("location", {})
                bot_message["entities"] = [{
                    "type": "GeoCoordinates",
                    "latitude": location.get("latitude"),
                    "longitude": location.get("longitude"),
                    "name": location.get("name", ""),
                    "address": location.get("address", "")
                }]
                bot_message["text"] = f"Location: {location.get('name', 'Unknown')}"
                
            elif message_type == "contacts":
                contacts = whatsapp_message.get("contacts", [])
                bot_message["text"] = f"Contact shared: {contacts[0].get('name', {}).get('formatted_name', 'Unknown') if contacts else 'Unknown'}"
                bot_message["channelData"]["contacts"] = contacts
                
            else:
                bot_message["text"] = f"Unsupported message type: {message_type}"
            
            logging.info(f"Transformed WhatsApp message to bot format: {message_type}")
            return bot_message
            
        except Exception as e:
            logging.error(f"Error transforming WhatsApp to bot message: {str(e)}")
            return {"text": "Error processing message", "type": "message"}
    
    def bot_to_whatsapp(self, bot_activity: Dict[str, Any]) -> Dict[str, Any]:
        """Transform Bot Framework activity to WhatsApp message format"""
        try:
            activity_type = bot_activity.get("type")
            
            if activity_type != "message":
                return {"type": "text", "text": {"body": "Unsupported activity type"}}
            
            text = bot_activity.get("text", "")
            attachments = bot_activity.get("attachments", [])
            
            # If there are attachments, handle them
            if attachments:
                attachment = attachments[0]  # Handle first attachment
                content_type = attachment.get("contentType", "")
                
                if content_type.startswith("image/"):
                    return {
                        "type": "image",
                        "image": {
                            "link": attachment.get("contentUrl"),
                            "caption": text
                        }
                    }
                elif content_type.startswith("audio/"):
                    return {
                        "type": "audio",
                        "audio": {
                            "link": attachment.get("contentUrl")
                        }
                    }
                elif content_type == "application/vnd.microsoft.card.adaptive":
                    # Convert adaptive card to text (simplified)
                    return {
                        "type": "text",
                        "text": {"body": self._adaptive_card_to_text(attachment.get("content", {}))}
                    }
            
            # Handle suggested actions as quick reply buttons
            suggested_actions = bot_activity.get("suggestedActions", {})
            actions = suggested_actions.get("actions", [])
            
            if actions and len(actions) <= 3:  # WhatsApp supports up to 3 quick reply buttons
                return {
                    "type": "interactive",
                    "interactive": {
                        "type": "button",
                        "body": {"text": text},
                        "action": {
                            "buttons": [
                                {
                                    "type": "reply",
                                    "reply": {
                                        "id": str(i),
                                        "title": action.get("title", "")[:20]  # Max 20 chars
                                    }
                                }
                                for i, action in enumerate(actions)
                            ]
                        }
                    }
                }
            
            # Default to text message
            return {
                "type": "text",
                "text": {"body": text or "Empty message"}
            }
            
        except Exception as e:
            logging.error(f"Error transforming bot to WhatsApp message: {str(e)}")
            return {"type": "text", "text": {"body": "Error processing bot response"}}
    
    def _adaptive_card_to_text(self, card_content: Dict[str, Any]) -> str:
        """Convert adaptive card to plain text (simplified)"""
        try:
            body = card_content.get("body", [])
            text_parts = []
            
            for element in body:
                if element.get("type") == "TextBlock":
                    text_parts.append(element.get("text", ""))
                elif element.get("type") == "FactSet":
                    facts = element.get("facts", [])
                    for fact in facts:
                        text_parts.append(f"{fact.get('title', '')}: {fact.get('value', '')}")
            
            return "\n".join(text_parts) or "Card content"
            
        except Exception as e:
            logging.error(f"Error converting adaptive card to text: {str(e)}")
            return "Card content"