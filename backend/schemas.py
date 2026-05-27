from pydantic import BaseModel
from typing import Optional, List, Any
import datetime


class SeasonSchema(BaseModel):
    id: int
    year: int
    status: str
    current_round: int

    class Config:
        from_attributes = True


class TeamBase(BaseModel):
    id: int
    name: str
    city: str
    arena: str
    primary_color: str
    wins: int
    losses: int
    points_for: int
    points_against: int

    class Config:
        from_attributes = True


class PlayerBase(BaseModel):
    id: int
    team_id: int
    name: str
    position: str
    age: int
    jersey_number: int
    nationality: str
    inside: int
    mid_range: int
    three_pt: int
    ball_handling: int
    passing: int
    defense: int
    rebound: int
    athleticism: int
    stamina: int
    overall: int
    games_played: int
    pts_avg: float
    reb_avg: float
    ast_avg: float
    stl_avg: float
    blk_avg: float
    fg_pct: float
    three_pct: float

    class Config:
        from_attributes = True


class TeamWithRoster(TeamBase):
    players: List[PlayerBase] = []


class PlayerGameStatSchema(BaseModel):
    id: int
    game_id: int
    player_id: int
    team_id: int
    player_name: Optional[str] = None
    player_position: Optional[str] = None
    pts: int
    reb: int
    ast: int
    stl: int
    blk: int
    to_count: int
    fgm: int
    fga: int
    tpm: int
    tpa: int
    ftm: int
    fta: int
    minutes: float

    class Config:
        from_attributes = True


class GameBase(BaseModel):
    id: int
    season_id: int
    round: int
    home_team_id: int
    away_team_id: int
    home_score: int
    away_score: int
    status: str
    played_at: Optional[datetime.datetime]

    class Config:
        from_attributes = True


class GameWithTeams(GameBase):
    home_team: TeamBase
    away_team: TeamBase


class GameDetail(GameWithTeams):
    game_log: str
    player_stats: List[PlayerGameStatSchema] = []


class StandingRow(BaseModel):
    rank: int
    team: TeamBase
    win_pct: float
    pts_diff: float
