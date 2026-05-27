import { useEffect, useRef, useState } from 'react'
import { useParams } from 'react-router-dom'
import { api } from '../api'
import CourtVisual from '../components/CourtVisual'

const EVENT_STYLE = {
  '2pt_made':    'border-l-green-500 bg-green-950/30',
  '3pt_made':    'border-l-green-400 bg-green-900/30',
  'ft_made':     'border-l-blue-400 bg-blue-950/30',
  '2pt_missed':  'border-l-gray-600',
  '3pt_missed':  'border-l-gray-600',
  'ft_missed':   'border-l-gray-600',
  'turnover':    'border-l-orange-500 bg-orange-950/30',
  'steal':       'border-l-orange-400 bg-orange-950/30',
  'block':       'border-l-purple-500 bg-purple-950/30',
  'off_reb':     'border-l-blue-400',
  'def_reb':     'border-l-gray-500',
  'foul':        'border-l-yellow-500 bg-yellow-950/20',
  'quarter_start':'border-l-accent bg-card font-bold text-center',
  'quarter_end': 'border-l-accent bg-card font-bold text-center',
}

function fmtTime(secs) {
  const m = Math.floor(secs / 60)
  const s = Math.floor(secs % 60)
  return `${m}:${s.toString().padStart(2, '0')}`
}

export default function MatchView() {
  const { id } = useParams()
  const [game, setGame] = useState(null)
  const [log, setLog] = useState([])
  const [cursor, setCursor] = useState(0)
  const [playing, setPlaying] = useState(false)
  const [simulating, setSimulating] = useState(false)
  const [speed, setSpeed] = useState(200)
  const logRef = useRef(null)
  const intervalRef = useRef(null)

  const loadGame = async () => {
    const g = await api.getGame(id)
    setGame(g)
    if (g.status === 'completed') {
      const parsed = typeof g.game_log === 'string' ? JSON.parse(g.game_log) : g.game_log
      setLog(parsed)
      setCursor(parsed.length)
    }
  }

  useEffect(() => { loadGame() }, [id])

  // Auto-scroll log
  useEffect(() => {
    if (logRef.current) {
      logRef.current.scrollTop = logRef.current.scrollHeight
    }
  }, [cursor])

  // Playback
  useEffect(() => {
    if (playing && cursor < log.length) {
      intervalRef.current = setTimeout(() => setCursor(c => c + 1), speed)
    } else {
      setPlaying(false)
    }
    return () => clearTimeout(intervalRef.current)
  }, [playing, cursor, log.length, speed])

  const handleSimulate = async () => {
    setSimulating(true)
    try {
      await api.simulateGame(id)
      await loadGame()
    } catch (e) {
      alert(e.message)
    } finally {
      setSimulating(false)
    }
  }

  const handleReplay = () => {
    setCursor(0)
    setTimeout(() => setPlaying(true), 100)
  }

  if (!game) return <div className="p-8 text-gray-400">로딩 중...</div>

  const visibleLog = log.slice(0, cursor)
  const currentEvent = visibleLog[visibleLog.length - 1] || null
  const liveScore = currentEvent
    ? { home: currentEvent.home_score, away: currentEvent.away_score }
    : { home: 0, away: 0 }

  // Quarter scores from game data (after full load)
  const quarterScores = {}
  log.forEach(e => {
    if (e.event_type === 'quarter_end') {
      quarterScores[e.quarter] = { home: e.home_score, away: e.away_score }
    }
  })

  // Box score
  const playerStatMap = {}
  if (game.player_stats) {
    game.player_stats.forEach(s => {
      playerStatMap[s.player_id] = s
    })
  }

  const homePlayers = game.home_team ? [] : []
  const awayPlayers = game.away_team ? [] : []

  return (
    <div className="max-w-7xl mx-auto p-4 space-y-4">
      {/* Scoreboard */}
      <div className="bg-card border border-border rounded-lg p-4">
        <div className="flex items-center justify-center gap-6">
          <div className="text-right flex-1">
            <div className="flex items-center justify-end gap-2">
              <span
                className="w-4 h-4 rounded-full"
                style={{ background: game.home_team?.primary_color }}
              />
              <span className="text-lg font-bold text-white">{game.home_team?.name}</span>
            </div>
            <div className="text-xs text-gray-400 mt-0.5">홈</div>
          </div>

          <div className="text-center">
            <div className="text-4xl font-black tabular-nums">
              <span className={game.status === 'completed' && liveScore.home > liveScore.away ? 'text-green-400' : 'text-white'}>
                {liveScore.home}
              </span>
              <span className="text-gray-500 mx-2">-</span>
              <span className={game.status === 'completed' && liveScore.away > liveScore.home ? 'text-green-400' : 'text-white'}>
                {liveScore.away}
              </span>
            </div>
            <div className="text-xs text-gray-400 mt-1">
              {game.status === 'completed'
                ? currentEvent
                  ? `${currentEvent.quarter}쿼터 ${fmtTime(currentEvent.time_left)}`
                  : '경기 종료'
                : '예정'}
            </div>
            {/* Quarter breakdown */}
            {Object.keys(quarterScores).length > 0 && (
              <div className="flex gap-2 justify-center mt-2 text-xs text-gray-500">
                {[1, 2, 3, 4].map(q => {
                  const prev = q > 1 ? quarterScores[q - 1] : { home: 0, away: 0 }
                  const curr = quarterScores[q]
                  if (!curr) return null
                  return (
                    <span key={q} className="border border-border rounded px-1.5 py-0.5">
                      Q{q}: {curr.home - (prev?.home || 0)}-{curr.away - (prev?.away || 0)}
                    </span>
                  )
                })}
              </div>
            )}
          </div>

          <div className="text-left flex-1">
            <div className="flex items-center gap-2">
              <span
                className="w-4 h-4 rounded-full"
                style={{ background: game.away_team?.primary_color }}
              />
              <span className="text-lg font-bold text-white">{game.away_team?.name}</span>
            </div>
            <div className="text-xs text-gray-400 mt-0.5">원정</div>
          </div>
        </div>
      </div>

      {/* Simulate button */}
      {game.status === 'scheduled' && (
        <div className="flex justify-center">
          <button
            onClick={handleSimulate}
            disabled={simulating}
            className="bg-accent hover:bg-orange-600 disabled:opacity-50 text-white px-8 py-3 rounded-lg font-bold text-lg transition-colors"
          >
            {simulating ? '시뮬레이션 중...' : '경기 시뮬레이션 시작 🏀'}
          </button>
        </div>
      )}

      {/* 2D View + Log */}
      {game.status === 'completed' && log.length > 0 && (
        <>
          {/* Controls */}
          <div className="flex items-center gap-3">
            <button
              onClick={handleReplay}
              className="bg-border hover:bg-gray-600 text-white px-3 py-1.5 rounded text-sm"
            >
              ⏮ 다시보기
            </button>
            <button
              onClick={() => setPlaying(p => !p)}
              className="bg-accent hover:bg-orange-600 text-white px-3 py-1.5 rounded text-sm"
            >
              {playing ? '⏸ 일시정지' : '▶ 재생'}
            </button>
            <button
              onClick={() => setCursor(log.length)}
              className="bg-border hover:bg-gray-600 text-white px-3 py-1.5 rounded text-sm"
            >
              ⏭ 끝으로
            </button>
            <div className="flex items-center gap-2 ml-2 text-xs text-gray-400">
              속도:
              {[500, 200, 80, 30].map(s => (
                <button
                  key={s}
                  onClick={() => setSpeed(s)}
                  className={`px-2 py-0.5 rounded ${speed === s ? 'bg-accent text-white' : 'bg-border text-gray-300'}`}
                >
                  {s === 500 ? '느림' : s === 200 ? '보통' : s === 80 ? '빠름' : '초고속'}
                </button>
              ))}
            </div>
            <span className="ml-auto text-xs text-gray-500">
              {cursor}/{log.length} 이벤트
            </span>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-5 gap-4">
            {/* Court visual */}
            <div className="lg:col-span-2 bg-card border border-border rounded-lg p-4">
              <h3 className="text-sm font-semibold text-accent mb-3">2D 코트 뷰</h3>
              <CourtVisual
                activeZone={currentEvent?.zone}
                eventType={currentEvent?.event_type}
                attackerName={currentEvent?.primary}
                defenderName={currentEvent?.secondary}
              />
              {currentEvent && (
                <div className="mt-3 text-center text-sm text-gray-300 bg-border rounded px-3 py-2">
                  {currentEvent.description}
                </div>
              )}
            </div>

            {/* Play-by-play */}
            <div className="lg:col-span-3 bg-card border border-border rounded-lg p-4 flex flex-col">
              <h3 className="text-sm font-semibold text-accent mb-3">플레이-바이-플레이</h3>
              <div
                ref={logRef}
                className="flex-1 overflow-y-auto space-y-1 max-h-80"
                style={{ minHeight: '280px' }}
              >
                {visibleLog.map((ev, i) => {
                  const isBreak = ev.event_type === 'quarter_start' || ev.event_type === 'quarter_end'
                  return (
                    <div
                      key={i}
                      className={`text-xs border-l-2 pl-2 py-1 ${EVENT_STYLE[ev.event_type] || 'border-l-gray-600'} ${isBreak ? 'py-2 text-center text-gray-300' : ''}`}
                    >
                      {!isBreak && (
                        <span className="text-gray-600 mr-1">
                          Q{ev.quarter} {fmtTime(ev.time_left)}
                        </span>
                      )}
                      <span className={isBreak ? 'font-bold text-accent' : ''}>
                        {ev.description}
                      </span>
                      {!isBreak && (
                        <span className="text-gray-500 ml-2 float-right tabular-nums">
                          {ev.home_score}-{ev.away_score}
                        </span>
                      )}
                    </div>
                  )
                })}
              </div>
            </div>
          </div>

          {/* Box score */}
          {game.player_stats && game.player_stats.length > 0 && (
            <div className="bg-card border border-border rounded-lg p-4">
              <h3 className="text-sm font-semibold text-accent mb-3">박스 스코어</h3>
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                {[
                  { team: game.home_team, isHome: true },
                  { team: game.away_team, isHome: false },
                ].map(({ team, isHome }) => {
                  const teamStats = game.player_stats
                    .filter(s => s.team_id === team.id)
                    .sort((a, b) => b.pts - a.pts)
                  return (
                    <div key={team.id}>
                      <div className="flex items-center gap-2 mb-2">
                        <span
                          className="w-3 h-3 rounded-full"
                          style={{ background: team.primary_color }}
                        />
                        <span className="font-medium text-sm text-white">{team.name}</span>
                      </div>
                      <table className="w-full text-xs">
                        <thead>
                          <tr className="text-gray-500">
                            <th className="text-left pb-1">선수</th>
                            <th className="text-right pb-1">득점</th>
                            <th className="text-right pb-1">리바</th>
                            <th className="text-right pb-1">어시</th>
                            <th className="text-right pb-1">스틸</th>
                            <th className="text-right pb-1">블록</th>
                            <th className="text-right pb-1">FG</th>
                            <th className="text-right pb-1">분</th>
                          </tr>
                        </thead>
                        <tbody>
                          {teamStats.map(s => (
                            <tr key={s.player_id} className="border-t border-border">
                              <td className="py-0.5 text-gray-300">
                                {s.player_name || `#${s.player_id}`}
                              </td>
                              <td className="py-0.5 text-right font-medium text-accent">{s.pts}</td>
                              <td className="py-0.5 text-right text-gray-400">{s.reb}</td>
                              <td className="py-0.5 text-right text-gray-400">{s.ast}</td>
                              <td className="py-0.5 text-right text-gray-400">{s.stl}</td>
                              <td className="py-0.5 text-right text-gray-400">{s.blk}</td>
                              <td className="py-0.5 text-right text-gray-400">
                                {s.fgm}/{s.fga}
                              </td>
                              <td className="py-0.5 text-right text-gray-400">{Math.round(s.minutes)}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )
                })}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  )
}
