import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api'

export default function Standings() {
  const [rows, setRows] = useState([])
  const navigate = useNavigate()

  useEffect(() => {
    api.getStandings().then(setRows).catch(console.error)
  }, [])

  const col = 'px-3 py-2 text-sm'

  return (
    <div className="max-w-4xl mx-auto p-4">
      <h1 className="text-2xl font-bold text-white mb-4">순위표</h1>

      <div className="bg-card border border-border rounded-lg overflow-hidden">
        <div className="px-3 py-2 text-xs text-gray-500 bg-border flex gap-0">
          <div className="w-8">#</div>
          <div className="flex-1">팀</div>
          <div className="w-12 text-right">승</div>
          <div className="w-12 text-right">패</div>
          <div className="w-16 text-right">승률</div>
          <div className="w-20 text-right">득점평균</div>
          <div className="w-20 text-right">실점평균</div>
          <div className="w-16 text-right">득실차</div>
        </div>

        {rows.map((row) => {
          const games = row.team.wins + row.team.losses || 1
          const ptsFor = (row.team.points_for / games).toFixed(1)
          const ptsAgainst = (row.team.points_against / games).toFixed(1)
          const isPlayoff = row.rank <= 4
          return (
            <div
              key={row.team.id}
              className={`flex items-center border-t border-border cursor-pointer hover:bg-border transition-colors ${
                isPlayoff ? 'border-l-2 border-l-blue-500' : ''
              }`}
              onClick={() => navigate(`/teams/${row.team.id}`)}
            >
              <div className={`${col} w-8 text-gray-400`}>{row.rank}</div>
              <div className={`${col} flex-1 flex items-center gap-2`}>
                <span
                  className="w-3 h-3 rounded-full shrink-0"
                  style={{ background: row.team.primary_color }}
                />
                <span className="text-white font-medium">{row.team.name}</span>
                {isPlayoff && (
                  <span className="text-xs text-blue-400 border border-blue-400 px-1 rounded">PO</span>
                )}
              </div>
              <div className={`${col} w-12 text-right text-green-400 font-medium`}>{row.team.wins}</div>
              <div className={`${col} w-12 text-right text-red-400`}>{row.team.losses}</div>
              <div className={`${col} w-16 text-right text-gray-300`}>
                {(row.win_pct * 100).toFixed(1)}%
              </div>
              <div className={`${col} w-20 text-right text-gray-300`}>{ptsFor}</div>
              <div className={`${col} w-20 text-right text-gray-300`}>{ptsAgainst}</div>
              <div
                className={`${col} w-16 text-right font-medium ${
                  row.pts_diff >= 0 ? 'text-green-400' : 'text-red-400'
                }`}
              >
                {row.pts_diff >= 0 ? '+' : ''}{row.pts_diff}
              </div>
            </div>
          )
        })}
      </div>

      <div className="mt-3 flex items-center gap-2 text-xs text-gray-500">
        <span className="w-3 h-3 border-l-2 border-l-blue-500 inline-block" />
        <span>PO = 플레이오프 진출권 (상위 4팀)</span>
      </div>
    </div>
  )
}
