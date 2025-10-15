import os
from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

# --- App Configuration ---
# Creates the Flask application instance.
app = Flask(__name__)

# --- Database Configuration ---
# Defines the absolute path for the project directory to ensure the database file is always found.
project_dir = os.path.dirname(os.path.abspath(__file__))
# Sets the database URI for SQLite.
database_file = "sqlite:///{}".format(os.path.join(project_dir, "quiz.db"))
# A secret key is required for session management to keep client-side sessions secure.
app.config["SECRET_KEY"] = "a-very-strong-and-unique-secret-key-that-is-not-guessable"
app.config["SQLALCHEMY_DATABASE_URI"] = database_file
# Initializes the SQLAlchemy extension for database operations.
db = SQLAlchemy(app)

# --- Database Models (Schema) ---
# Defines the structure for the 'User' table in the database.
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    # SECURE: Stores a hash of the user's password, not the password itself.
    # The length is increased to accommodate the long hash string.
    password_hash = db.Column(db.String(128), nullable=False)


# --- Quiz Data ---
# For simplicity, quiz questions are hardcoded. In a real application, these would be in the database.
quiz_questions = [
    {
        "id": 1,
        "question": "What does SQL stand for?",
        "options": ["Structured Query Language", "Strong Question Language", "Simple Query Language"],
        "answer": "Structured Query Language"
    },
    {
        "id": 2,
        "question": "Which tool is used to containerize applications?",
        "options": ["Kubernetes", "Jira", "Docker"],
        "answer": "Docker"
    },
    {
        "id": 3,
        "question": "What is the purpose of a SAST tool like Bandit?",
        "options": ["To manage sprints", "To find security issues in code", "To deploy applications"],
        "answer": "To find security issues in code"
    }
]

# --- Application Routes (Endpoints) ---

@app.route("/")
def index():
    """Redirects authenticated users to the dashboard, others to login."""
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))

@app.route("/register", methods=["GET", "POST"])
def register():
    """Handles user registration."""
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        # Prevents duplicate usernames.
        if User.query.filter_by(username=username).first():
            flash("Username already exists. Please choose another.", "danger")
            return redirect(url_for("register"))

        # SECURE: Hashes the password before storing it in the database.
        hashed_password = generate_password_hash(password)
        new_user = User(username=username, password_hash=hashed_password)
        db.session.add(new_user)
        db.session.commit()

        flash("Registration successful! Please log in.", "success")
        return redirect(url_for("login"))
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    """Handles user login and session creation."""
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        user = User.query.filter_by(username=username).first()

        # SECURE: Compares the submitted password against the stored hash.
        if user and check_password_hash(user.password_hash, password):
            session["user_id"] = user.id
            session["username"] = user.username
            return redirect(url_for("dashboard"))
        else:
            flash("Invalid username or password.", "danger")
    return render_template("login.html")

@app.route("/dashboard")
def dashboard():
    """Displays the main dashboard for logged-in users."""
    if "user_id" not in session:
        return redirect(url_for("login"))
    return render_template("dashboard.html", username=session["username"])

@app.route("/quiz")
def quiz():
    """Displays the quiz questions to the user."""
    if "user_id" not in session:
        return redirect(url_for("login"))
    return render_template("quiz.html", questions=quiz_questions)

@app.route("/submit", methods=["POST"])
def submit():
    """Processes quiz submissions and calculates the score."""
    if "user_id" not in session:
        return redirect(url_for("login"))

    score = 0
    for question in quiz_questions:
        user_answer = request.form.get(f"question_{question['id']}")
        if user_answer == question["answer"]:
            score += 1

    return render_template("score.html", score=score, total=len(quiz_questions))

@app.route("/logout")
def logout():
    """Logs the user out by clearing the session."""
    session.pop("user_id", None)
    session.pop("username", None)
    return redirect(url_for("login"))

# --- Main Execution Block ---
if __name__ == "__main__":
    # The 'with app.app_context()' ensures that the application context is available
    # for database operations.
    with app.app_context():
        # Creates the database and tables if they don't already exist.
        db.create_all()
    # Runs the Flask development server.
    # For production, a proper WSGI server like Gunicorn or Waitress should be used.
    app.run(debug=True)
