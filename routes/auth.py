from flask import Blueprint, request, jsonify
from firebase_admin import auth
from firebase_init import db
import requests as req
import os
import re

from dotenv import load_dotenv
load_dotenv()

FIREBASE_API_KEY = os.getenv("FIREBASE_API_KEY")


auth_bp = Blueprint("auth", __name__)

NAME_REGEX     = re.compile(r"^[ა-ჰa-zA-Z\s]{2,30}$")
USERNAME_REGEX = re.compile(r"^[a-zA-Z0-9_]{2,20}$")
PASSWORD_REGEX = re.compile(r"^[\x20-\x7E]{6,30}$")

# POST /auth/register

@auth_bp.route("/auth/register", methods=["POST"])
def register():
    # ფრონტიდან მოსული მონაცემები
    data = request.get_json()

    # ველების შემოწმება
    required = ["username", "password", "name", "surname", "avatarId", "grade"]
    for field in required:
        if field not in data:
            return jsonify({"error": f"{field} აკლია"}), 400

    username = data["username"].strip().lower()
    password = data["password"]
    name     = data["name"].strip()
    surname  = data["surname"].strip()
    avatar_id = data["avatarId"]
    grade    = data["grade"]

    if not USERNAME_REGEX.match(username):
        return jsonify({"error": "username: მხოლოდ ინგლისური ასოები, რიცხვები და _"}), 400
    if not PASSWORD_REGEX.match(password):
        return jsonify({"error": "პაროლი: ქართული ასოები დაუშვებელია"}), 400
    if not NAME_REGEX.match(name):
        return jsonify({"error": "სახელი: მხოლოდ ასოები"}), 400
    if not NAME_REGEX.match(surname):
        return jsonify({"error": "გვარი: მხოლოდ ასოები"}), 400

    if grade not in [1, 2, 3, 4]:
        return jsonify({"error": "კლასი უნდა იყოს 1-4"}), 400

    existing = db.collection("users")\
                 .where("username", "==", username)\
                 .get()
    if len(existing) > 0:
        return jsonify({"error": "username უკვე არსებობს"}), 409
    # user-ის შექმნა ბაზაში, username@mathgame.ge
    try:
        firebase_user = auth.create_user(
            email=f"{username}@mathgame.ge",
            password=password
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    # Firestore-ში მომხმარებლის შენახვა
    db.collection("users").document(firebase_user.uid).set({
        "userId":   firebase_user.uid,
        "username": username,
        "name":     name,
        "surname":  surname,
        "avatarId": avatar_id,
        "grade":    grade,
        "stars":    0,
        "points":   0,
        "rank":     "მათემატიკის მოსწავლე",
        "badges":   ["პირველი ნაბიჯი"],
        "createdAt": __import__("datetime").datetime.utcnow()
    })

    return jsonify({"success": True, "userId": firebase_user.uid}), 201

# POST /auth/login

@auth_bp.route("/auth/login", methods=["POST"])
def login():
    data = request.get_json()

    if "username" not in data or "password" not in data:
        return jsonify({"error": "username და password აუცილებელია"}), 400

    username = data["username"].strip().lower()
    password = data["password"]

    #username-ით ვეძებთ
    users = db.collection("users")\
              .where("username", "==", username)\
              .get()

    if len(users) == 0:
        return jsonify({"error": "მომხმარებელი ვერ მოიძებნა"}), 404

    user = users[0].to_dict()

    # Firebase REST API-ით idToken-ს ვიღებთ
    try:
        
        response = req.post(
            f"https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key={FIREBASE_API_KEY}",
            json={
                "email": f"{username}@mathgame.ge",
                "password": password,
                "returnSecureToken": True
            }
        )
        token_data = response.json()
        if response.status_code != 200:
            error_info = token_data.get("error", {}).get("message", "")
            if "INVALID_PASSWORD" in error_info or "INVALID_LOGIN_CREDENTIALS" in error_info:
                return jsonify({"error": "პაროლი არასწორია"}), 401
           
            return jsonify({"error": "ავტორიზაცია ვერ მოხერხდა"}), 401
        
        id_token = token_data["idToken"]

    except Exception as e:
        return jsonify({"error": str(e)}), 500

    return jsonify({
        "firebaseToken": id_token,
        "userId":        user["userId"],
        "username":      user["username"],
        "name":          user["name"],
        "surname":       user["surname"],
        "avatarId":      user["avatarId"],
        "grade":         user["grade"],
        "stars":         user["stars"],
        "points":        user["points"],
        "rank":          user["rank"],
        "badges":        user["badges"]
    }), 200