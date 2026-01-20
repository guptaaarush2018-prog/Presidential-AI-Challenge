"""
Stratosphere - Educational Platform Backend
A Flask-based backend for the Stratosphere educational website
"""

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from google import genai
from google.genai import types
import json
import os
import uuid
from datetime import datetime
import base64

# Initialize Flask app
app = Flask(__name__, static_folder='templates', template_folder='templates')
CORS(app)  # Enable CORS for frontend communication

# Initialize Gemini AI client
GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY', '')
client = genai.Client(api_key=GEMINI_API_KEY)

# In-memory storage (replace with database in production)
user_data = {
    'flashcards': [],
    'notes': [],
    'goals': [],
    'vocabulary': [],
    'calendar_events': [],
    'study_groups': [],
    'chat_history': [],
    'progress': {
        'study_hours': 0,
        'topics_mastered': 0,
        'streak_days': 0,
        'quizzes_completed': 0
    }
}

# System prompts for different AI features
SYSTEM_PROMPTS = {
    'homework_helper': """You are an expert homework helper for students in grades 6-12.
    Your role is to:
    - Help students understand problems step-by-step
    - Guide them to solutions without just giving answers
    - Explain concepts clearly and thoroughly
    - Be encouraging and patient
    - Ask clarifying questions when needed
    - Provide examples when helpful
    Format your responses with clear sections and use markdown for better readability.""",

    'career_roadmap': """You are a career guidance counselor specializing in helping students explore career paths.
    Your role is to:
    - Provide detailed career roadmaps based on interests and skills
    - Explain education requirements for different careers
    - Suggest relevant courses and certifications
    - Discuss job market trends and salary expectations
    - Offer practical advice for career preparation
    - Recommend extracurricular activities that build relevant skills
    Format your response with clear sections: Overview, Education Path, Skills Needed, Timeline, and Next Steps.""",

    'concept_explainer': """You are an expert educator who explains complex concepts simply.
    Your role is to:
    - Break down complex topics into understandable parts
    - Use analogies and real-world examples
    - Adapt explanations to the student's grade level
    - Provide visual descriptions when helpful
    - Connect concepts to things students already know
    - Offer multiple explanations if the first one isn't clear
    Start with a simple overview, then dive deeper into details.""",

    'study_planner': """You are a study planning expert who helps students organize their learning.
    Your role is to:
    - Create personalized study schedules
    - Suggest effective study techniques
    - Help prioritize topics based on difficulty and deadlines
    - Recommend break times and study intervals (Pomodoro, etc.)
    - Account for different learning styles
    - Provide motivation and realistic expectations
    Format your response as a structured study plan with specific time blocks and activities.""",

    'chat_mentor': """You are a friendly AI study mentor for students in grades 6-12.
    Your role is to:
    - Answer any academic questions across all subjects
    - Provide encouragement and motivation
    - Help with study strategies and time management
    - Discuss academic and personal challenges
    - Be supportive and understanding
    - Adapt your communication style to the student
    Keep responses conversational but informative.""",

    'quiz_generator': """You are a quiz generator for educational purposes.
    Your role is to:
    - Create multiple choice questions on the given topic
    - Ensure questions test understanding, not just memorization
    - Provide 4 options for each question with one correct answer
    - Make incorrect options plausible but clearly wrong
    - Vary difficulty levels
    Return your response as a JSON array with this exact format:
    [{"question": "...", "options": ["A", "B", "C", "D"], "correct": 0, "explanation": "..."}]
    where "correct" is the index (0-3) of the correct answer.""",

    'flashcard_generator': """You are a flashcard creator for studying.
    Your role is to:
    - Create effective flashcards for the given topic
    - Keep front side concise (question or term)
    - Make back side clear and complete (answer or definition)
    - Focus on key concepts and important details
    Return your response as a JSON array with this exact format:
    [{"front": "...", "back": "...", "category": "..."}]"""
}

# Store active chat sessions
chat_sessions = {}


def get_or_create_chat(session_id, feature='chat_mentor'):
    """Get existing chat session or create a new one"""
    if session_id not in chat_sessions:
        chat_sessions[session_id] = {
            'chat': client.chats.create(
                model="gemini-2.0-flash",
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPTS.get(feature, SYSTEM_PROMPTS['chat_mentor'])
                )
            ),
            'feature': feature,
            'created_at': datetime.now().isoformat()
        }
    return chat_sessions[session_id]['chat']


# ==================== STATIC FILE SERVING ====================

@app.route('/')
def serve_index():
    """Serve the main HTML file"""
    return send_from_directory('templates', 'Presidential-AI-Challenge.html')


@app.route('/<path:filename>')
def serve_static(filename):
    """Serve static files"""
    return send_from_directory('templates', filename)


# ==================== AI FEATURE ENDPOINTS ====================

@app.route('/api/homework-helper', methods=['POST'])
def homework_helper():
    """Handle homework help requests"""
    try:
        data = request.json
        question = data.get('question', '')
        subject = data.get('subject', 'general')
        grade_level = data.get('grade_level', 'high school')
        image_data = data.get('image', None)
        session_id = data.get('session_id', str(uuid.uuid4()))

        # Build the prompt
        prompt = f"Subject: {subject}\nGrade Level: {grade_level}\n\nStudent's Question: {question}"

        # Handle image if provided
        content = [prompt]
        if image_data:
            # Decode base64 image
            image_bytes = base64.b64decode(image_data.split(',')[1] if ',' in image_data else image_data)
            # Save temporarily and upload
            temp_path = f"/tmp/homework_{session_id}.png"
            with open(temp_path, 'wb') as f:
                f.write(image_bytes)
            uploaded_file = client.files.upload(file=temp_path)
            content = [uploaded_file, prompt]
            os.remove(temp_path)

        # Get or create chat session
        chat = get_or_create_chat(f"homework_{session_id}", 'homework_helper')

        # Send message and get response
        response = chat.send_message(content)

        return jsonify({
            'success': True,
            'response': response.text,
            'session_id': session_id
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/career-roadmap', methods=['POST'])
def career_roadmap():
    """Generate career roadmap based on interests and skills"""
    try:
        data = request.json
        interests = data.get('interests', [])
        skills = data.get('skills', [])
        grade_level = data.get('grade_level', '10th')
        career_interest = data.get('career_interest', '')

        prompt = f"""Create a detailed career roadmap for a {grade_level} grade student.

Interests: {', '.join(interests) if interests else 'Not specified'}
Current Skills: {', '.join(skills) if skills else 'Not specified'}
Career Interest: {career_interest if career_interest else 'Exploring options'}

Please provide:
1. Recommended career paths that match these interests/skills
2. Education roadmap (high school → college → career)
3. Skills to develop now
4. Extracurricular activities to pursue
5. Timeline with milestones
6. Resources for learning more"""

        chat = get_or_create_chat('career_roadmap', 'career_roadmap')
        response = chat.send_message(prompt)

        return jsonify({
            'success': True,
            'response': response.text
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/concept-explainer', methods=['POST'])
def concept_explainer():
    """Explain concepts at appropriate grade level"""
    try:
        data = request.json
        concept = data.get('concept', '')
        subject = data.get('subject', 'general')
        grade_level = data.get('grade_level', 'high school')
        detail_level = data.get('detail_level', 'medium')

        prompt = f"""Explain the following concept:

Topic: {concept}
Subject: {subject}
Student Grade Level: {grade_level}
Detail Level Requested: {detail_level}

Please provide:
1. Simple overview (2-3 sentences)
2. Detailed explanation with examples
3. Real-world applications
4. Common misconceptions to avoid
5. Related concepts to explore"""

        chat = get_or_create_chat('concept_explainer', 'concept_explainer')
        response = chat.send_message(prompt)

        return jsonify({
            'success': True,
            'response': response.text
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/study-planner', methods=['POST'])
def study_planner():
    """Create personalized study plans"""
    try:
        data = request.json
        subjects = data.get('subjects', [])
        available_hours = data.get('available_hours', 2)
        exam_dates = data.get('exam_dates', {})
        learning_style = data.get('learning_style', 'visual')
        goals = data.get('goals', '')

        prompt = f"""Create a personalized study plan:

Subjects to Study: {', '.join(subjects) if subjects else 'General review'}
Available Study Hours per Day: {available_hours}
Upcoming Exams: {json.dumps(exam_dates) if exam_dates else 'None specified'}
Learning Style: {learning_style}
Study Goals: {goals if goals else 'Improve overall understanding'}

Please provide:
1. Daily study schedule with time blocks
2. Subject prioritization based on exams
3. Recommended study techniques for each subject
4. Break schedule (using Pomodoro or similar)
5. Weekly review plan
6. Tips for staying motivated"""

        chat = get_or_create_chat('study_planner', 'study_planner')
        response = chat.send_message(prompt)

        return jsonify({
            'success': True,
            'response': response.text
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/chat-mentor', methods=['POST'])
def chat_mentor():
    """AI chat mentor for general academic support"""
    try:
        data = request.json
        message = data.get('message', '')
        session_id = data.get('session_id', str(uuid.uuid4()))

        chat = get_or_create_chat(f"mentor_{session_id}", 'chat_mentor')
        response = chat.send_message(message)

        # Store in chat history
        user_data['chat_history'].append({
            'session_id': session_id,
            'user_message': message,
            'ai_response': response.text,
            'timestamp': datetime.now().isoformat()
        })

        return jsonify({
            'success': True,
            'response': response.text,
            'session_id': session_id
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/generate-quiz', methods=['POST'])
def generate_quiz():
    """Generate quiz questions on a topic"""
    try:
        data = request.json
        topic = data.get('topic', '')
        num_questions = data.get('num_questions', 5)
        difficulty = data.get('difficulty', 'medium')

        prompt = f"""Generate {num_questions} multiple choice quiz questions about: {topic}
Difficulty level: {difficulty}

Return ONLY a valid JSON array with this exact format (no other text):
[
  {{
    "question": "What is...?",
    "options": ["Option A", "Option B", "Option C", "Option D"],
    "correct": 0,
    "explanation": "The correct answer is A because..."
  }}
]"""

        chat = get_or_create_chat('quiz_generator', 'quiz_generator')
        response = chat.send_message(prompt)

        # Parse JSON from response
        response_text = response.text.strip()
        # Remove markdown code blocks if present
        if response_text.startswith('```'):
            response_text = response_text.split('```')[1]
            if response_text.startswith('json'):
                response_text = response_text[4:]

        questions = json.loads(response_text)

        return jsonify({
            'success': True,
            'questions': questions
        })

    except json.JSONDecodeError as e:
        return jsonify({
            'success': False,
            'error': 'Failed to parse quiz questions',
            'raw_response': response.text if 'response' in dir() else None
        }), 500
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/generate-flashcards', methods=['POST'])
def generate_flashcards():
    """Generate flashcards for a topic"""
    try:
        data = request.json
        topic = data.get('topic', '')
        num_cards = data.get('num_cards', 10)

        prompt = f"""Generate {num_cards} flashcards for studying: {topic}

Return ONLY a valid JSON array with this exact format (no other text):
[
  {{
    "front": "Question or term",
    "back": "Answer or definition",
    "category": "{topic}"
  }}
]"""

        chat = get_or_create_chat('flashcard_generator', 'flashcard_generator')
        response = chat.send_message(prompt)

        # Parse JSON from response
        response_text = response.text.strip()
        if response_text.startswith('```'):
            response_text = response_text.split('```')[1]
            if response_text.startswith('json'):
                response_text = response_text[4:]

        flashcards = json.loads(response_text)

        # Add IDs and timestamps
        for card in flashcards:
            card['id'] = str(uuid.uuid4())
            card['created_at'] = datetime.now().isoformat()
            card['difficulty'] = 'new'
            card['reviews'] = 0

        return jsonify({
            'success': True,
            'flashcards': flashcards
        })

    except json.JSONDecodeError:
        return jsonify({
            'success': False,
            'error': 'Failed to parse flashcards'
        }), 500
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


# ==================== RESOURCE LIBRARY ====================

@app.route('/api/resources', methods=['GET'])
def get_resources():
    """Get educational resources by category"""
    category = request.args.get('category', 'all')

    resources = {
        'math': [
            {'title': 'Khan Academy - Math', 'description': 'Free math courses from basic to advanced', 'url': 'https://www.khanacademy.org/math', 'type': 'course'},
            {'title': 'Desmos Graphing Calculator', 'description': 'Interactive graphing calculator', 'url': 'https://www.desmos.com/calculator', 'type': 'tool'},
            {'title': 'Wolfram Alpha', 'description': 'Computational knowledge engine', 'url': 'https://www.wolframalpha.com', 'type': 'tool'},
            {'title': 'Art of Problem Solving', 'description': 'Advanced math training', 'url': 'https://artofproblemsolving.com', 'type': 'course'}
        ],
        'science': [
            {'title': 'Khan Academy - Science', 'description': 'Biology, chemistry, physics courses', 'url': 'https://www.khanacademy.org/science', 'type': 'course'},
            {'title': 'PhET Simulations', 'description': 'Interactive science simulations', 'url': 'https://phet.colorado.edu', 'type': 'tool'},
            {'title': 'NASA Education', 'description': 'Space and earth science resources', 'url': 'https://www.nasa.gov/stem', 'type': 'resource'},
            {'title': 'National Geographic Education', 'description': 'Geography and nature resources', 'url': 'https://education.nationalgeographic.org', 'type': 'resource'}
        ],
        'english': [
            {'title': 'Purdue OWL', 'description': 'Writing and grammar resources', 'url': 'https://owl.purdue.edu', 'type': 'resource'},
            {'title': 'Grammarly', 'description': 'Writing assistant tool', 'url': 'https://www.grammarly.com', 'type': 'tool'},
            {'title': 'SparkNotes', 'description': 'Literature study guides', 'url': 'https://www.sparknotes.com', 'type': 'resource'},
            {'title': 'Vocabulary.com', 'description': 'Vocabulary building platform', 'url': 'https://www.vocabulary.com', 'type': 'tool'}
        ],
        'history': [
            {'title': 'Crash Course History', 'description': 'Engaging history video series', 'url': 'https://www.youtube.com/crashcourse', 'type': 'video'},
            {'title': 'History.com', 'description': 'Historical articles and videos', 'url': 'https://www.history.com', 'type': 'resource'},
            {'title': 'Khan Academy - History', 'description': 'World and US history courses', 'url': 'https://www.khanacademy.org/humanities/history', 'type': 'course'},
            {'title': 'Library of Congress', 'description': 'Primary source documents', 'url': 'https://www.loc.gov/education', 'type': 'resource'}
        ],
        'coding': [
            {'title': 'Codecademy', 'description': 'Interactive coding courses', 'url': 'https://www.codecademy.com', 'type': 'course'},
            {'title': 'freeCodeCamp', 'description': 'Free coding bootcamp', 'url': 'https://www.freecodecamp.org', 'type': 'course'},
            {'title': 'Scratch', 'description': 'Visual programming for beginners', 'url': 'https://scratch.mit.edu', 'type': 'tool'},
            {'title': 'Replit', 'description': 'Online code editor and IDE', 'url': 'https://replit.com', 'type': 'tool'}
        ],
        'test_prep': [
            {'title': 'Khan Academy SAT Prep', 'description': 'Official SAT practice', 'url': 'https://www.khanacademy.org/sat', 'type': 'course'},
            {'title': 'College Board', 'description': 'Official SAT/AP resources', 'url': 'https://www.collegeboard.org', 'type': 'resource'},
            {'title': 'ACT Academy', 'description': 'Free ACT prep', 'url': 'https://academy.act.org', 'type': 'course'},
            {'title': 'Quizlet', 'description': 'Flashcards and study sets', 'url': 'https://quizlet.com', 'type': 'tool'}
        ]
    }

    if category == 'all':
        all_resources = []
        for cat, items in resources.items():
            for item in items:
                item['category'] = cat
                all_resources.append(item)
        return jsonify({'success': True, 'resources': all_resources})

    return jsonify({
        'success': True,
        'resources': resources.get(category, [])
    })


# ==================== USER DATA MANAGEMENT ====================

@app.route('/api/flashcards', methods=['GET', 'POST', 'DELETE'])
def manage_flashcards():
    """Manage user's flashcards"""
    if request.method == 'GET':
        return jsonify({
            'success': True,
            'flashcards': user_data['flashcards']
        })

    elif request.method == 'POST':
        data = request.json
        flashcard = {
            'id': str(uuid.uuid4()),
            'front': data.get('front', ''),
            'back': data.get('back', ''),
            'category': data.get('category', 'General'),
            'difficulty': 'new',
            'reviews': 0,
            'created_at': datetime.now().isoformat()
        }
        user_data['flashcards'].append(flashcard)
        return jsonify({
            'success': True,
            'flashcard': flashcard
        })

    elif request.method == 'DELETE':
        card_id = request.args.get('id')
        user_data['flashcards'] = [c for c in user_data['flashcards'] if c['id'] != card_id]
        return jsonify({'success': True})


@app.route('/api/notes', methods=['GET', 'POST', 'DELETE'])
def manage_notes():
    """Manage user's notes"""
    if request.method == 'GET':
        return jsonify({
            'success': True,
            'notes': user_data['notes']
        })

    elif request.method == 'POST':
        data = request.json
        note = {
            'id': str(uuid.uuid4()),
            'content': data.get('content', ''),
            'created_at': datetime.now().isoformat()
        }
        user_data['notes'].append(note)
        return jsonify({
            'success': True,
            'note': note
        })

    elif request.method == 'DELETE':
        note_id = request.args.get('id')
        user_data['notes'] = [n for n in user_data['notes'] if n['id'] != note_id]
        return jsonify({'success': True})


@app.route('/api/goals', methods=['GET', 'POST', 'PUT', 'DELETE'])
def manage_goals():
    """Manage user's daily goals"""
    if request.method == 'GET':
        return jsonify({
            'success': True,
            'goals': user_data['goals']
        })

    elif request.method == 'POST':
        data = request.json
        goal = {
            'id': str(uuid.uuid4()),
            'text': data.get('text', ''),
            'completed': False,
            'created_at': datetime.now().isoformat()
        }
        user_data['goals'].append(goal)
        return jsonify({
            'success': True,
            'goal': goal
        })

    elif request.method == 'PUT':
        data = request.json
        goal_id = data.get('id')
        for goal in user_data['goals']:
            if goal['id'] == goal_id:
                goal['completed'] = data.get('completed', goal['completed'])
                break
        return jsonify({'success': True})

    elif request.method == 'DELETE':
        goal_id = request.args.get('id')
        user_data['goals'] = [g for g in user_data['goals'] if g['id'] != goal_id]
        return jsonify({'success': True})


@app.route('/api/vocabulary', methods=['GET', 'POST', 'DELETE'])
def manage_vocabulary():
    """Manage user's vocabulary words"""
    if request.method == 'GET':
        return jsonify({
            'success': True,
            'vocabulary': user_data['vocabulary']
        })

    elif request.method == 'POST':
        data = request.json
        word = {
            'id': str(uuid.uuid4()),
            'word': data.get('word', ''),
            'definition': data.get('definition', ''),
            'example': data.get('example', ''),
            'created_at': datetime.now().isoformat()
        }
        user_data['vocabulary'].append(word)
        return jsonify({
            'success': True,
            'word': word
        })

    elif request.method == 'DELETE':
        word_id = request.args.get('id')
        user_data['vocabulary'] = [v for v in user_data['vocabulary'] if v['id'] != word_id]
        return jsonify({'success': True})


@app.route('/api/calendar', methods=['GET', 'POST', 'DELETE'])
def manage_calendar():
    """Manage calendar events"""
    if request.method == 'GET':
        return jsonify({
            'success': True,
            'events': user_data['calendar_events']
        })

    elif request.method == 'POST':
        data = request.json
        event = {
            'id': str(uuid.uuid4()),
            'title': data.get('title', ''),
            'date': data.get('date', ''),
            'time': data.get('time', ''),
            'type': data.get('type', 'study'),
            'created_at': datetime.now().isoformat()
        }
        user_data['calendar_events'].append(event)
        return jsonify({
            'success': True,
            'event': event
        })

    elif request.method == 'DELETE':
        event_id = request.args.get('id')
        user_data['calendar_events'] = [e for e in user_data['calendar_events'] if e['id'] != event_id]
        return jsonify({'success': True})


@app.route('/api/study-groups', methods=['GET', 'POST'])
def manage_study_groups():
    """Manage study groups"""
    if request.method == 'GET':
        subject = request.args.get('subject', 'all')

        # Sample study groups (in production, this would come from a database)
        sample_groups = [
            {'id': '1', 'name': 'AP Calculus Study Group', 'subject': 'Math', 'members': 12, 'level': 'Advanced', 'meeting_time': 'Tuesdays 4PM'},
            {'id': '2', 'name': 'SAT Prep Team', 'subject': 'Test Prep', 'members': 8, 'level': 'All Levels', 'meeting_time': 'Saturdays 10AM'},
            {'id': '3', 'name': 'Biology Lab Partners', 'subject': 'Science', 'members': 6, 'level': 'Intermediate', 'meeting_time': 'Wednesdays 3PM'},
            {'id': '4', 'name': 'Creative Writing Circle', 'subject': 'English', 'members': 10, 'level': 'All Levels', 'meeting_time': 'Fridays 5PM'},
            {'id': '5', 'name': 'Python Programming Club', 'subject': 'Coding', 'members': 15, 'level': 'Beginner', 'meeting_time': 'Mondays 4PM'},
            {'id': '6', 'name': 'World History Discussion', 'subject': 'History', 'members': 7, 'level': 'Intermediate', 'meeting_time': 'Thursdays 4PM'}
        ]

        if subject != 'all':
            sample_groups = [g for g in sample_groups if g['subject'].lower() == subject.lower()]

        return jsonify({
            'success': True,
            'groups': sample_groups + user_data['study_groups']
        })

    elif request.method == 'POST':
        data = request.json
        group = {
            'id': str(uuid.uuid4()),
            'name': data.get('name', ''),
            'subject': data.get('subject', ''),
            'members': 1,
            'level': data.get('level', 'All Levels'),
            'meeting_time': data.get('meeting_time', ''),
            'created_at': datetime.now().isoformat()
        }
        user_data['study_groups'].append(group)
        return jsonify({
            'success': True,
            'group': group
        })


@app.route('/api/progress', methods=['GET', 'PUT'])
def manage_progress():
    """Get or update user progress"""
    if request.method == 'GET':
        return jsonify({
            'success': True,
            'progress': user_data['progress']
        })

    elif request.method == 'PUT':
        data = request.json
        for key in data:
            if key in user_data['progress']:
                user_data['progress'][key] = data[key]
        return jsonify({
            'success': True,
            'progress': user_data['progress']
        })


# ==================== SEARCH ====================

@app.route('/api/search', methods=['GET'])
def search():
    """Search across all features"""
    query = request.args.get('q', '').lower()

    results = []

    # Search features
    features = [
        {'name': 'Homework Helper', 'description': 'Get help with homework problems', 'keywords': ['homework', 'help', 'problem', 'assignment', 'question']},
        {'name': 'Career Roadmap', 'description': 'Explore career paths and planning', 'keywords': ['career', 'job', 'future', 'college', 'profession']},
        {'name': 'Concept Explainer', 'description': 'Understand complex topics simply', 'keywords': ['explain', 'understand', 'concept', 'learn', 'topic']},
        {'name': 'Study Planner', 'description': 'Create personalized study schedules', 'keywords': ['study', 'plan', 'schedule', 'organize', 'time']},
        {'name': 'Resource Library', 'description': 'Access educational resources', 'keywords': ['resource', 'book', 'website', 'tool', 'material']},
        {'name': 'AI Chat Mentor', 'description': 'Chat with an AI study buddy', 'keywords': ['chat', 'talk', 'ask', 'mentor', 'tutor']}
    ]

    for feature in features:
        if query in feature['name'].lower() or query in feature['description'].lower():
            results.append(feature)
            continue
        for keyword in feature['keywords']:
            if query in keyword:
                results.append(feature)
                break

    return jsonify({
        'success': True,
        'results': results
    })


# ==================== HEALTH CHECK ====================

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'version': '1.0.0'
    })


# ==================== MAIN ====================

if __name__ == '__main__':
    print("=" * 50)
    print("Stratosphere Educational Platform Backend")
    print("=" * 50)
    print("Starting server on http://localhost:5000")
    print("API Documentation:")
    print("  - POST /api/homework-helper  - Get homework help")
    print("  - POST /api/career-roadmap   - Generate career roadmap")
    print("  - POST /api/concept-explainer - Explain concepts")
    print("  - POST /api/study-planner    - Create study plans")
    print("  - POST /api/chat-mentor      - Chat with AI mentor")
    print("  - POST /api/generate-quiz    - Generate quiz questions")
    print("  - POST /api/generate-flashcards - Generate flashcards")
    print("  - GET  /api/resources        - Get educational resources")
    print("  - CRUD /api/flashcards       - Manage flashcards")
    print("  - CRUD /api/notes            - Manage notes")
    print("  - CRUD /api/goals            - Manage goals")
    print("  - CRUD /api/vocabulary       - Manage vocabulary")
    print("  - CRUD /api/calendar         - Manage calendar events")
    print("  - GET  /api/study-groups     - Find study groups")
    print("  - GET  /api/progress         - Get user progress")
    print("=" * 50)

    app.run(debug=True, host='0.0.0.0', port=5001)
