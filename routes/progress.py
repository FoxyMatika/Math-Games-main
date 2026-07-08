from flask import Blueprint, request, jsonify
from firebase_init import db
from helpers.verify_token import verify_token
from datetime import datetime, timezone, timedelta

progress_bp = Blueprint("progress", __name__)

@progress_bp.route("/progress", methods=["GET"])
def get_progress():

    user_id = verify_token(request.headers.get("Authorization"))
    if not user_id:
        return jsonify({"error": "unauthorized"}), 401

    user_doc = db.collection("users").document(user_id).get()
    if not user_doc.exists:
        return jsonify({"error": "მომხმარებელი ვერ მოიძებნა"}), 404

    all_scores = db.collection("scores").where("userId", "==", user_id).get()
    all_scores_list = [s.to_dict() for s in all_scores]
    
    games_played = len(all_scores)

    # streak-ის დათვლა
    def calculate_streak(all_scores_list):
        if not all_scores_list:
            return 0

        play_dates = set()
        for s in all_scores_list:
            created = s.get("createdAt")
            if created:
                if hasattr(created, "date"):
                    play_dates.add(created.date())
                else:
                    play_dates.add(
                        datetime.fromisoformat(str(created)).date()
                    )

        if not play_dates:
            return 0

        today = datetime.now(timezone.utc).date()
        sorted_dates = sorted(play_dates, reverse=True)

        if sorted_dates[0] < today - timedelta(days=1):
            return 0

        streak = 1
        for i in range(1, len(sorted_dates)):
            if sorted_dates[i] == sorted_dates[i - 1] - timedelta(days=1):
                streak += 1
            else:
                break

        return streak

    game_stars = {
         s["gameId"]: s["stars"]
         for s in all_scores_list
         if "gameId" in s and "stars" in s
    }
    streak = calculate_streak(all_scores_list)

    return jsonify({
        "gamesPlayed": games_played,
        "streak":      streak,
        "gameStars":   game_stars 
    }), 200