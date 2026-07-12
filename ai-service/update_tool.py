from pymongo import MongoClient

c = MongoClient('mongodb://localhost:27017')
db = c.personal_assistant

result = db.webhook_tools.update_one(
    {'name': 'Auto_Post_Instagram_Reels'},
    {'$set': {
        'webhook_url': 'https://desktop-sr23hem.tail91b4c9.ts.net/webhook/29d27853-45ca-4c74-a7a6-d66e2addeec0',
        'http_method': 'GET'
    }}
)
print('Updated:', result.modified_count, 'document(s)')

tool = db.webhook_tools.find_one({'name': 'Auto_Post_Instagram_Reels'})
print('URL:', tool.get('webhook_url'))
print('Method:', tool.get('http_method'))
