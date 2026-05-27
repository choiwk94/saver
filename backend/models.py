from sqlalchemy import Column, Integer, String, Float, ForeignKey, Text, DateTime
from sqlalchemy.orm import relationship
from database import Base
import datetime


class Season(Base):
    __tablename__ = "seasons"
    id = Column(Integer, primary_key=True, index=True)
    year = Column(Integer, nullable=False)
    status = Column(String, default="active")  # active / completed
    current_round = Column(Integer, default=1)
    games = relationship("Game", back_populates="season")


class Team(Base):
    __tablename__ = "teams"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    city = Column(String, nullable=False)
    arena = Column(String, nullable=False)
    primary_color = Column(String, default="#1428A0")
    wins = Column(Integer, default=0)
    losses = Column(Integer, default=0)
    points_for = Column(Integer, default=0)
    points_against = Column(Integer, default=0)

    players = relationship("Player", back_populates="team")
    home_games = relationship("Game", back_populates="home_team", foreign_keys="Game.home_team_id")
    away_games = relationship("Game", back_populates="away_team", foreign_keys="Game.away_team_id")


class Player(Base):
    __tablename__ = "players"
    id = Column(Integer, primary_key=True, index=True)
    team_id = Column(Integer, ForeignKey("teams.id"))
    name = Column(String, nullable=False)
    position = Column(String, nullable=False)  # PG / SG / SF / PF / C
    age = Column(Integer, nullable=False)
    jersey_number = Column(Integer, nullable=False)
    nationality = Column(String, default="KOR")

    # Attributes (1-100)
    inside = Column(Integer, default=50)
    mid_range = Column(Integer, default=50)
    three_pt = Column(Integer, default=50)
    ball_handling = Column(Integer, default=50)
    passing = Column(Integer, default=50)
    defense = Column(Integer, default=50)
    rebound = Column(Integer, default=50)
    athleticism = Column(Integer, default=50)
    stamina = Column(Integer, default=50)
    overall = Column(Integer, default=50)

    # Season averages
    games_played = Column(Integer, default=0)
    pts_avg = Column(Float, default=0.0)
    reb_avg = Column(Float, default=0.0)
    ast_avg = Column(Float, default=0.0)
    stl_avg = Column(Float, default=0.0)
    blk_avg = Column(Float, default=0.0)
    fg_pct = Column(Float, default=0.0)
    three_pct = Column(Float, default=0.0)

    team = relationship("Team", back_populates="players")
    game_stats = relationship("PlayerGameStat", back_populates="player")


class Game(Base):
    __tablename__ = "games"
    id = Column(Integer, primary_key=True, index=True)
    season_id = Column(Integer, ForeignKey("seasons.id"))
    round = Column(Integer, nullable=False)
    home_team_id = Column(Integer, ForeignKey("teams.id"))
    away_team_id = Column(Integer, ForeignKey("teams.id"))
    home_score = Column(Integer, default=0)
    away_score = Column(Integer, default=0)
    status = Column(String, default="scheduled")  # scheduled / completed
    game_log = Column(Text, default="[]")  # JSON list of events
    played_at = Column(DateTime, nullable=True)

    season = relationship("Season", back_populates="games")
    home_team = relationship("Team", back_populates="home_games", foreign_keys=[home_team_id])
    away_team = relationship("Team", back_populates="away_games", foreign_keys=[away_team_id])
    player_stats = relationship("PlayerGameStat", back_populates="game")


class PlayerGameStat(Base):
    __tablename__ = "player_game_stats"
    id = Column(Integer, primary_key=True, index=True)
    game_id = Column(Integer, ForeignKey("games.id"))
    player_id = Column(Integer, ForeignKey("players.id"))
    team_id = Column(Integer, ForeignKey("teams.id"))
    pts = Column(Integer, default=0)
    reb = Column(Integer, default=0)
    ast = Column(Integer, default=0)
    stl = Column(Integer, default=0)
    blk = Column(Integer, default=0)
    to_count = Column(Integer, default=0)
    fgm = Column(Integer, default=0)
    fga = Column(Integer, default=0)
    tpm = Column(Integer, default=0)
    tpa = Column(Integer, default=0)
    ftm = Column(Integer, default=0)
    fta = Column(Integer, default=0)
    minutes = Column(Float, default=0.0)

    game = relationship("Game", back_populates="player_stats")
    player = relationship("Player", back_populates="game_stats")
