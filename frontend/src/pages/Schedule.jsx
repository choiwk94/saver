import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api'

export default function Schedule() {
  const [games, setGames] = useState([])
  const [filter, setFilter] = useState('all')
  const [loading, setLoading] = useState({})
  const navigate = useNavigate()

  const load = () =>
    api.getGames({ limit: 100 }).then(setGames).catch(console.error)

  useEffect(() => { load() }, [])

  const handleSimulate = async (gameId, e) => {
    e.stopPropagation()
    setLoading(l => ({ ...l, [gameId]: true }))
    try {
      await api.simulateGame(gameId)
      await load()
    } finally {
      setLoading(l => ({ ...l, [gameId]: false }))
    }
  }

  const filtered = games.filter(g => filter === 'all' || g.status === filter)

  // Group by round
  const byRound = {}
  filtered.forEach(g => {
    if (!byRound[g.round]) byRound[g.round] = []
    byRound[g.round].push(g)
  })

  return (
    <div className="max-w-4xl mx-auto p-4">
      <div className="flex items-center justify-between mb-4">
        <h1 className="text-2xl font-bold text-white">경기 일정</h1>
        <div className="flex gap-2 text-sm">
          {['all', 'scheduled', 'completed'].map(f => (
            <button
              key={f}
              onClick={() => setFilter(f)}
              className={`px-3 py-1 rounded ${filter === f ? 'bg-accent text-white' : 'bg-card border border-border text-gray-400'}`}
            >
              {{ all: '전체', scheduled: '예정', completed: '완료' }[f]}
            </button>
          ))}
        </div>
      </div>

      {Object.keys(byRound).map(round => (
        <div key={round} className="mb-4">
          <h2 className="text-xs text-gray-500 uppercase tracking-widest mb-2">{round}라운드</h2>
          <div className="space-y-1.5">
            {byRound[round].map(game => {
              const homeWin = game.home_score > game.away_score
              return (
                <div
                  key={game.id}
                  onClick={() => navigate(`/games/${game.id}`)}
                  className="flex items-center bg-card border border-border rounded-lg px-4 py-2.5 cursor-pointer hover:border-accent transition-colors"
                >
                  <div className="flex items-center gap-2 flex-1 min-w-0">
                    <span
                      className="w-3 h-3 rounded-full shrink-0"
                      style={{ background: game.home_team.primary_color }}
                    />
                    <span className={`text-sm font-medium ${game.status === 'completed' && homeWin ? 'text-white' : 'text-gray-300'}`}>
                      {game.home_team.name}
                    </span>
                  </div>

                  {game.status === 'completed' ? (
                    <div className="text-center px-4 tabular-nums font-bold">
                      <span className={homeWin ? 'text-green-400' : 'text-gray-300'}>{game.home_score}</span>
                      <span className="text-gray-600 mx-1">-</span>
                      <span className={!homeWin ? 'text-green-400' : 'text-gray-300'}>{game.away_score}</span>
                    </div>
                  ) : (
                    <div className="px-4 flex gap-2">
                      <button
                        onClick={(e) => handleSimulate(game.id, e)}
                        disabled={loading[game.id]}
                        className="bg-accent hover:bg-orange-600 disabled:opacity-50 text-white text-xs px-2 py-1 rounded"
                      >
                        {loading[game.id] ? '...' : '시뮬'}
                      </button>
                      <span className="text-gray-600 text-sm self-center">vs</span>
                    </div>
                  )}

                  <div className="flex items-center gap-2 flex-1 min-w-0 justify-end">
                    <span className={`text-sm font-medium ${game.status === 'completed' && !homeWin ? 'text-white' : 'text-gray-300'}`}>
                      {game.away_team.name}
                    </span>
                    <span
                      className="w-3 h-3 rounded-full shrink-0"
                      style={{ background: game.away_team.primary_color }}
                    />
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      ))}
    </div>
  )
}
