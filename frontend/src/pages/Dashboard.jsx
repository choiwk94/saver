import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api'

function Card({ children, className = '' }) {
  return (
    <div className={`bg-card border border-border rounded-lg p-4 ${className}`}>
      {children}
    </div>
  )
}

function TeamBadge({ color, name }) {
  return (
    <span className="flex items-center gap-1">
      <span className="w-3 h-3 rounded-full inline-block" style={{ background: color }} />
      <span>{name}</span>
    </span>
  )
}

export default function Dashboard() {
  const [season, setSeason] = useState(null)
  const [standings, setStandings] = useState([])
  const [upcoming, setUpcoming] = useState([])
  const [recent, setRecent] = useState([])
  const [loading, setLoading] = useState({})
  const navigate = useNavigate()

  const loadData = async () => {
    const [s, st, u, r] = await Promise.all([
      api.getSeason().catch(() => null),
      api.getStandings().catch(() => []),
      api.getGames({ status: 'scheduled', limit: 5 }),
      api.getGames({ status: 'completed', limit: 5 }),
    ])
    setSeason(s)
    setStandings(st)
    setUpcoming(u)
    setRecent(r)
  }

  useEffect(() => { loadData() }, [])

  const handleSimulate = async (gameId) => {
    setLoading(l => ({ ...l, [gameId]: true }))
    try {
      await api.simulateGame(gameId)
      await loadData()
    } catch (e) {
      alert(e.message)
    } finally {
      setLoading(l => ({ ...l, [gameId]: false }))
    }
  }

  const handleSimulateRound = async () => {
    try {
      const r = await api.simulateRound()
      alert(`${r.simulated}경기 시뮬레이션 완료!`)
      await loadData()
    } catch (e) {
      alert(e.message)
    }
  }

  return (
    <div className="max-w-7xl mx-auto p-4 space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">대시보드</h1>
          {season && (
            <p className="text-gray-400 text-sm mt-1">
              2025-26 KBL 시즌 · {season.current_round}라운드 진행 중
            </p>
          )}
        </div>
        <button
          onClick={handleSimulateRound}
          className="bg-accent hover:bg-orange-600 text-white px-4 py-2 rounded font-medium text-sm transition-colors"
        >
          이번 라운드 전체 시뮬레이션
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {/* Standings preview */}
        <Card className="lg:col-span-1">
          <h2 className="text-sm font-semibold text-accent uppercase tracking-wide mb-3">
            순위표 (상위 5팀)
          </h2>
          <table className="w-full text-sm">
            <thead>
              <tr className="text-gray-400 text-xs">
                <th className="text-left pb-1">#</th>
                <th className="text-left pb-1">팀</th>
                <th className="text-right pb-1">승</th>
                <th className="text-right pb-1">패</th>
                <th className="text-right pb-1">승률</th>
              </tr>
            </thead>
            <tbody>
              {standings.slice(0, 5).map((row) => (
                <tr
                  key={row.team.id}
                  className="border-t border-border cursor-pointer hover:bg-border transition-colors"
                  onClick={() => navigate(`/teams/${row.team.id}`)}
                >
                  <td className="py-1.5 pr-2 text-gray-400">{row.rank}</td>
                  <td className="py-1.5">
                    <TeamBadge color={row.team.primary_color} name={row.team.name.split(' ').slice(-1)[0]} />
                  </td>
                  <td className="py-1.5 text-right text-green-400">{row.team.wins}</td>
                  <td className="py-1.5 text-right text-red-400">{row.team.losses}</td>
                  <td className="py-1.5 text-right text-gray-300">{(row.win_pct * 100).toFixed(0)}%</td>
                </tr>
              ))}
            </tbody>
          </table>
          <button
            onClick={() => navigate('/standings')}
            className="mt-3 text-xs text-accent hover:text-orange-300"
          >
            전체 순위 보기 →
          </button>
        </Card>

        {/* Upcoming games */}
        <Card className="lg:col-span-2">
          <h2 className="text-sm font-semibold text-accent uppercase tracking-wide mb-3">
            예정 경기
          </h2>
          {upcoming.length === 0 ? (
            <p className="text-gray-500 text-sm">예정된 경기가 없습니다.</p>
          ) : (
            <div className="space-y-2">
              {upcoming.map((game) => (
                <div
                  key={game.id}
                  className="flex items-center justify-between border border-border rounded px-3 py-2"
                >
                  <div className="flex items-center gap-2 text-sm min-w-0">
                    <span className="text-gray-400 text-xs w-12 shrink-0">{game.round}R</span>
                    <TeamBadge color={game.home_team.primary_color} name={game.home_team.name.split(' ').slice(-1)[0]} />
                    <span className="text-gray-500">vs</span>
                    <TeamBadge color={game.away_team.primary_color} name={game.away_team.name.split(' ').slice(-1)[0]} />
                  </div>
                  <div className="flex gap-2 shrink-0">
                    <button
                      onClick={() => handleSimulate(game.id)}
                      disabled={loading[game.id]}
                      className="bg-accent hover:bg-orange-600 disabled:opacity-50 text-white text-xs px-3 py-1 rounded transition-colors"
                    >
                      {loading[game.id] ? '시뮬 중...' : '시뮬레이션'}
                    </button>
                    <button
                      onClick={() => navigate(`/games/${game.id}`)}
                      className="border border-border hover:border-accent text-gray-300 hover:text-white text-xs px-2 py-1 rounded transition-colors"
                    >
                      상세
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>

        {/* Recent results */}
        <Card className="lg:col-span-3">
          <h2 className="text-sm font-semibold text-accent uppercase tracking-wide mb-3">
            최근 경기 결과
          </h2>
          {recent.length === 0 ? (
            <p className="text-gray-500 text-sm">아직 완료된 경기가 없습니다.</p>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2">
              {recent.map((game) => {
                const homeWin = game.home_score > game.away_score
                return (
                  <div
                    key={game.id}
                    className="border border-border rounded px-3 py-2 cursor-pointer hover:border-accent transition-colors"
                    onClick={() => navigate(`/games/${game.id}`)}
                  >
                    <div className="flex items-center justify-between text-sm">
                      <span className={homeWin ? 'text-white font-semibold' : 'text-gray-400'}>
                        {game.home_team.name.split(' ').slice(-1)[0]}
                      </span>
                      <span className="text-lg font-bold">
                        <span className={homeWin ? 'text-green-400' : 'text-gray-300'}>{game.home_score}</span>
                        <span className="text-gray-500 mx-1">-</span>
                        <span className={!homeWin ? 'text-green-400' : 'text-gray-300'}>{game.away_score}</span>
                      </span>
                      <span className={!homeWin ? 'text-white font-semibold' : 'text-gray-400'}>
                        {game.away_team.name.split(' ').slice(-1)[0]}
                      </span>
                    </div>
                    <div className="text-xs text-gray-500 mt-1 text-center">{game.round}라운드</div>
                  </div>
                )
              })}
            </div>
          )}
        </Card>
      </div>
    </div>
  )
}
