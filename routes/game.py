from flask import Blueprint, request, jsonify
from firebase_init import db
from helpers.verify_token import verify_token
from helpers.rank import calculate_rank
from helpers.badges import check_badges
import uuid
from datetime import datetime

game_bp = Blueprint("game", __name__)

@game_bp.route("/game/submit", methods=["POST"])
def submit_game():
    data = request.get_json()
    
    user_id = verify_token(request.headers.get("Authorization")) #token-ის შემოწმება
    if not user_id:
        return jsonify({"error": "unauthorized"}), 401

    #ველების შემოწმება
    required = [
        "userId", "gameId", "island", "gameGrade",
        "correctCount", "timeLimitSeconds"
    ]
    for field in required:
        if field not in data:
            return jsonify({"error": f"{field} აკლია"}), 400

    if user_id != data["userId"]:
        return jsonify({"error": "unauthorized"}), 401

    correct_count = int(data["correctCount"])
    time_limit    = int(data["timeLimitSeconds"])
    game_grade    = data["gameGrade"]
    island        = data["island"]
    game_id       = data["gameId"]

    if correct_count < 0:
        return jsonify({"error": "correctCount არ შეიძლება უარყოფითი იყოს"}), 400
    if time_limit <= 0:
        return jsonify({"error": "timeLimitSeconds არ შეიძლება 0 ან ნაკლები იყოს"}), 400

    user_doc = db.collection("users").document(user_id).get()
    user     = user_doc.to_dict()


    if correct_count == 0:
        total_score = 0
        stars       = 0
        counted     = False
    else:
        #სწორი პასუხი = 5 ქულა
        total_score = correct_count * 5

        if correct_count > 15:
            stars = 3
        elif correct_count > 8:
            stars = 2
        else:
            stars = 1  

        #მხოლოდ საკუთარი კლასის თამაშები ითვლება რეიტინგში
        counted = user["grade"] == game_grade

    existing_scores = db.collection("scores")\
                        .where("userId", "==", user_id)\
                        .where("gameId", "==", game_id)\
                        .get()

    old_score = None
    if len(existing_scores) > 0:
        old_score = existing_scores[0].to_dict()

    #თუ ახალი ქულა ძველზე ნაკლებია ან ტოლია 
    if old_score and total_score <= old_score["totalScore"]:
        return jsonify({
            "totalScore": total_score,
            "bestScore": old_score["totalScore"],
            "correctCount":  correct_count,
            "stars":         stars,
            "newBadges":     [],
            "updatedStars":  user["stars"],
            "updatedPoints": user["points"],
            "updatedRank":   user["rank"],
            "improved":      False
        }), 200

    if old_score:
        existing_scores[0].reference.delete()

    score_id = str(uuid.uuid4())
    db.collection("scores").document(score_id).set({
        "scoreId":           score_id,
        "userId":            user_id,
        "gameId":            game_id,
        "island":            island,
        "gameGrade":         game_grade,
        "correctCount":      correct_count,
        "timeLimitSeconds":  time_limit,
        "totalScore":        total_score,
        "stars":             stars,
        "countedForRanking": counted,
        "createdAt":         datetime.utcnow()
    })

    #/users განახლება

    new_badges     = []
    updated_stars  = user["stars"]
    updated_points = user["points"]
    updated_rank   = user["rank"]

    if counted:
        old_total = old_score["totalScore"] if old_score and old_score.get("countedForRanking") else 0
        old_stars = old_score["stars"]      if old_score and old_score.get("countedForRanking") else 0

        updated_stars  = user["stars"]  - old_stars  + stars
        updated_points = user["points"] - old_total  + total_score
        updated_rank   = calculate_rank(updated_points)

        all_scores = db.collection("scores")\
                       .where("userId", "==", user_id)\
                       .get()
        all_scores_list = [s.to_dict() for s in all_scores]

        new_badges = check_badges(user["badges"], all_scores_list, data, user_place=None)
        updated_badges = user["badges"] + new_badges

        db.collection("users").document(user_id).update({
            "stars":  updated_stars,
            "points": updated_points,
            "rank":   updated_rank,
            "badges": updated_badges
        })

    return jsonify({
        "totalScore":    total_score,
        "correctCount":  correct_count,
        "stars":         stars,
        "newBadges":     new_badges,
        "updatedStars":  updated_stars,
        "updatedPoints": updated_points,
        "updatedRank":   updated_rank,
        "improved":      True
    }), 200