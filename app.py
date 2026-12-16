import random
import json
import time
from pathlib import Path

import streamlit as st
from google import genai
from google.genai import types
from googleapiclient.discovery import build
from database import initialize_database, save_quiz_result, get_all_results


# =====================================
# PAGE CONFIGURATION
# Must be the first Streamlit command
# =====================================
st.set_page_config(
    page_title="ChemTutor AI",
    page_icon="🧪",
    layout="wide",
    initial_sidebar_state="expanded"
)


# =====================================
# LOAD CBSE SYLLABUS AND QUIZ DATA
# =====================================
BASE_DIR = Path(__file__).parent

SYLLABUS_PATH = BASE_DIR / "data" / "syllabus.json"
QUIZ_PATH = BASE_DIR / "data" / "quiz.json"

with open(SYLLABUS_PATH, "r", encoding="utf-8") as file:
    syllabus = json.load(file)

with open(QUIZ_PATH, "r", encoding="utf-8") as file:
    quiz_data = json.load(file)

initialize_database()


# =====================================
# GEMINI AI EXPLANATION FUNCTION
# =====================================
def generate_chemistry_explanation(topic, chapter):
    client = genai.Client(
        api_key=st.secrets["GEMINI_API_KEY"],
        http_options={"timeout": 120000}
    )

    prompt = f"""
    IMPORTANT TEST:
    Start your answer with this exact heading:
    CHEMTUTOR NEW VERSION TEST

    You are a friendly CBSE Class 8 Chemistry teacher.

    Explain this topic in simple Tamil:
    Chapter: {chapter}
    Topic: {topic}

    Instructions:
    1. Use simple natural Tamil.
    2. Keep scientific terms in English.
    3. Explain difficult words simply.
    4. Give two daily-life examples.
    5. Use headings and bullet points.
    6. Include a short summary.
    7. Keep the explanation suitable for Class 8.
    """

    last_error = None

    for attempt in range(3):
        try:
            response = client.models.generate_content(
               model="gemini-3.5-flash-lite",
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.3,
                    max_output_tokens=700
                )
            )

            if not response.text:
                raise ValueError("Gemini returned an empty response.")

            return response.text

        except Exception as error:
            last_error = error
            error_message = str(error)

            if ("503" in error_message or "504" in error_message) and attempt < 2:
                time.sleep(2 ** (attempt + 1))
                continue

            raise

    raise last_error



def generate_doubt_answer(question):
    """Generate a Class 8-level Tamil answer for a student's Chemistry doubt."""
    client = genai.Client(
        api_key=st.secrets["GEMINI_API_KEY"],
        http_options={"timeout": 120000}
    )

    prompt = f"""
    You are ChemTutor AI, a patient and friendly CBSE Class 8 Science
    and Chemistry tutor.

    A student asks this doubt:
    {question}

    Answering rules:
    1. Explain mainly in simple, natural Tamil.
    2. Keep important scientific terms in English and explain them simply.
    3. Teach step by step, assuming the student is a beginner.
    4. Use clear headings and short bullet points.
    5. Include at least one simple daily-life example when relevant.
    6. End with a short summary.
    7. Keep the answer accurate and suitable for a CBSE Class 8 student.
    8. If the question is unclear, briefly ask what the student means.
    9. If it is unrelated to school Science or Chemistry, politely say
       this tutor is designed for Class 8 Science and invite a relevant doubt.
    10. Do not invent facts, experiments, or textbook references.
    """

    last_error = None
    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.3,
                    max_output_tokens=900
                )
            )

            if not response.text:
                raise ValueError("Gemini returned an empty response.")

            return response.text

        except Exception as error:
            last_error = error
            error_message = str(error)

            if ("503" in error_message or "504" in error_message) and attempt < 2:
                time.sleep(2 ** (attempt + 1))
                continue

            raise

    raise last_error


# =====================================
# YOUTUBE TAMIL VIDEO SEARCH
# =====================================
@st.cache_data(ttl=3600)
def search_youtube_videos(search_query):
    youtube_api_key = st.secrets["YOUTUBE_API_KEY"]

    youtube = build(
        "youtube",
        "v3",
        developerKey=youtube_api_key,
        cache_discovery=False
    )

    request = youtube.search().list(
        part="snippet",
        q=search_query,
        type="video",
        videoEmbeddable="true",
        maxResults=6,
        relevanceLanguage="ta",
        safeSearch="moderate"
    )

    response = request.execute()
    videos = []

    for item in response.get("items", []):
        video_id = item.get("id", {}).get("videoId")
        if not video_id:
            continue

        snippet = item.get("snippet", {})
        thumbnails = snippet.get("thumbnails", {})
        thumbnail = (
            thumbnails.get("high")
            or thumbnails.get("medium")
            or thumbnails.get("default")
        )

        videos.append({
            "video_id": video_id,
            "title": snippet.get("title", "Untitled video"),
            "description": snippet.get("description", ""),
            "channel": snippet.get("channelTitle", "Unknown channel"),
            "thumbnail": thumbnail.get("url") if thumbnail else None
        })

    return videos


# =====================================
# DESIGN SYSTEM
# =====================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

.stApp {
    background-color: #F5F7FC;
}

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.block-container {
    max-width: 1250px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background-color: #10233F;
}

[data-testid="stSidebar"] p,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] span,
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 {
    color: white !important;
}

[data-testid="stSidebar"] hr {
    border-color: #405570;
}

/* Main headings */
h1, h2, h3 {
    color: #193B68;
}

.section-title {
    font-size: 23px;
    font-weight: 750;
    color: #193B68;
}

/* Hero banner */
[data-testid="stVerticalBlockBorderWrapper"] {
    border-radius: 16px;
}

/* Buttons */
.stButton button,
.stFormSubmitButton button {
    border-radius: 10px;
    min-height: 42px;
    font-weight: 600;
}

/* Inputs */
.stTextInput input {
    border-radius: 10px;
    min-height: 45px;
}

/* Mobile */
@media(max-width: 768px) {
    .block-container {
        padding: 1rem;
    }
}
</style>
""", unsafe_allow_html=True)


# =====================================
# SESSION STATE
# =====================================
if "selected_topic" not in st.session_state:
    st.session_state.selected_topic = ""

if "selected_chapter" not in st.session_state:
    st.session_state.selected_chapter = ""

if "quiz_answers" not in st.session_state:
    st.session_state.quiz_answers = {}

if "quiz_submitted" not in st.session_state:
    st.session_state.quiz_submitted = False

if "quiz_key" not in st.session_state:
    st.session_state.quiz_key = None

if "quiz_attempt" not in st.session_state:
    st.session_state.quiz_attempt = 0

if "current_quiz_questions" not in st.session_state:
    st.session_state.current_quiz_questions = []

if "doubt_chat_history" not in st.session_state:
    st.session_state.doubt_chat_history = []

if "student_name" not in st.session_state:
    st.session_state.student_name = ""

# =====================================
# STUDENT NAME ENTRY
# =====================================

if not st.session_state.student_name:

    st.markdown(
        "<div style='text-align:center; padding:50px 10px 20px;'>"
        "<h1>🧪 Welcome to ChemTutor AI!</h1>"
        "<p style='font-size:18px;'>"
        "Your Smart Chemistry Learning Companion"
        "</p></div>",
        unsafe_allow_html=True
    )

    with st.container(border=True):

        st.subheader("👋 Let's Get Started!")

        st.write(
            "Enter your name to start learning and track "
            "your personal Chemistry progress."
        )

        with st.form("student_name_form"):

            entered_name = st.text_input(
                "👤 Your Name",
                placeholder="Enter your name",
                max_chars=40
            )

            start_learning = st.form_submit_button(
                "🚀 Start Learning",
                type="primary",
                use_container_width=True
            )

            if start_learning:

                clean_name = " ".join(entered_name.split())

                if len(clean_name) < 2:
                    st.warning("Please enter a valid name.")
                else:
                    st.session_state.student_name = clean_name
                    st.rerun()

    st.stop()


# =====================================
# SIDEBAR
# =====================================

with st.sidebar:

    st.title("🧪 ChemTutor AI")
    st.caption("YOUR SMART CHEMISTRY COMPANION")

    st.divider()

    st.markdown("### MENU")

    page = st.radio(
        "Navigation",
        [
            "🏠 Home",
            "📚 Learn Chemistry",
            "🎬 Tamil Video Lessons",
            "🤖 AI Doubt Solver",
            "📝 Practice Quiz",
            "📊 My Progress"
        ],
        label_visibility="collapsed"
    )

st.markdown(
    f"👤 **Student:** {st.session_state.student_name}"
)

if st.button("↩ Switch Student", use_container_width=True):

    st.session_state.student_name = ""

    st.session_state.doubt_chat_history = []
    st.session_state.quiz_answers = {}
    st.session_state.quiz_submitted = False
    st.session_state.quiz_key = None
    st.session_state.current_quiz_questions = []
    st.session_state.quiz_attempt = 0

    st.rerun()

    st.divider()

    st.markdown("### YOUR LEARNING")

    st.markdown(
        "<div style='background-color:#244B7A; color:#FFFFFF; "
        "padding:14px; border-radius:10px; font-weight:600;'>"
        "🎓 CBSE | CLASS 8"
        "</div>",
        unsafe_allow_html=True
    )

    st.caption("Learn • Explore • Practice")

    st.divider()

    st.caption("ChemTutor AI | Version 1.0")


# =====================================
# HOME PAGE
# =====================================

if page == "🏠 Home":

    with st.container(border=True):

        st.markdown("🧪 **SMART SCIENCE LEARNING PLATFORM**")

        st.title(f"Hello, {st.session_state.student_name}! 👋")

        st.write(
            "Discover the world of Chemistry with simple Tamil "
            "explanations, scientific concepts, educational videos "
            "and interactive learning."
        )

        st.info("🎓 CBSE Class 8 | Learn at your own pace.")

    st.markdown("## 🔍 What do you want to learn today?")

    with st.container(border=True):

        with st.form("topic_search"):

            topic = st.text_input(
                "Search Chemistry topic",
                placeholder="Example: Atoms, Materials, Metals..."
            )

            submitted = st.form_submit_button(
                "🔎 Explore Topic",
                type="primary",
                use_container_width=True
            )

            if submitted:

                if topic.strip():

                    st.session_state.selected_topic = topic.strip()

                    st.success(
                        f"Selected topic: {topic}"
                    )

                    st.info(
                        "Your topic is selected. Open Learn Chemistry for a "
                        "Tamil AI explanation or Tamil Video Lessons for videos."
                    )

                else:

                    st.warning("Please enter a topic.")

    st.markdown("## 📚 Explore Learning Categories")

    col1, col2, col3 = st.columns(3)

    with col1:

        with st.container(border=True):

            st.subheader("⚗️ Learn Concepts")

            st.write(
                "Understand Chemistry concepts through "
                "simple Tamil explanations."
            )

    with col2:

        with st.container(border=True):

            st.subheader("🎬 Tamil Videos")

            st.write(
                "Learn visually through Tamil educational "
                "videos and lessons."
            )

    with col3:

        with st.container(border=True):

            st.subheader("🧠 Practice Quiz")

            st.write(
                "Test your Chemistry knowledge with "
                "interactive questions."
            )

    st.markdown("## 🔥 Popular Topics")

    topics = [
        ("⚗️", "Acids and Bases",
         "Understand acidic and basic substances."),

        ("🔩", "Metals and Non-metals",
         "Explore the properties of materials."),

        ("🔥", "Combustion",
         "Learn about burning and combustion."),

        ("🌍", "Air and Water",
         "Explore important natural resources.")
    ]

    left, right = st.columns(2)

    for i, (emoji, name, description) in enumerate(topics):

        current_col = left if i % 2 == 0 else right

        with current_col:

            with st.container(border=True):

                st.subheader(f"{emoji} {name}")

                st.write(description)

                if st.button(
                    f"Explore {name}",
                    key=f"topic_{i}",
                    use_container_width=True
                ):

                    st.session_state.selected_topic = name

                    st.success(f"{name} selected!")

    st.divider()

    st.caption(
        "❤️ Made for curious young scientists | "
        "© 2026 ChemTutor AI"
    )


# =====================================
# LEARN CHEMISTRY
# =====================================

elif page == "📚 Learn Chemistry":

    st.title("📚 Learn Chemistry")

    st.write(
        "Explore CBSE Class 8 Chemistry chapters."
    )

    st.info(
        f"{syllabus['board']} | Class {syllabus['class']} | "
        f"{syllabus['textbook']}"
    )

    for chapter in syllabus["chemistry_chapters"]:

        with st.expander(
            f"Chapter {chapter['chapter_number']}: {chapter['title']}"
        ):

            st.write("### Topics in this chapter")

            for topic in chapter["topics"]:

                st.write(f"• {topic}")

                if st.button(
                    f"Explore {topic}",
                    key=f"topic_{chapter['chapter_number']}_{topic}"
                ):

                    st.session_state.selected_topic = topic
                    st.session_state.selected_chapter = chapter["title"]

    if st.session_state.selected_topic:

        st.divider()

        st.subheader(
            f"🧪 {st.session_state.selected_topic}"
        )

        if st.button("✨ Generate Tamil Explanation"):

            try:

                with st.spinner(
                    "Gemini AI is preparing your explanation..."
                ):

                    explanation = generate_chemistry_explanation(
                        st.session_state.selected_topic,
                        st.session_state.selected_chapter
                    )

                st.markdown("### 📖 Explanation")

                st.markdown(explanation)

            except Exception as e:

                st.error(
                    "Unable to generate explanation. "
                    "Please check your API key and internet connection."
                )

                st.caption(f"Technical details: {e}")


# =====================================
# VIDEO LESSONS - YOUTUBE INTEGRATION
# =====================================

elif page == "🎬 Tamil Video Lessons":

    st.title("🎬 Tamil Video Lessons")

    st.write(
        "Learn Chemistry through Tamil educational videos."
    )

    st.info(
        "Search for your Class 8 Chemistry topic "
        "and explore Tamil video lessons."
    )

    default_topic = st.session_state.selected_topic

    with st.form("youtube_search_form"):

        video_topic = st.text_input(
            "🔍 Search Chemistry topic",
            value=default_topic,
            placeholder="Example: Atoms, Elements, Mixtures..."
        )

        search_submitted = st.form_submit_button(
            "🎬 Search Tamil Videos",
            type="primary",
            use_container_width=True
        )

    if search_submitted:

        if video_topic.strip():

            search_query = (
                f"{video_topic.strip()} "
                "Class 8 Science Chemistry Tamil explanation"
            )

            try:

                with st.spinner(
                    "Finding Tamil educational videos..."
                ):

                    videos = search_youtube_videos(search_query)

                if videos:

                    st.success(
                        f"Found {len(videos)} video lessons!"
                    )

                    for index, video in enumerate(videos):

                        st.divider()

                        col1, col2 = st.columns([1, 2])

                        with col1:

                            if video["thumbnail"]:
                                st.image(
                                    video["thumbnail"],
                                    use_container_width=True
                                )

                        with col2:

                            st.subheader(video["title"])

                            st.caption(
                                f"📺 Channel: {video['channel']}"
                            )

                            if video["description"]:
                                st.write(
                                    video["description"][:250] + "..."
                                    if len(video["description"]) > 250
                                    else video["description"]
                                )

                            st.markdown(
                                f"[▶ Watch on YouTube](https://www.youtube.com/watch?v={video['video_id']})"
                            )

                        st.video(
                            f"https://www.youtube.com/watch?v={video['video_id']}"
                        )

                else:

                    st.warning(
                        "No videos found. Try another topic or search keyword."
                    )

            except KeyError:

                st.error(
                    "YouTube API key is missing. "
                    "Add YOUTUBE_API_KEY to .streamlit/secrets.toml."
                )

            except Exception as e:

                st.error(
                    "Unable to fetch YouTube videos. "
                    "Please check your API key, API restrictions "
                    "and internet connection."
                )

                st.caption(f"Technical details: {e}")

        else:

            st.warning("Please enter a Chemistry topic.")


# =====================================
# AI DOUBT SOLVER
# =====================================

elif page == "🤖 AI Doubt Solver":

    st.title("🤖 AI Chemistry Tutor")

    st.write(
        "Ask any Class 8 Chemistry doubt and learn step by step "
        "with simple Tamil explanations."
    )

    st.info(
        "தமிழில் கேள்வி கேளுங்கள். Important scientific terms "
        "English-la explain pannuvom."
    )

    # Ask a new doubt
    with st.form("doubt_solver_form", clear_on_submit=True):
        doubt_question = st.text_area(
            "💬 Type your Chemistry doubt",
            placeholder=(
                "Example: Why does sugar dissolve in water?\n"
                "Example: What is the difference between an element and a compound?"
            ),
            height=110
        )

        doubt_submitted = st.form_submit_button(
            "✨ Ask ChemTutor AI",
            type="primary",
            use_container_width=True
        )

    if doubt_submitted:
        if not doubt_question.strip():
            st.warning("Please type your Chemistry doubt first.")
        else:
            try:
                with st.spinner("Gemini AI is preparing a simple Tamil answer..."):
                    answer = generate_doubt_answer(doubt_question.strip())

                st.session_state.doubt_chat_history.append({
                    "question": doubt_question.strip(),
                    "answer": answer
                })
            except KeyError:
                st.error(
                    "Gemini API key is missing. Add GEMINI_API_KEY "
                    "to .streamlit/secrets.toml."
                )
            except Exception as error:
                st.error(
                    "Unable to answer your doubt right now. "
                    "Please check your API key and internet connection."
                )
                st.caption(f"Technical details: {error}")

    # Display previous questions and answers in this session.
    if st.session_state.doubt_chat_history:
        st.markdown("---")
        st.subheader("📚 Your Doubt History")

        for item in st.session_state.doubt_chat_history:
            with st.chat_message("user"):
                st.write(item["question"])

            with st.chat_message("assistant"):
                st.markdown(item["answer"])

        if st.button("🗑️ Clear Doubt History", key="clear_doubt_history"):
            st.session_state.doubt_chat_history = []
            st.rerun()


# =====================================
# PRACTICE QUIZ
# =====================================
elif page == "📝 Practice Quiz":
    st.title("📝 Practice Quiz")
    st.write("Test your Chemistry knowledge!")

    chapter_titles = [
        chapter["chapter_title"]
        for chapter in quiz_data.get("chapters", [])
    ]

    if not chapter_titles:
        st.error("No quiz chapters found in data/quiz.json.")
    else:
        selected_chapter = st.selectbox(
            "Select Chapter",
            chapter_titles,
            key="quiz_chapter_select"
        )

        difficulty = st.selectbox(
            "Select Difficulty",
            ["Easy", "Medium", "Hard"],
            key="quiz_difficulty_select"
        )

        selected_chapter_data = next(
            chapter for chapter in quiz_data["chapters"]
            if chapter["chapter_title"] == selected_chapter
        )

        available_questions = [
            question
            for question in selected_chapter_data.get("questions", [])
            if question.get("difficulty", "").strip().lower()
            == difficulty.lower()
        ]

        current_quiz_key = f"{selected_chapter}|{difficulty}"

       
        # Start a fresh quiz when chapter or difficulty changes.
        if st.session_state.quiz_key != current_quiz_key:
            st.session_state.quiz_key = current_quiz_key
            st.session_state.quiz_answers = {}
            st.session_state.quiz_submitted = False
            st.session_state.quiz_attempt += 1

            shuffled_questions = []

            for original_question in available_questions:
                question_copy = dict(original_question)
                question_copy["options"] = list(original_question["options"])
                random.shuffle(question_copy["options"])
                shuffled_questions.append(question_copy)

            random.shuffle(shuffled_questions)
            st.session_state.current_quiz_questions = shuffled_questions

        questions = st.session_state.current_quiz_questions

        if not questions:
            st.warning(
                f"No {difficulty} questions found for this chapter. "
                "Please check the difficulty fields in data/quiz.json."
            )

        else:
            st.info(
                f"Chapter: {selected_chapter} | "
                f"Difficulty: {difficulty} | "
                f"Questions: {len(questions)}"
            )

            for index, question in enumerate(questions):
                st.markdown(f"### Question {index + 1}")
                st.write(question["question"])

                answer_key = (
                    f"{current_quiz_key}_"
                    f"{st.session_state.quiz_attempt}_{index}"
                )

                previous_answer = st.session_state.quiz_answers.get(index)

                selected_answer = st.radio(
                    "Choose your answer:",
                    question["options"],
                    index=(
                        question["options"].index(previous_answer)
                        if previous_answer in question["options"]
                        else None
                    ),
                    key=answer_key,
                    disabled=st.session_state.quiz_submitted
                )

                if (
                    not st.session_state.quiz_submitted
                    and selected_answer is not None
                ):
                    st.session_state.quiz_answers[index] = selected_answer

            # Submit Quiz
            if not st.session_state.quiz_submitted:
                if st.button("Submit Quiz", type="primary", key="submit_quiz"):

                    if len(st.session_state.quiz_answers) != len(questions):
                        st.warning(
                            "Please answer all questions before submitting."
                        )

                    else:
                        score = sum(
                            1
                            for index, question in enumerate(questions)
                            if st.session_state.quiz_answers.get(index)
                            == question["answer"]
                        )

                        total = len(questions)
                        percentage = (score / total) * 100

                        try:
                            save_quiz_result(
    selected_chapter,
    difficulty,
    total,
    score,
    percentage,
    st.session_state.student_name
)
                            st.session_state.quiz_result_saved = True

                        except Exception as e:
                            st.error(f"Unable to save quiz result: {e}")

                        st.session_state.quiz_submitted = True
                        st.rerun()

            # Display Quiz Results
            if st.session_state.quiz_submitted:
                score = 0

                st.markdown("---")
                st.subheader("📊 Quiz Results")

                for index, question in enumerate(questions):
                    user_answer = st.session_state.quiz_answers.get(index)
                    correct_answer = question["answer"]

                    if user_answer == correct_answer:
                        score += 1
                        st.success(f"Question {index + 1}: Correct!")
                    else:
                        st.error(f"Question {index + 1}: Incorrect")

                    st.write(f"Your answer: {user_answer}")
                    st.write(f"Correct answer: {correct_answer}")
                    st.info(f"Explanation: {question['explanation']}")

                total = len(questions)
                percentage = (score / total) * 100

                st.markdown("---")
                st.subheader("🏆 Performance Summary")

                col1, col2, col3 = st.columns(3)
                col1.metric("Correct", score)
                col2.metric("Wrong", total - score)
                col3.metric("Percentage", f"{percentage:.0f}%")

                if percentage == 100:
                    st.balloons()
                    st.success("Excellent! Perfect score! 🎉")
                elif percentage >= 60:
                    st.success("Good job! Keep practising! 👍")
                else:
                    st.info("Keep learning. You can improve! 💪")

                if st.button("🔄 Try Again", key="retry_quiz"):
                    st.session_state.quiz_answers = {}
                    st.session_state.quiz_submitted = False
                    st.session_state.quiz_attempt += 1

                    new_questions = []

                    for original_question in available_questions:
                        question_copy = dict(original_question)
                        question_copy["options"] = list(
                            original_question["options"]
                        )
                        random.shuffle(question_copy["options"])
                        new_questions.append(question_copy)

                    random.shuffle(new_questions)
                    st.session_state.current_quiz_questions = new_questions
                    st.rerun()



# =====================================
# MY PROGRESS
# =====================================

elif page == "📊 My Progress":

    st.title(
        f"📈 {st.session_state.student_name}'s Learning Progress"
    )

    st.write("Track your personal Chemistry learning journey!")

    results = get_all_results(st.session_state.student_name)

    if not results:
        st.info(
            "No quiz attempts yet. Complete a Practice Quiz "
            "to see your progress!"
        )

    else:
        total_attempts = len(results)
        total_correct = sum(row[3] for row in results)
        total_questions = sum(row[2] for row in results)

        average_score = sum(row[4] for row in results) / total_attempts
        best_score = max(row[4] for row in results)

        st.markdown("### 🏆 Overall Performance")

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("Quizzes Attempted", total_attempts)
        col2.metric("Correct Answers", total_correct)
        col3.metric("Average Score", f"{average_score:.1f}%")
        col4.metric("Best Score", f"{best_score:.1f}%")

        st.markdown("---")
        st.markdown("### 📚 Chapter-wise Performance")

        chapter_data = {}

        for row in results:
            chapter = row[0]

            if chapter not in chapter_data:
                chapter_data[chapter] = []

            chapter_data[chapter].append(row[4])

        for chapter, scores in chapter_data.items():
            avg = sum(scores) / len(scores)

            st.write(f"**{chapter}**")
            st.progress(int(avg))
            st.caption(
                f"Average Score: {avg:.1f}% | Attempts: {len(scores)}"
            )

        st.markdown("---")
        st.markdown("### 📝 Recent Quiz History")

        history = []

        for row in results:
            history.append({
                "Chapter": row[0],
                "Difficulty": row[1],
                "Questions": row[2],
                "Correct": row[3],
                "Score": f"{row[4]:.1f}%",
                "Date": row[5]
            })

        st.dataframe(history, width="stretch")