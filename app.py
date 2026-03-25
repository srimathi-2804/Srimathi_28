from flask import Flask, render_template, request, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import joblib
import pandas as pd

app = Flask(__name__)
app.secret_key = "your_secret_key"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///crm.db"
db = SQLAlchemy(app)

# -----------------------------
# Database Models
# -----------------------------
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(200))

class BusinessData(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    customers = db.Column(db.Integer)
    order_value = db.Column(db.Float)
    foot_traffic = db.Column(db.Integer)
    operating_hours = db.Column(db.Integer)
    employees = db.Column(db.Integer)
    region = db.Column(db.Integer)
    season = db.Column(db.Integer)
    revenue = db.Column(db.Float)
    churn = db.Column(db.Float)
    score = db.Column(db.Integer)
    quality = db.Column(db.String(50))

# -----------------------------
# Signup Route
# -----------------------------
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        hashed_pw = generate_password_hash(request.form["password"])
        new_user = User(username=request.form["username"], password=hashed_pw)
        db.session.add(new_user)
        db.session.commit()
        return redirect(url_for("login"))
    return render_template("signup.html")

# -----------------------------
# Login Route
# -----------------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = User.query.filter_by(username=request.form["username"]).first()
        if user and check_password_hash(user.password, request.form["password"]):
            session["user_id"] = user.id
            return redirect(url_for("predict"))
    return render_template("login.html")

# -----------------------------
# Predict Route
# -----------------------------
@app.route("/predict", methods=["GET", "POST"])
def predict():
    if request.method == "POST":
        data = {
            "customers": int(request.form["customers"]),
            "order_value": float(request.form["order_value"]),
            "foot_traffic": int(request.form["foot_traffic"]),
            "operating_hours": int(request.form["operating_hours"]),
            "employees": int(request.form["employees"]),
            "region": int(request.form["region"]),
            "season": int(request.form["season"])
        }

        # Build DataFrame with ALL features used in training
        df = pd.DataFrame([[
            data["customers"],
            data["order_value"],
            data["foot_traffic"],
            data["operating_hours"],
            data["employees"],
            data["region"],
            data["season"]
        ]], columns=[
            "Number_of_Customers_Per_Day",
            "Average_Order_Value",
            "Foot_Traffic",
            "Operating_Hours",
            "Employees",
            "Region",
            "Season"
        ])

        # Load models
        rev_model = joblib.load("revenue_model.pkl")
        churn_model = joblib.load("churn_model.pkl")

        # Predictions
        revenue = float(rev_model.predict(df)[0])
        churn = float(churn_model.predict(df)[0])

        # Data Quality Score
        score = 100
        if data["customers"] <= 0 or data["order_value"] <= 0:
            score -= 30
        if data["foot_traffic"] < data["customers"]:
            score -= 20
        if data["operating_hours"] < 1 or data["employees"] < 1:
            score -= 20
        quality = "Excellent" if score >= 90 else "Good" if score >= 70 else "Needs Improvement"

        # Save entry to database
        entry = BusinessData(
            user_id=session["user_id"],
            customers=data["customers"],
            order_value=data["order_value"],
            foot_traffic=data["foot_traffic"],
            operating_hours=data["operating_hours"],
            employees=data["employees"],
            region=data["region"],
            season=data["season"],
            revenue=revenue,
            churn=churn,
            score=score,
            quality=quality
        )
        db.session.add(entry)
        db.session.commit()

        # ✅ Return results to dashboard (inside POST branch)
        return render_template("result.html", revenue=revenue, churn=churn, score=score, quality=quality)

    # ✅ For GET requests (when you first open the form)
    return render_template("predict.html")

# -----------------------------
# Test Route
# -----------------------------
@app.route("/test")
def test():
    return "Flask is running correctly!"

# -----------------------------
# Home Route
# -----------------------------
@app.route("/")
def home():
    return redirect("/login")

# -----------------------------
# Run App
# -----------------------------
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True, port=8000)
