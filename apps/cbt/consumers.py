import json
from channels.generic.websocket import AsyncWebsocketConsumer
import re
from asgiref.sync import sync_to_async
from urllib.parse import parse_qs
from google import genai
from django.conf import settings
from apps.ai.models import *
from apps.ai.utils import send_chat_message
# from google.api_core.exceptions import GoogleAPIError, InvalidArgument, ResourceExhausted



client = genai.Client(api_key=settings.GEMINI_SECRET_KEY)
aichat = client.chats.create(model='gemini-2.5-flash')


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        query_string = parse_qs(self.scope['query_string'].decode())
        chat_id = query_string.get('chat_id',[None])[0]
        self.room_name = self.scope["url_route"]["kwargs"]["room_name"]
        self.room_group_name = f"chat_{self.room_name}"
        user = None

        # Join room group
        await self.channel_layer.group_add(
            self.room_group_name, self.channel_name
        )

        # self.scope['chat_id'] = chat_id

        await self.accept()

        

            # Receive message from WebSocket

    async def receive(self, text_data):
        self.room_name = self.scope["url_route"]["kwargs"]["room_name"]
        text_data_json = json.loads(text_data)
        print(text_data_json)
        chat_id = text_data_json["chat_id"]
        message = text_data_json["message"]
        
        user = None


        # Send message to room group
        await self.channel_layer.group_send(
            self.room_group_name, {"type": "chat_message",
                                    'chat_id': chat_id,
                                    'message': message,

                                    }
        )

    # Receive message from room group

    async def chat_message(self, event):
        message = event["message"]
        chat_id = event["chat_id"]
        user = None
        print(chat_id)
        print(message)

        conversation = await sync_to_async(Chat.objects.get)(id=chat_id)
        chat_instance = await sync_to_async(ChatInstance.objects.create)(chat=conversation)

        chat = await sync_to_async(Message.objects.create)(
            role='user',
            content=message,
            chat_instance=chat_instance
        )

        # await self.send(text_data=json.dumps({"message": message, 'type': 'chat_message', 'sender': 'user'}))
        try:
            response = send_chat_message(f'{chat.content}',conversation.id)
            print(response["choices"])

            await self.create_chat_answer(chat_instance=chat_instance, response_text=response["choices"][0]["message"]["reasoning_content"],)
            # Send message to WebSocket

            await self.send(text_data=json.dumps({"message": response["choices"][0]["message"]["reasoning_content"],
                                                'type': 'chat_message',
                                                'status': 'success',
                                                'sender': 'ai'}))
        
        except Exception as e:
            # Log error
            print("Gemini API error:", str(e))

            await self.send(text_data=json.dumps({"message": "⚠️ Sorry, I couldn't process that request. Please try again.",
                                                'status': 'error',
                                                'sender': 'ai'}))


    async def disconnect(self, close_code):
        # Leave room group
        await self.channel_layer.group_discard(self.room_group_name, self.channel_name)

    # @sync_to_async
    # def get_chat_log(self, id, user):
    #     try:
    #         chats = Chat.objects.get(user=user, id=id)
    #         messages = []

    #         for message in Message.objects.filter(chat_instance__chat=chats):
            
    #             messages.append({'message': message.content,
    #                             'sender': message.role, 'type': 'chat_message'})
    #         return messages
    #     except Chat.DoesNotExist:
    #         return []
        
    #     except AttributeError:
    #         return []

    @sync_to_async
    def create_chat_answer(self, response_text, chat_instance):
        cleaned_json = re.sub(r"```(?:json)?", "", str(response_text)).strip()
        Message.objects.create(
            role='ai', content=cleaned_json, chat_instance=chat_instance)
