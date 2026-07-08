from flask import Blueprint, request, jsonify
from firebase_admin import auth
from firebase_init import db
from helpers.verify_token import verify_token
import requests as req
import os
import re

profile_bp = Blueprint("profile", __name__)
NAME_REGEX     = re.compile(r"^[ა-ჰa-zA-Z\s]{2,30}$")
PASSWORD_REGEX = re.compile(r"^[\x20-\x7E]{6,30}$")

def verify_password(username, password): #პაროლის ვერიფიკაცია REST API-ით
    try:
        api_key = os.getenv("FIREBASE_API_KEY")  
        response = req.post(
            f"https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key={api_key}",
            json={
                "email": f"{username}@mathgame.ge",
                "password": password,
                "returnSecureToken": True
            }
        )
        return response.status_code == 200
    except:
        return False
    
# PATCH /profile/update/ (სახელი-გვარი)
@profile_bp.route("/profile/update", methods=["PATCH"])
def update_profile():

    data = request.get_json()
    user_id = verify_token(request.headers.get("Authorization"))
    if not user_id:
        return jsonify({"error": "unauthorized"}), 401

    if "userId" not in data:
        return jsonify({"error": "userId აკლია"}), 400

    if user_id != data["userId"]:
        return jsonify({"error": "unauthorized"}), 401

    updates = {}

    if "avatarId" in data:
        updates["avatarId"] = data["avatarId"]

    if "name" in data:
        name = data["name"].strip()
        if not name or not NAME_REGEX.match(name):
            return jsonify({"error": "სახელი: შეიყვანეთ 2-დან 30-მდე ასო"}), 400
        updates["name"] = name

    if "surname" in data:
        surname = data["surname"].strip()
        if not surname or not NAME_REGEX.match(surname):
            return jsonify({"error": "გვარი: შეიყვანეთ 2-დან 30-მდე ასო"}), 400
        updates["surname"] = surname

    if not updates:
        return jsonify({"error": "განსაახლებელი ველი არ არის"}), 400
  
    
    db.collection("users").document(user_id).update(updates)   #Firestore-ის განახლება

    return jsonify({"success": True}), 200


# PATCH /profile/change-password
@profile_bp.route("/profile/change-password", methods=["PATCH"])
def change_password():
    data = request.get_json()

    user_id = verify_token(request.headers.get("Authorization"))
    if not user_id:
        return jsonify({"error": "unauthorized"}), 401

    required = ["currentPassword", "newPassword"]
    for field in required:
        if field not in data:
            return jsonify({"error": f"{field} აკლია"}), 400

    new_password = data["newPassword"]
    if not PASSWORD_REGEX.match(new_password):
        return jsonify({"error": "ახალი პაროლი: 6-30 სიმბოლო, ქართული ასოები დაუშვებელია"}), 400

    user_doc = db.collection("users").document(user_id).get()
    if not user_doc.exists:
        return jsonify({"error": "მომხმარებელი ვერ მოიძებნა"}), 404
    user = user_doc.to_dict()

    # ძველი პაროლის ვერიფიკაცია  REST API-ით
    if not verify_password(user["username"], data["currentPassword"]):
        return jsonify({"error": "ძველი პაროლი არასწორია"}), 401

    # ახალი password-ის დაყენება  Admin SDK-ით
    try:
        auth.update_user(user_id, password=new_password)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    return jsonify({"success": True}), 200

# DELETE /profile/delete
@profile_bp.route("/profile/delete", methods=["DELETE"])
def delete_account():
    data = request.get_json()

    user_id = verify_token(request.headers.get("Authorization"))
    if not user_id:
        return jsonify({"error": "unauthorized"}), 401

    if "password" not in data:
        return jsonify({"error": "password აკლია"}), 400

    user_doc = db.collection("users").document(user_id).get()
    if not user_doc.exists:
        return jsonify({"error": "მომხმარებელი ვერ მოიძებნა"}), 404
    user = user_doc.to_dict()

    if not verify_password(user["username"], data["password"]):
        return jsonify({"error": "პაროლი არასწორია"}), 401

    try:
        auth.delete_user(user_id)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    db.collection("users").document(user_id).delete()
    scores = db.collection("scores").where("userId", "==", user_id).get()
    for s in scores:
        s.reference.delete()

    return jsonify({"success": True}), 200