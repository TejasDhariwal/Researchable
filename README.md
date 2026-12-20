# Researchable
A place where you can search what's in your mind even if you don't know how to do it.

## Overview
This product lets you do quality research on any topic by asking intelligent questions and delivers you with:
1. Topic summary
2. Detailed research
3. Presentation

## Features
1. We first take the topic you are curious about.
2. Then we ask questions to tune the content for you.
3. And finaly we deliver you with summary, research and a presentation.

## Tech Stack
1. Python
2. Django
3. HTML
4. CSS
5. JS
6. Groq api key
7. Tavily api key


## Installation

1. Clone the repository:
```bash
git clone https://github.com/TejasDhariwal/Researchable.git
cd Researchable
```

2. Create a virtual environment:
```bash
python -m venv venv
```

3. Activate the virtual environment:

**Windows:**
```bash
venv\Scripts\activate
```

**Linux/macOS:**
```bash
source venv/bin/activate
```

4. Install dependencies:
```bash
pip install -r requirements.txt
```

5. Add the environment variables:
- GROQ_API_KEY: get one and add
- TAVILY_API_KEY: get one and add


6. Apply database migrations:
```bash
python manage.py migrate
```

7. Start the development server:
```bash
python manage.py runserver
```

8. Open http://127.0.0.1:8000/ in your browser.


