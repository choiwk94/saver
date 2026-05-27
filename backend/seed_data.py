import random

TEAMS = [
    {"name": "서울 삼성 썬더스", "city": "서울", "arena": "잠실실내체육관", "primary_color": "#1428A0"},
    {"name": "원주 DB 프로미",    "city": "원주", "arena": "원주종합체육관", "primary_color": "#0033A0"},
    {"name": "수원 KT 소닉붐",    "city": "수원", "arena": "수원KT체육관",   "primary_color": "#E30016"},
    {"name": "울산 현대모비스 피버스", "city": "울산", "arena": "동천체육관", "primary_color": "#003087"},
    {"name": "대구 한국가스공사 페가수스", "city": "대구", "arena": "계명대학교 성서체육관", "primary_color": "#00538C"},
    {"name": "고양 소노 스카이거너스", "city": "고양", "arena": "고양체육관", "primary_color": "#00205B"},
    {"name": "전주 KCC 이지스",   "city": "전주", "arena": "전주실내체육관", "primary_color": "#6F2633"},
    {"name": "창원 LG 세이커스",  "city": "창원", "arena": "창원실내체육관", "primary_color": "#A50034"},
    {"name": "서울 SK 나이츠",    "city": "서울", "arena": "잠실학생체육관", "primary_color": "#E31837"},
    {"name": "고양 오리온 오리온스", "city": "고양", "arena": "고양종합체육관", "primary_color": "#F0780A"},
]

SURNAMES = ["김", "이", "박", "최", "정", "강", "조", "윤", "장", "임", "한", "오", "서", "신", "권"]
GIVEN_NAMES = [
    "민준", "준호", "서준", "도윤", "시우", "주원", "하준", "지호", "지후", "준서",
    "현우", "지훈", "성민", "태양", "재원", "동현", "상민", "민혁", "준영", "태민",
    "재민", "성준", "준혁", "동훈", "민성", "재호", "성호", "태준", "민재", "준민",
]

POSITION_CONFIGS = {
    "PG": {
        "ball_handling": (72, 90), "passing": (70, 88), "three_pt": (52, 75),
        "inside": (28, 52), "mid_range": (45, 68), "defense": (45, 68),
        "rebound": (32, 52), "athleticism": (68, 88), "stamina": (72, 88),
    },
    "SG": {
        "ball_handling": (58, 78), "passing": (45, 65), "three_pt": (62, 82),
        "inside": (40, 62), "mid_range": (62, 80), "defense": (48, 68),
        "rebound": (38, 58), "athleticism": (62, 80), "stamina": (68, 85),
    },
    "SF": {
        "ball_handling": (48, 68), "passing": (45, 65), "three_pt": (50, 72),
        "inside": (55, 75), "mid_range": (58, 78), "defense": (55, 75),
        "rebound": (55, 75), "athleticism": (62, 80), "stamina": (65, 82),
    },
    "PF": {
        "ball_handling": (32, 55), "passing": (35, 55), "three_pt": (25, 52),
        "inside": (68, 85), "mid_range": (42, 65), "defense": (62, 80),
        "rebound": (68, 85), "athleticism": (55, 75), "stamina": (65, 82),
    },
    "C": {
        "ball_handling": (22, 45), "passing": (28, 48), "three_pt": (18, 38),
        "inside": (72, 90), "mid_range": (30, 52), "defense": (65, 85),
        "rebound": (75, 90), "athleticism": (48, 68), "stamina": (65, 80),
    },
}

OVERALL_WEIGHTS = {
    "PG": {"passing": 0.20, "ball_handling": 0.20, "three_pt": 0.15, "defense": 0.15,
           "athleticism": 0.15, "stamina": 0.10, "inside": 0.05},
    "SG": {"three_pt": 0.25, "mid_range": 0.20, "ball_handling": 0.15, "defense": 0.15,
           "athleticism": 0.10, "inside": 0.10, "passing": 0.05},
    "SF": {"inside": 0.20, "three_pt": 0.15, "mid_range": 0.15, "defense": 0.20,
           "rebound": 0.15, "athleticism": 0.10, "passing": 0.05},
    "PF": {"inside": 0.30, "rebound": 0.25, "defense": 0.20, "athleticism": 0.10,
           "mid_range": 0.10, "passing": 0.05},
    "C":  {"inside": 0.30, "rebound": 0.30, "defense": 0.25, "athleticism": 0.08, "mid_range": 0.07},
}

LINEUP = ["PG", "PG", "SG", "SG", "SF", "SF", "SF", "PF", "PF", "C", "C", "C"]


def calc_overall(attrs: dict, pos: str) -> int:
    weights = OVERALL_WEIGHTS[pos]
    total = sum(attrs.get(k, 50) * w for k, w in weights.items())
    return max(1, min(99, round(total)))


def rand_attr(lo: int, hi: int) -> int:
    return random.randint(lo, hi)


def generate_players(team_idx: int):
    used_names = set()
    used_jerseys = set()
    players = []

    for jersey_num, pos in enumerate(LINEUP, start=1):
        cfg = POSITION_CONFIGS[pos]
        attrs = {k: rand_attr(lo, hi) for k, (lo, hi) in cfg.items()}

        overall = calc_overall(attrs, pos)
        age = random.randint(20, 33)

        # Unique name
        for _ in range(50):
            name = random.choice(SURNAMES) + random.choice(GIVEN_NAMES)
            if name not in used_names:
                used_names.add(name)
                break

        # Unique jersey number
        jersey = jersey_num
        while jersey in used_jerseys:
            jersey = random.randint(1, 55)
        used_jerseys.add(jersey)

        players.append({
            "position": pos,
            "name": name,
            "age": age,
            "jersey_number": jersey,
            "overall": overall,
            **attrs,
        })

    return players


def generate_schedule(team_ids: list, season_id: int):
    """Round-robin double schedule (home + away vs each opponent)."""
    games = []
    n = len(team_ids)
    round_num = 1

    # Single round-robin first
    schedule = []
    teams = list(team_ids)
    if n % 2 == 1:
        teams.append(None)  # bye

    half = len(teams) // 2
    for r in range(len(teams) - 1):
        round_pairs = []
        for i in range(half):
            home = teams[i]
            away = teams[len(teams) - 1 - i]
            if home is not None and away is not None:
                round_pairs.append((home, away))
        schedule.append(round_pairs)
        teams = [teams[0]] + [teams[-1]] + teams[1:-1]

    # Double round-robin (swap home/away for second half)
    for i, rnd in enumerate(schedule):
        for home, away in rnd:
            games.append({
                "season_id": season_id,
                "round": i + 1,
                "home_team_id": home,
                "away_team_id": away,
            })

    for i, rnd in enumerate(schedule):
        for home, away in rnd:
            games.append({
                "season_id": season_id,
                "round": len(schedule) + i + 1,
                "home_team_id": away,
                "away_team_id": home,
            })

    return games
