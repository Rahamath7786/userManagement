# import json
# from channels.db import database_sync_to_async

# # Helper to send JSON response back to the specific user who asked
# async def SendSuccess(consumer, data):
#     await consumer.send(text_data=json.dumps({
#         "status": "success",
#         "data": data
#     }))

# # Helper to send Error
# async def SendError(consumer, message, statusCode=400):
#     await consumer.send(text_data=json.dumps({
#         "status": "error",
#         "error": message,
#         "statusCode": statusCode
#     }))

# # Helper for Real-time Broadcasting
# # This sends data to ALL users connected to a specific group (e.g., "tenant_updates")
# async def BroadcastUpdate(consumer, groupName, eventType, data):
#     await consumer.channel_layer.group_send(
#         groupName,
#         {
#             "type": "broadcast_message", # This matches the method in Consumer
#             "message": {
#                 "event": eventType,
#                 "data": data
#             }
#         }
#     )



# import json
# from channels.db import database_sync_to_async

# # 1. Send Success Response to the specific user who asked
# async def SendSuccess(consumer, data):
#     await consumer.send(text_data=json.dumps({
#         "status": "success",
#         "data": data
#     }))

# # 2. Send Error Response to the specific user
# async def SendError(consumer, message, statusCode=400):
#     await consumer.send(text_data=json.dumps({
#         "status": "error",
#         "error": message,
#         "statusCode": statusCode
#     }))

# # 3. BROADCAST UPDATE (The Real-time Magic)
# # This sends data to ALL users connected to a specific group (e.g., "user_events").
# # This ensures that if Admin A is watching the list, and Admin B updates a user, 
# # Admin A sees the change instantly.
# async def BroadcastUpdate(consumer, groupName, eventType, data):
#     await consumer.channel_layer.group_send(
#         groupName,
#         {
#             "type": "broadcast_message", 
#             "message": {
#                 "event": eventType, # e.g., "user_updated", "tenant_created"
#                 "data": data
#             }
#         }
#     )



# UtilityFunction/utils.py

import json
from channels.db import database_sync_to_async

import json

async def SendSuccess(consumer, data, action=None):
    payload = {"status": "success", "data": data}
    if action:
        payload["action"] = action # Maps response to the frontend request
    await consumer.send(text_data=json.dumps(payload))

# async def SendError(consumer, message, statusCode=400):
#     await consumer.send(text_data=json.dumps({
#         "status": "error",
#         "error": message,
#         "statusCode": statusCode
#     }))

async def SendError(consumer, message, code=400, action=None):
    await consumer.send(text_data=json.dumps({
        "status": "error",
        "error": message,
        "code": code,
        "action": action   # 🔥 MUST
    }))

async def BroadcastUpdate(consumer, group, event, data):
    await consumer.channel_layer.group_send(
        group,
        {
            "type": "broadcast_message",   # 🔥 MUST MATCH METHOD NAME
            "message": {
                "status": "success",
                "data": {
                    "event": event,
                    "data": data
                }
            }
        }
    )

    










# import json
# from channels.db import database_sync_to_async

# # 1. Existing Helpers
# async def SendSuccess(consumer, data):
#     await consumer.send(text_data=json.dumps({
#         "status": "success",
#         "data": data
#     }))

# async def SendError(consumer, message, statusCode=400):
#     await consumer.send(text_data=json.dumps({
#         "status": "error",
#         "error": message,
#         "statusCode": statusCode
#     }))

# # 2. The Professional Broadcast Helper
# # Use this when data CHANGES (Create/Update)
# async def BroadcastUpdate(groupName, eventType, data):
#     from asgiref.sync import async_to_sync
#     # Access channel_layer globally if needed, or pass it in
#     # We will rely on consumer.channel_layer in handlers
#     pass 

# # 3. NEW: Subscription Handler
# # This function wraps the logic: "Join Group" -> "Get Data" -> "Send Data"
# async def SubscribeAndSend(consumer, groupName, data_fetcher_function):
#     # A. Join the group
#     await consumer.channel_layer.group_add(groupName, consumer.channel_name)
    
#     # B. Fetch the initial data using the provided function
#     # This allows us to fetch different data (Tenants vs Users) with one helper
#     initial_data = await data_fetcher_function()
    
#     # C. Send the data back to the user
#     await SendSuccess(consumer, {
#         "message": f"Subscribed to {groupName}",
#         "data": initial_data
#     })

# # 4. NEW: Unsubscribe Handler
# async def Unsubscribe(consumer, groupName):
#     await consumer.channel_layer.group_discard(groupName, consumer.channel_name)
#     await SendSuccess(consumer, {"message": f"Unsubscribed from {groupName}"})



