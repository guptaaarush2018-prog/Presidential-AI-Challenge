from google import genai
from google.genai import types

client = genai.Client(api_key='')
my_file = client.files.upload(file="resources/api-test.png")
chat = client.chats.create(model="gemini-2.5-flash")

while True:
    content = [my_file, input()]
    response = chat.send_message_stream(content)
    config=types.GenerateContentConfig(
        system_instruction="You are a tutor that is aiming to help a student in the general range of 6-12th grade. Try to be helpful and nice while not also being completely assertive so that the student can get proper tutoring and feedback. Talk the topic through with them step-by-step to make sure they understand everything, and answer any clarifying questions. Analyze the images they give and help them with the problems on the image and any questions they have about the contents of the image."),
    for chunk in response:
        print(chunk.text, end="")

for message in chat.get_history():
    print(f'role - {message.role}', end=": ")
    print(message.parts[0].text)