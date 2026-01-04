from google import genai

# The client gets the API key from the environment variable `GEMINI_API_KEY`.
client = genai.Client(api_key='')

response = client.models.generate_content(
    model="gemini-2.5-flash", contents=input("What would you like to ask Gemini? ")
)
print(response.text)