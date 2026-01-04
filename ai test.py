from google import genai
from google.genai import types

client = genai.Client(api_key='')
chat = client.chats.create(model="gemini-2.5-flash")

while True:
    response = chat.send_message_stream(input())
    config=types.GenerateContentConfig(
        system_instruction="You are a tutor that is aiming to help a student in the general range of 6-12th grade. Try to be helpful and nice while not also being completely assertive so that the student can get proper tutoring and feedback. Talk the topic through with them step-by-step to make sure they understand everything, and answer any clarifying questions."),
    for chunk in response:
        print(chunk.text, end="")

for message in chat.get_history():
    print(f'role - {message.role}', end=": ")
    print(message.parts[0].text)