# Stratosphere

A study companion for students, built for the Presidential AI Challenge.

## Features

- **Study help:** homework helper, concept explainer, AI chat mentor
- **Planning:** study planner, career roadmap, calendar, daily goals, Pomodoro timer
- **Practice:** flashcards, quiz generator, vocabulary builder
- **Organization:** quick notes, resource library, study groups, progress tracking

## Project layout

| File | What it is |
| --- | --- |
| `Presidential-AI-Challenge.html` | Web interface |
| `ai test.py` | Flask API using Google Gemini (`gemini-2.0-flash`) |

The web page and the API are not connected yet. The API stores data in memory, so it resets on restart.

## Running it

Open `Presidential-AI-Challenge.html` in a browser for the interface.

To run the API (port 5001), use your own [Gemini API key](https://aistudio.google.com/apikey):

```bash
pip install flask flask-cors google-genai
export GEMINI_API_KEY=your-key
python "ai test.py"
```

Never commit your key. The server runs in debug mode on all network interfaces, so use it only on a network you trust.
