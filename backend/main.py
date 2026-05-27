import json
import datetime
from typing import List, Optional

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

import models
import schemas
import seed_data as sd
from database import engine, get_db, SessionLocal
from simulation.game_engine import simulate_game

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="KBL Manager API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def auto_seed():
    db = SessionLocal()
    try:
        if db.query(models.Team).count() == 0:
            _init_season(db)
    finally:
        db.close()


def _init_season(db: Session):
    season = models.Season(year=2025, status="active", current_round=1)
    db.add(season)
    db.flush()

    team_ids = []
    for t in sd.TEAMS:
        team = models.Team(**t)
        db.add(team)
        db.flush()
        team_ids.append(team.id)
        for p in sd.generate_players(team.id):
            player = models.Player(team_id=team.id, **p)
            db.add(player)

    games = sd.generate_schedule(team_ids, season.id)
    for g in games:
        db.add(models.Game(**g))

    db.commit()


@app.on_event("startup")
def startup_event():
    auto_seed()


# ─── Season ───────────────────────────────────────────────────────────────────

@app.get("/api/season/current", response_model=schemas.SeasonSchema)
def get_current_season(db: Session = Depends(get_db)):
    season = db.query(models.Season).filter(models.Season.status == "active").first()
    if not season:
        raise HTTPException(status_code=404, detail="활성 시즌 없음")
    return season


@app.post("/api/season/init", response_model=schemas.SeasonSchema)
def init_season(db: Session = Depends(get_db)):
    existing = db.query(models.Season).filter(models.Season.status == "active").first()
    if existing:
        raise HTTPException(status_code=400, detail="이미 활성 시즌이 있습니다")
    _init_season(db)
    return db.query(models.Season).filter(models.Season.status == "active").first()


# ─── Standings ────────────────────────────────────────────────────────────────

@app.get("/api/standings", response_model=List[schemas.StandingRow])
def get_standings(db: Session = Depends(get_db)):
    teams = (
        db.query(models.Team)
        .order_by(models.Team.wins.desc(), models.Team.losses.asc())
        .all()
    )
    rows = []
    for rank, team in enumerate(teams, start=1):
        total = team.wins + team.losses
        win_pct = team.wins / total if total > 0 else 0.0
        games = team.wins + team.losses or 1
        pts_diff = (team.points_for - team.points_against) / games
        rows.append(schemas.StandingRow(
            rank=rank,
            team=schemas.TeamBase.model_validate(team),
            win_pct=round(win_pct, 3),
            pts_diff=round(pts_diff, 1),
        ))
    return rows


# ─── Teams ────────────────────────────────────────────────────────────────────

@app.get("/api/teams", response_model=List[schemas.TeamBase])
def list_teams(db: Session = Depends(get_db)):
    return db.query(models.Team).all()


@app.get("/api/teams/{team_id}", response_model=schemas.TeamWithRoster)
def get_team(team_id: int, db: Session = Depends(get_db)):
    team = db.query(models.Team).filter(models.Team.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="팀을 찾을 수 없습니다")
    return team


# ─── Games ────────────────────────────────────────────────────────────────────

@app.get("/api/games", response_model=List[schemas.GameWithTeams])
def list_games(status: Optional[str] = None, limit: int = 20, db: Session = Depends(get_db)):
    q = db.query(models.Game)
    if status:
        q = q.filter(models.Game.status == status)
    return q.order_by(models.Game.round, models.Game.id).limit(limit).all()


@app.get("/api/games/{game_id}", response_model=schemas.GameDetail)
def get_game(game_id: int, db: Session = Depends(get_db)):
    game = db.query(models.Game).filter(models.Game.id == game_id).first()
    if not game:
        raise HTTPException(status_code=404, detail="경기를 찾을 수 없습니다")
    # Enrich player stats with names
    result = schemas.GameDetail.model_validate(game)
    player_ids = [s.player_id for s in game.player_stats]
    players = db.query(models.Player).filter(models.Player.id.in_(player_ids)).all()
    name_map = {p.id: (p.name, p.position) for p in players}
    enriched = []
    for s in result.player_stats:
        name, pos = name_map.get(s.player_id, ("?", "?"))
        enriched.append(s.model_copy(update={"player_name": name, "player_position": pos}))
    result = result.model_copy(update={"player_stats": enriched})
    return result


@app.post("/api/games/{game_id}/simulate")
def simulate_single_game(game_id: int, db: Session = Depends(get_db)):
    game = db.query(models.Game).filter(models.Game.id == game_id).first()
    if not game:
        raise HTTPException(status_code=404, detail="경기를 찾을 수 없습니다")
    if game.status == "completed":
        raise HTTPException(status_code=400, detail="이미 완료된 경기입니다")

    home_team = db.query(models.Team).filter(models.Team.id == game.home_team_id).first()
    away_team = db.query(models.Team).filter(models.Team.id == game.away_team_id).first()
    home_players = db.query(models.Player).filter(models.Player.team_id == home_team.id).all()
    away_players = db.query(models.Player).filter(models.Player.team_id == away_team.id).all()

    def team_dict(t): return {"id": t.id, "name": t.name}
    def player_dict(p): return {
        "id": p.id, "name": p.name, "position": p.position,
        "inside": p.inside, "mid_range": p.mid_range, "three_pt": p.three_pt,
        "ball_handling": p.ball_handling, "passing": p.passing,
        "defense": p.defense, "rebound": p.rebound,
        "athleticism": p.athleticism, "stamina": p.stamina,
    }

    result = simulate_game(
        team_dict(home_team), team_dict(away_team),
        [player_dict(p) for p in home_players],
        [player_dict(p) for p in away_players],
    )

    # Persist game result
    game.home_score = result["home_score"]
    game.away_score = result["away_score"]
    game.status = "completed"
    game.game_log = json.dumps(result["game_log"], ensure_ascii=False)
    game.played_at = datetime.datetime.utcnow()

    # Update team records
    if result["home_score"] > result["away_score"]:
        home_team.wins += 1
        away_team.losses += 1
    else:
        away_team.wins += 1
        home_team.losses += 1
    home_team.points_for += result["home_score"]
    home_team.points_against += result["away_score"]
    away_team.points_for += result["away_score"]
    away_team.points_against += result["home_score"]

    # Save player game stats and update averages
    all_stats = (
        [(p, s, home_team.id) for p, s in zip(home_players, result["home_player_stats"])] +
        [(p, s, away_team.id) for p, s in zip(away_players, result["away_player_stats"])]
    )
    for player, stats, team_id in all_stats:
        pgs = models.PlayerGameStat(
            game_id=game.id, player_id=player.id, team_id=team_id,
            **{k: v for k, v in stats.items() if k != "player_id"}
        )
        db.add(pgs)

        # Rolling average update
        n = player.games_played
        def upd(old, new): return round((old * n + new) / (n + 1), 1)
        player.pts_avg = upd(player.pts_avg, stats["pts"])
        player.reb_avg = upd(player.reb_avg, stats["reb"])
        player.ast_avg = upd(player.ast_avg, stats["ast"])
        player.stl_avg = upd(player.stl_avg, stats["stl"])
        player.blk_avg = upd(player.blk_avg, stats["blk"])
        if stats["fga"] > 0:
            new_fg = stats["fgm"] / stats["fga"]
            player.fg_pct = round((player.fg_pct * n + new_fg) / (n + 1), 3)
        if stats["tpa"] > 0:
            new_3p = stats["tpm"] / stats["tpa"]
            player.three_pct = round((player.three_pct * n + new_3p) / (n + 1), 3)
        player.games_played = n + 1

    # Advance season round if all games in this round are done
    season = db.query(models.Season).filter(models.Season.id == game.season_id).first()
    if season:
        remaining = (
            db.query(models.Game)
            .filter(models.Game.season_id == season.id,
                    models.Game.round == game.round,
                    models.Game.status == "scheduled",
                    models.Game.id != game.id)
            .count()
        )
        if remaining == 0:
            next_round = db.query(models.Game).filter(
                models.Game.season_id == season.id,
                models.Game.round == season.current_round + 1,
            ).first()
            if next_round:
                season.current_round += 1

    db.commit()
    return {"ok": True, "home_score": game.home_score, "away_score": game.away_score}


@app.post("/api/games/simulate-round")
def simulate_round(db: Session = Depends(get_db)):
    season = db.query(models.Season).filter(models.Season.status == "active").first()
    if not season:
        raise HTTPException(status_code=404, detail="활성 시즌 없음")

    games = (
        db.query(models.Game)
        .filter(models.Game.season_id == season.id,
                models.Game.round == season.current_round,
                models.Game.status == "scheduled")
        .all()
    )
    results = []
    for game in games:
        r = simulate_single_game(game.id, db)
        results.append(r)

    return {"ok": True, "simulated": len(results)}
