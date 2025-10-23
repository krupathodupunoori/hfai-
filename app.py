from flask import Flask, render_template, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from openai import OpenAI
from datetime import datetime
import os, json, random
from dotenv import load_dotenv

load_dotenv()
openai = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///fitness.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)
migrate = Migrate(app, db)

# ---------------- MODELS ----------------
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)
    weight = db.Column(db.Float)
    height = db.Column(db.Float)
    goal = db.Column(db.String(50))

class Plan(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    goal = db.Column(db.String(50))
    fitness_level = db.Column(db.String(50))
    workout_days = db.Column(db.Integer)
    plan_json = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Progress(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    day_exercise = db.Column(db.String(100))
    status = db.Column(db.String(20))  # pending/completed

# ---------------- ROUTES ----------------
@app.route('/')
def home():
    return render_template('index.html')

@app.route('/signup', methods=['POST'])
def signup():
    data = request.get_json()
    if not data or not data.get('name') or not data.get('email') or not data.get('password'):
        return jsonify({'status':'fail','message':'All fields are required'})
    if User.query.filter_by(email=data['email']).first():
        return jsonify({'status':'fail','message':'User already exists'})
    new_user = User(
        name=data['name'],
        email=data['email'],
        password=data['password'],
        weight=data.get('weight'),
        height=data.get('height'),
        goal=data.get('goal')
    )
    db.session.add(new_user)
    db.session.commit()
    return jsonify({'status':'success','message':'Signup successful!'})

@app.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    user = User.query.filter_by(email=data.get('email'), password=data.get('password')).first()
    if user:
        plan = generate_ai_plan(user)
        return jsonify({'status':'success','user_id':user.id,'plan':plan})
    return jsonify({'status':'fail','message':'Invalid credentials'})

@app.route('/generate-plan', methods=['POST'])
def generate_plan_route():
    data = request.get_json()
    user = User.query.get(data.get('user_id'))
    if not user: return jsonify({'error':'User not found'})
    plan = generate_ai_plan(user)
    return jsonify({'plan':plan})

def generate_ai_plan(user):
    weight = user.weight or 70
    height = user.height or 170
    goal = user.goal or "Lose Weight"
    days = 3
    bmi = round(weight / ((height/100)**2),1)

    # Calories
    if goal.lower() == "lose weight":
        calories = int(22 * weight * 24 / 1.1)
    elif goal.lower() == "gain muscle":
        calories = int(28 * weight * 24)
    else:
        calories = int(24 * weight * 24)

    # Extended meals
    meals = {
        "Breakfast":["Oats","Eggs","Smoothie","Protein Pancakes","Greek Yogurt","Avocado Toast","Chia Pudding","Banana Pancakes"],
        "Lunch":["Chicken Salad","Paneer Curry","Grilled Fish","Quinoa Bowl","Veg Wrap","Lentil Soup","Tofu Stir Fry","Chicken Wrap"],
        "Dinner":["Veg Stir Fry","Fish Curry","Chicken Soup","Salmon & Veggies","Paneer Tikka","Grilled Chicken","Vegetable Curry","Shrimp Stir Fry"],
        "Snacks":["Nuts","Fruit","Yogurt","Protein Bar","Boiled Eggs","Trail Mix","Smoothie","Hummus & Veggies"]
    }

    # Extended exercises with video links
    exercises_list = [
        {"name":"Push Ups","muscle":"Chest","video":"https://www.youtube.com/embed/IODxDxX7oi4"},
        {"name":"Squats","muscle":"Legs","video":"https://www.youtube.com/embed/aclHkVaku9U"},
        {"name":"Plank","muscle":"Core","video":"https://www.youtube.com/embed/pSHjTRCQxIw"},
        {"name":"Lunges","muscle":"Legs","video":"https://www.youtube.com/embed/QOVaHwm-Q6U"},
        {"name":"Burpees","muscle":"Full Body","video":"https://www.youtube.com/embed/auBLPXO8Fww"},
        {"name":"Mountain Climbers","muscle":"Core","video":"https://www.youtube.com/embed/cnyTQDSE884"},
        {"name":"Jumping Jacks","muscle":"Full Body","video":"https://www.youtube.com/embed/c4DAnQ6DtF8"},
        {"name":"Bicep Curls","muscle":"Arms","video":"https://www.youtube.com/embed/ykJmrZ5v0Oo"},
        {"name":"Tricep Dips","muscle":"Arms","video":"https://www.youtube.com/embed/0326dy_-CzM"},
        {"name":"Bench Press","muscle":"Chest","video":"https://www.youtube.com/embed/gRVjAtPip0Y"},
        {"name":"Pull Ups","muscle":"Back","video":"https://www.youtube.com/embed/eGo4IYlbE5g"},
        {"name":"Deadlift","muscle":"Back","video":"https://www.youtube.com/embed/op9kVnSso6Q"},
    ]

    workout_plan={}
    for i in range(days):
        ex_day = random.sample(exercises_list,3)
        workout_plan[f"Day {i+1}"] = {
            "exercises":[ex["name"] for ex in ex_day],
            "target_muscles":[ex["muscle"] for ex in ex_day],
            "reps_sets":[random.choice(["3x12","3x15","3x10","3x8","3x30s"]) for _ in ex_day],
            "video_links":[ex["video"] for ex in ex_day]
        }

    meal_plan = {meal: random.choice(options) for meal, options in meals.items()}

    plan = {
        "workout_plan": workout_plan,
        "meal_plan": meal_plan,
        "motivation": random.choice([
            "Push your limits today!","Consistency is key!","Every day is a step forward!","You got this!","Never give up!"
        ]),
        "body_type_focus": random.choice(["General Fitness","Muscle Toning","Fat Loss","Strength","Flexibility"]),
        "bmi": bmi,
        "calories": calories
    }

    # Save plan
    new_plan = Plan(user_id=user.id, goal=user.goal, fitness_level="Beginner", workout_days=days, plan_json=json.dumps(plan))
    db.session.add(new_plan)
    db.session.commit()
    return plan

@app.route('/history/<int:user_id>')
def history(user_id):
    user_plans = Plan.query.filter_by(user_id=user_id).order_by(Plan.created_at.desc()).all()
    all_progress = Progress.query.filter_by(user_id=user_id).all()
    progress_dict = {p.day_exercise:p.status for p in all_progress}

    history_list=[]
    for p in user_plans:
        plan_data=json.loads(p.plan_json)
        workout_plan={}
        for day, day_plan in plan_data.get("workout_plan", {}).items():
            exercises=[]
            for i, ex in enumerate(day_plan.get("exercises",[])):
                ex_status=progress_dict.get(f"{day}-{ex}", "pending")
                exercises.append({
                    "name": ex,
                    "target_muscle": day_plan.get("target_muscles", [])[i],
                    "reps_sets": day_plan.get("reps_sets", [])[i],
                    "status": ex_status,
                    "video": day_plan.get("video_links",[])[i]
                })
            workout_plan[day]=exercises
        plan_data["workout_plan"]=workout_plan
        history_list.append({"created_at": p.created_at.strftime('%Y-%m-%d %H:%M'), "plan": plan_data})
    return jsonify({'history': history_list})

@app.route("/update_progress", methods=["POST"])
def update_progress():
    data = request.get_json()
    user_id = data.get("user_id")
    day_exercise = f"{data.get('day')}-{data.get('exercise')}"
    status = data.get("status")
    prog = Progress.query.filter_by(user_id=user_id, day_exercise=day_exercise).first()
    if prog: prog.status=status
    else: prog=Progress(user_id=user_id, day_exercise=day_exercise, status=status); db.session.add(prog)
    db.session.commit()
    return jsonify({"success": True})

if __name__ == '__main__':
    with app.app_context(): db.create_all()
    app.run(debug=True)
