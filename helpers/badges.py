def check_badges(
    current_badges: list[str],
    all_scores: list[dict],
    current_score: dict,
    user_place: int = None
) -> list[str]:

    new_badges = []

    if "პირველი ნაბიჯი" not in current_badges: #ყველასთვის ვინც დარეგისტრირდება
        new_badges.append("პირველი ნაბიჯი")

  
    if "სწრაფი მოაზროვნე" not in current_badges:  
        has_fast_game = any(
            s.get("correctCount", 0) >= 20
            for s in all_scores
        )
        if has_fast_game:
            new_badges.append("სწრაფი მოაზროვნე")

    if "კუნძულის ოსტატი" not in current_badges:  
        islands = ["castle", "jungle", "labyrinth"]
        for island in islands:
            island_scores = [
                s for s in all_scores
                if s.get("island") == island
            ]
            if len(island_scores) >= 5 and all(
                s.get("stars") == 3
                for s in island_scores
            ):
                new_badges.append("სრული სიზუსტე")
                break

    if "ჩემპიონი" not in current_badges:   #(leaderboard-ის ტოპ 3ში მოხვედრა)
        if user_place is not None and user_place <= 3:
            new_badges.append("ჩემპიონი")

    return new_badges