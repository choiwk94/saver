import random
import math
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any


@dataclass
class PlayerState:
    id: int
    name: str
    position: str
    inside: int
    mid_range: int
    three_pt: int
    ball_handling: int
    passing: int
    defense: int
    rebound: int
    athleticism: int
    stamina: int
    stamina_cur: float = 100.0
    pts: int = 0
    reb: int = 0
    ast: int = 0
    stl: int = 0
    blk: int = 0
    to_count: int = 0
    fgm: int = 0
    fga: int = 0
    tpm: int = 0
    tpa: int = 0
    ftm: int = 0
    fta: int = 0
    minutes: float = 0.0
    on_court: bool = False

    def stamina_factor(self) -> float:
        return 0.7 + 0.3 * (self.stamina_cur / 100.0)

    def effective(self, attr: str) -> float:
        base = getattr(self, attr)
        return base * self.stamina_factor()


@dataclass
class TeamState:
    team_id: int
    team_name: str
    players: List[PlayerState]
    score: int = 0
    quarter_scores: List[int] = field(default_factory=lambda: [0, 0, 0, 0])

    def starters(self) -> List[PlayerState]:
        return [p for p in self.players if p.on_court]

    def bench(self) -> List[PlayerState]:
        return [p for p in self.players if not p.on_court]


ZONES = {
    "paint": "골밑",
    "elbow": "엘보우",
    "mid": "중거리",
    "corner3": "코너",
    "top3": "정면",
    "ft": "자유투",
}

ACTION_TEMPLATES = {
    "2pt_made": [
        "{player}, {zone} 슛 성공! (+2)",
        "{player}, 환상적인 {zone} 레이업! (+2)",
        "{player}, {zone} 점프슛 적중! (+2)",
    ],
    "3pt_made": [
        "{player}, {zone} 3점 슛 적중! (+3)",
        "{player}, 3점 슛 성공! 흔들림 없는 슛! (+3)",
        "{player}, 뒤로 물러서며 {zone} 3점! (+3)",
    ],
    "2pt_made_assist": [
        "{player}, {zone} 슛 성공! {assist} 어시스트 (+2)",
        "{assist}의 패스를 받아 {player}, {zone} 마무리! (+2)",
    ],
    "3pt_made_assist": [
        "{assist}의 패스 → {player}, {zone} 3점! (+3)",
        "{player}, {zone} 3점! {assist}의 찰진 어시스트! (+3)",
    ],
    "2pt_missed": [
        "{player}, {zone} 슛 실패.",
        "{player}, {zone} 점프슛 빗나갔다.",
    ],
    "3pt_missed": [
        "{player}, {zone} 3점 슛 실패.",
        "{player}, {zone} 3점 슛이 림을 외면했다.",
    ],
    "off_reb": [
        "{player}, 공격 리바운드! 기회 연장.",
        "{player}, 공격 리바운드 획득!",
    ],
    "def_reb": [
        "{player}, 수비 리바운드로 공격권 전환.",
        "{player}, 수비 리바운드 확보!",
    ],
    "turnover": [
        "{player}, 턴오버! 볼 소유권 상실.",
        "{player}, 실수! 상대팀 볼 소유.",
        "{player}, 드리블 실책.",
    ],
    "steal": [
        "{defender}, {player}에게서 스틸!",
        "{defender}, 날카로운 수비로 스틸 성공!",
    ],
    "block": [
        "{defender}, {player}의 슛을 블록!",
        "{defender}, 강력한 블록 샷!",
    ],
    "ft_made": [
        "{player}, 자유투 성공 (+1)",
    ],
    "ft_missed": [
        "{player}, 자유투 실패.",
    ],
    "foul": [
        "{defender}, 파울! {player} 자유투 획득.",
    ],
}


def pick(templates: List[str], **kwargs) -> str:
    return random.choice(templates).format(**kwargs)


def weighted_choice(players: List[PlayerState], weight_attr: str) -> PlayerState:
    weights = [max(1, getattr(p, weight_attr)) for p in players]
    return random.choices(players, weights=weights, k=1)[0]


def best_defender(attacker: PlayerState, defenders: List[PlayerState]) -> PlayerState:
    pos_map = {"PG": 0, "SG": 1, "SF": 2, "PF": 3, "C": 4}
    att_pos = pos_map.get(attacker.position, 2)
    best = min(defenders, key=lambda d: abs(pos_map.get(d.position, 2) - att_pos))
    return best


def select_starters(players: List[PlayerState]):
    positions = ["PG", "SG", "SF", "PF", "C"]
    starters = []
    used = set()
    for pos in positions:
        candidates = [p for p in players if p.position == pos and p.id not in used]
        if not candidates:
            candidates = [p for p in players if p.id not in used]
        if candidates:
            best = max(candidates, key=lambda p: p.inside + p.three_pt + p.mid_range)
            best.on_court = True
            starters.append(best)
            used.add(best.id)
    return starters


def rotate_players(team: TeamState, game_time_elapsed: float):
    """Simple rotation: sub out tired players every ~10 minutes."""
    if game_time_elapsed % 600 > 590:
        on = team.starters()
        off = team.bench()
        if off:
            tired = min(on, key=lambda p: p.stamina_cur)
            fresh = max(off, key=lambda p: p.stamina_cur)
            if tired.stamina_cur < 60:
                tired.on_court = False
                fresh.on_court = True


def drain_stamina(players: List[PlayerState], seconds: float):
    for p in players:
        if p.on_court:
            drain = seconds / 60 * (1.5 - p.stamina / 200)
            p.stamina_cur = max(0, p.stamina_cur - drain)
            p.minutes += seconds / 60


def simulate_free_throws(shooter: PlayerState, count: int, events: List[Dict], quarter: int,
                          time_left: float, home_score: int, away_score: int, is_home: bool, team_name: str):
    for _ in range(count):
        prob = 0.60 + shooter.three_pt * 0.002  # use three_pt as proxy for FT skill
        prob = min(0.92, prob)
        made = random.random() < prob
        shooter.fta += 1
        if made:
            shooter.ftm += 1
            shooter.pts += 1
            if is_home:
                home_score += 1
            else:
                away_score += 1
            desc = pick(ACTION_TEMPLATES["ft_made"], player=shooter.name)
        else:
            desc = pick(ACTION_TEMPLATES["ft_missed"], player=shooter.name)
        events.append({
            "quarter": quarter,
            "time_left": round(time_left, 1),
            "event_type": "ft_made" if made else "ft_missed",
            "team": team_name,
            "primary": shooter.name,
            "secondary": None,
            "description": desc,
            "home_score": home_score,
            "away_score": away_score,
            "zone": "ft",
        })
    return home_score, away_score


def simulate_possession(offense: TeamState, defense: TeamState, quarter: int,
                         time_left: float, events: List[Dict], home_is_offense: bool,
                         home_score: int, away_score: int) -> tuple:
    """Simulate a single possession. Returns (home_score, away_score, seconds_used)."""
    on_off = offense.starters()
    on_def = defense.starters()

    if not on_off or not on_def:
        return home_score, away_score, 12

    # 1. Ball handler selection (weighted by ball_handling)
    ball_handler = weighted_choice(on_off, "ball_handling")
    defender_on_ball = best_defender(ball_handler, on_def)

    # 2. Turnover check (steal check)
    to_prob = 0.14
    # Better ball handler → fewer TOs; better defender → more
    to_prob += (defender_on_ball.effective("defense") - ball_handler.effective("ball_handling")) * 0.0008
    to_prob = max(0.06, min(0.22, to_prob))

    steal_prob = to_prob * 0.45  # ~45% of TOs are steals
    seconds_used = random.randint(8, 22)

    if random.random() < to_prob:
        is_steal = random.random() < steal_prob
        ball_handler.to_count += 1
        if is_steal:
            thief = max(on_def, key=lambda p: p.defense)
            thief.stl += 1
            desc = pick(ACTION_TEMPLATES["steal"], defender=thief.name, player=ball_handler.name)
            etype = "steal"
        else:
            desc = pick(ACTION_TEMPLATES["turnover"], player=ball_handler.name)
            etype = "turnover"
        events.append({
            "quarter": quarter, "time_left": round(time_left, 1),
            "event_type": etype, "team": offense.team_name,
            "primary": ball_handler.name, "secondary": thief.name if is_steal else None,
            "description": desc,
            "home_score": home_score, "away_score": away_score, "zone": "mid",
        })
        return home_score, away_score, seconds_used

    # 3. Play type selection
    # Weight by player attributes + position tendency
    pos_weights = {
        "PG": {"drive": 0.35, "three": 0.20, "mid": 0.20, "post": 0.05, "pass_3": 0.20},
        "SG": {"drive": 0.20, "three": 0.35, "mid": 0.25, "post": 0.05, "pass_3": 0.15},
        "SF": {"drive": 0.20, "three": 0.25, "mid": 0.25, "post": 0.15, "pass_3": 0.15},
        "PF": {"drive": 0.10, "three": 0.10, "mid": 0.25, "post": 0.40, "pass_3": 0.15},
        "C":  {"drive": 0.10, "three": 0.05, "mid": 0.10, "post": 0.60, "pass_3": 0.15},
    }
    pw = pos_weights.get(ball_handler.position, pos_weights["SF"])
    play_types = list(pw.keys())
    play_weights = list(pw.values())
    play = random.choices(play_types, weights=play_weights, k=1)[0]

    # pass_3 = kick out to 3pt shooter
    if play == "pass_3":
        shooters_3 = sorted(on_off, key=lambda p: p.three_pt, reverse=True)
        shooter = shooters_3[0] if shooters_3 else ball_handler
        assister = ball_handler if shooter.id != ball_handler.id else None
        zone = random.choice(["corner3", "top3"])
        defender = best_defender(shooter, on_def)
        base_prob = 0.33 + (shooter.effective("three_pt") - 50) * 0.003
        base_prob -= (defender.effective("defense") - 50) * 0.002
        base_prob = max(0.18, min(0.52, base_prob))
        shooter.tpa += 1
        made = random.random() < base_prob
        if made:
            shooter.tpm += 1
            shooter.fgm += 1
            shooter.pts += 3
            if assister:
                assister.ast += 1
            if home_is_offense:
                home_score += 3
            else:
                away_score += 3
            template = "3pt_made_assist" if assister else "3pt_made"
            desc = pick(ACTION_TEMPLATES[template], player=shooter.name,
                        zone=ZONES[zone], assist=assister.name if assister else "")
            etype = "3pt_made"
        else:
            template = "3pt_missed"
            desc = pick(ACTION_TEMPLATES[template], player=shooter.name, zone=ZONES[zone])
            etype = "3pt_missed"
        shooter.fga += 1
        events.append({
            "quarter": quarter, "time_left": round(time_left, 1),
            "event_type": etype, "team": offense.team_name,
            "primary": shooter.name, "secondary": assister.name if assister else None,
            "description": desc,
            "home_score": home_score, "away_score": away_score, "zone": zone,
        })
        # Rebound on miss
        if not made:
            home_score, away_score = handle_rebound(
                offense, defense, events, quarter, time_left - 3,
                home_is_offense, home_score, away_score, zone
            )
        # Foul check
        if not made and random.random() < 0.08:
            home_score, away_score = handle_foul(
                shooter, defender, offense, defense, events, quarter, time_left - 4,
                home_is_offense, home_score, away_score, 3
            )
        return home_score, away_score, seconds_used

    if play == "drive":
        zone = "paint"
        shooter = ball_handler
        assister = None
        defender = defender_on_ball
        base_prob = 0.52 + (shooter.effective("athleticism") - 50) * 0.003
        base_prob -= (defender.effective("defense") - 50) * 0.002
        base_prob -= (defender.effective("athleticism") - 50) * 0.001
        base_prob = max(0.30, min(0.70, base_prob))
        # Block chance
        blockers = [p for p in on_def if p.position in ("PF", "C")]
        block_prob = 0.06
        if blockers:
            blocker = max(blockers, key=lambda p: p.athleticism)
            block_prob += (blocker.effective("athleticism") - 50) * 0.001
        if random.random() < block_prob:
            blocker = max(on_def, key=lambda p: p.athleticism)
            blocker.blk += 1
            desc = pick(ACTION_TEMPLATES["block"], defender=blocker.name, player=shooter.name)
            shooter.fga += 1
            events.append({
                "quarter": quarter, "time_left": round(time_left, 1),
                "event_type": "block", "team": offense.team_name,
                "primary": shooter.name, "secondary": blocker.name,
                "description": desc,
                "home_score": home_score, "away_score": away_score, "zone": zone,
            })
            home_score, away_score = handle_rebound(
                offense, defense, events, quarter, time_left - 2,
                home_is_offense, home_score, away_score, zone
            )
            return home_score, away_score, seconds_used

    elif play == "post":
        zone = "paint"
        post_players = [p for p in on_off if p.position in ("PF", "C")]
        shooter = max(post_players, key=lambda p: p.inside) if post_players else ball_handler
        defender = best_defender(shooter, on_def)
        base_prob = 0.50 + (shooter.effective("inside") - 50) * 0.003
        base_prob -= (defender.effective("defense") - 50) * 0.002
        base_prob = max(0.28, min(0.68, base_prob))
        assister = ball_handler if shooter.id != ball_handler.id and random.random() < 0.5 else None

    elif play == "mid":
        zone = random.choice(["elbow", "mid"])
        shooter = ball_handler
        defender = defender_on_ball
        base_prob = 0.42 + (shooter.effective("mid_range") - 50) * 0.003
        base_prob -= (defender.effective("defense") - 50) * 0.002
        base_prob = max(0.22, min(0.62, base_prob))
        assister = None

    elif play == "three":
        zone = random.choice(["corner3", "top3"])
        shooter = ball_handler
        defender = defender_on_ball
        base_prob = 0.33 + (shooter.effective("three_pt") - 50) * 0.003
        base_prob -= (defender.effective("defense") - 50) * 0.002
        base_prob = max(0.15, min(0.52, base_prob))
        assister = None
    else:
        zone = "mid"
        shooter = ball_handler
        defender = defender_on_ball
        base_prob = 0.45
        assister = None

    is_3 = play == "three" or zone in ("corner3", "top3")
    if is_3:
        shooter.tpa += 1
    shooter.fga += 1
    made = random.random() < base_prob

    if made:
        points = 3 if is_3 else 2
        if is_3:
            shooter.tpm += 1
        shooter.fgm += 1
        shooter.pts += points
        if assister:
            assister.ast += 1
        if home_is_offense:
            home_score += points
        else:
            away_score += points
        template = ("3pt_made_assist" if (is_3 and assister)
                    else "3pt_made" if is_3
                    else "2pt_made_assist" if assister
                    else "2pt_made")
        desc = pick(ACTION_TEMPLATES[template], player=shooter.name,
                    zone=ZONES[zone], assist=assister.name if assister else "")
        etype = "3pt_made" if is_3 else "2pt_made"
    else:
        template = "3pt_missed" if is_3 else "2pt_missed"
        desc = pick(ACTION_TEMPLATES[template], player=shooter.name, zone=ZONES[zone])
        etype = "3pt_missed" if is_3 else "2pt_missed"

    events.append({
        "quarter": quarter, "time_left": round(time_left, 1),
        "event_type": etype, "team": offense.team_name,
        "primary": shooter.name, "secondary": assister.name if assister else None,
        "description": desc,
        "home_score": home_score, "away_score": away_score, "zone": zone,
    })

    if not made:
        home_score, away_score = handle_rebound(
            offense, defense, events, quarter, time_left - 3,
            home_is_offense, home_score, away_score, zone
        )

    # Foul check on shot
    if not made and random.random() < 0.12:
        ft_count = 3 if is_3 else 2
        home_score, away_score = handle_foul(
            shooter, defender, offense, defense, events, quarter, time_left - 4,
            home_is_offense, home_score, away_score, ft_count
        )

    return home_score, away_score, seconds_used


def handle_rebound(offense: TeamState, defense: TeamState, events: List[Dict],
                   quarter: int, time_left: float, home_is_offense: bool,
                   home_score: int, away_score: int, zone: str) -> tuple:
    on_off = offense.starters()
    on_def = defense.starters()

    off_reb_weight = sum(p.rebound for p in on_off) / max(len(on_off), 1)
    def_reb_weight = sum(p.rebound for p in on_def) / max(len(on_def), 1)
    off_prob = 0.27 * (off_reb_weight / max(def_reb_weight, 1))
    off_prob = max(0.15, min(0.40, off_prob))

    if random.random() < off_prob:
        rebounder = weighted_choice(on_off, "rebound")
        rebounder.reb += 1
        desc = pick(ACTION_TEMPLATES["off_reb"], player=rebounder.name)
        etype = "off_reb"
        team_name = offense.team_name
    else:
        rebounder = weighted_choice(on_def, "rebound")
        rebounder.reb += 1
        desc = pick(ACTION_TEMPLATES["def_reb"], player=rebounder.name)
        etype = "def_reb"
        team_name = defense.team_name

    events.append({
        "quarter": quarter, "time_left": round(max(time_left, 0), 1),
        "event_type": etype, "team": team_name,
        "primary": rebounder.name, "secondary": None,
        "description": desc,
        "home_score": home_score, "away_score": away_score, "zone": zone,
    })
    return home_score, away_score


def handle_foul(fouled: PlayerState, fouler: PlayerState,
                offense: TeamState, defense: TeamState,
                events: List[Dict], quarter: int, time_left: float,
                home_is_offense: bool, home_score: int, away_score: int, ft_count: int) -> tuple:
    desc = pick(ACTION_TEMPLATES["foul"], defender=fouler.name, player=fouled.name)
    events.append({
        "quarter": quarter, "time_left": round(max(time_left, 0), 1),
        "event_type": "foul", "team": defense.team_name,
        "primary": fouled.name, "secondary": fouler.name,
        "description": desc,
        "home_score": home_score, "away_score": away_score, "zone": "ft",
    })
    home_score, away_score = simulate_free_throws(
        fouled, ft_count, events, quarter, max(time_left - 1, 0),
        home_score, away_score, home_is_offense, offense.team_name
    )
    return home_score, away_score


def simulate_game(home_team_data: Dict, away_team_data: Dict,
                  home_players_data: List[Dict], away_players_data: List[Dict]) -> Dict:
    """Main entry point. Returns simulation results dict."""

    def make_player(d: Dict) -> PlayerState:
        return PlayerState(
            id=d["id"], name=d["name"], position=d["position"],
            inside=d["inside"], mid_range=d["mid_range"], three_pt=d["three_pt"],
            ball_handling=d["ball_handling"], passing=d["passing"],
            defense=d["defense"], rebound=d["rebound"],
            athleticism=d["athleticism"], stamina=d["stamina"],
        )

    home_players = [make_player(p) for p in home_players_data]
    away_players = [make_player(p) for p in away_players_data]

    home = TeamState(team_id=home_team_data["id"], team_name=home_team_data["name"], players=home_players)
    away = TeamState(team_id=away_team_data["id"], team_name=away_team_data["name"], players=away_players)

    select_starters(home_players)
    select_starters(away_players)

    events: List[Dict] = []
    home_score = 0
    away_score = 0
    # Home court advantage: slight shooting/rebound buff applied via stamina boost
    for p in home_players:
        p.stamina_cur = min(100, p.stamina_cur + 5)

    home_ball = True  # alternating possessions

    QUARTER_SECONDS = 10 * 60  # 10-minute quarters (KBL)

    for quarter in range(1, 5):
        time_left = float(QUARTER_SECONDS)
        q_home_start = home_score
        q_away_start = away_score

        events.append({
            "quarter": quarter, "time_left": float(QUARTER_SECONDS),
            "event_type": "quarter_start", "team": "",
            "primary": "", "secondary": None,
            "description": f"--- {quarter}쿼터 시작 ---",
            "home_score": home_score, "away_score": away_score, "zone": "",
        })

        while time_left > 0:
            offense = home if home_ball else away
            defense = away if home_ball else home
            home_is_offense = home_ball

            hs, as_, secs = simulate_possession(
                offense, defense, quarter, time_left, events, home_is_offense,
                home_score, away_score
            )
            home_score = hs
            away_score = as_
            time_left = max(0, time_left - secs)

            drain_stamina(home_players, secs)
            drain_stamina(away_players, secs)
            rotate_players(home, (quarter - 1) * QUARTER_SECONDS + (QUARTER_SECONDS - time_left))
            rotate_players(away, (quarter - 1) * QUARTER_SECONDS + (QUARTER_SECONDS - time_left))

            home_ball = not home_ball

        home.quarter_scores[quarter - 1] = home_score - q_home_start
        away.quarter_scores[quarter - 1] = away_score - q_away_start

        events.append({
            "quarter": quarter, "time_left": 0,
            "event_type": "quarter_end", "team": "",
            "primary": "", "secondary": None,
            "description": f"--- {quarter}쿼터 종료 | {home.team_name} {home_score} - {away_score} {away.team_name} ---",
            "home_score": home_score, "away_score": away_score, "zone": "",
        })

    # Overtime if tied
    if home_score == away_score:
        home_ball = True
        time_left = 5 * 60  # 5-min OT
        events.append({
            "quarter": 5, "time_left": 300.0,
            "event_type": "quarter_start", "team": "",
            "primary": "", "secondary": None,
            "description": "--- 연장전 시작 ---",
            "home_score": home_score, "away_score": away_score, "zone": "",
        })
        while time_left > 0 and home_score == away_score:
            offense = home if home_ball else away
            defense = away if home_ball else home
            hs, as_, secs = simulate_possession(
                offense, defense, 5, time_left, events, home_ball, home_score, away_score
            )
            home_score, away_score = hs, as_
            time_left = max(0, time_left - secs)
            home_ball = not home_ball

    def player_stats(p: PlayerState) -> Dict:
        return {
            "player_id": p.id,
            "pts": p.pts, "reb": p.reb, "ast": p.ast,
            "stl": p.stl, "blk": p.blk, "to_count": p.to_count,
            "fgm": p.fgm, "fga": p.fga,
            "tpm": p.tpm, "tpa": p.tpa,
            "ftm": p.ftm, "fta": p.fta,
            "minutes": round(p.minutes, 1),
        }

    return {
        "home_score": home_score,
        "away_score": away_score,
        "home_quarter_scores": home.quarter_scores,
        "away_quarter_scores": away.quarter_scores,
        "game_log": events,
        "home_player_stats": [player_stats(p) for p in home_players],
        "away_player_stats": [player_stats(p) for p in away_players],
    }
