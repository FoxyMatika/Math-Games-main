from flask import Blueprint, request, jsonify
from firebase_init import db
from helpers.verify_token import verify_token

leaderboard_bp = Blueprint("leaderboard", __name__)

#GET /leaderboard

@leaderboard_bp.route("/leaderboard", methods=["GET"])
def get_leaderboard():

    user_id = verify_token(request.headers.get("Authorization"))
    if not user_id:
        return jsonify({"error": "unauthorized"}), 401

    user_doc = db.collection("users").document(user_id).get() #token-ით იუზერის მოძებნა
    if not user_doc.exists:
        return jsonify({"error": "მომხმარებელი ვერ მოიძებნა"}), 404

    user = user_doc.to_dict()
    grade = user["grade"]


    #ერთი კლასის იუზერები
    users = db.collection("users")\
              .where("grade", "==", grade)\
              .get()

    all_users = []
    for u in users:
        data = u.to_dict()
        all_users.append({
            "userId":   data["userId"],
            "name":     data["name"],
            "surname":  data["surname"],
            "username": data["username"], 
            "avatarId": data["avatarId"],
            "stars":    data["stars"],
            "points":   data["points"] 
        })
        
    all_users.sort(key=lambda x: x["name"])
    all_users.sort(key=lambda x: (x["stars"], x["points"]), reverse=True)

    for i, u in enumerate(all_users):
        u["place"] = i + 1

    top10 = all_users[:10]

    my_place = next(
        (u for u in all_users if u["userId"] == user_id),
        None
    )
    new_badge = None
    if my_place and my_place["place"] <= 3 and "ჩემპიონი" not in user["badges"]:
        updated_badges = user["badges"] + ["ჩემპიონი"]
        db.collection("users").document(user_id).update({"badges": updated_badges})
        new_badge = "ჩემპიონი"
        
    return jsonify({
        "top10":   top10,
        "myPlace": my_place,
        "newBadge": new_badge
    }), 200
