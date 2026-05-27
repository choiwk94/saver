import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import { api } from '../api'

const POS_COLOR = { PG: '#3b82f6', SG: '#22c55e', SF: '#f59e0b', PF: '#ef4444', C: '#a855f7' }

function AttrBar({ value }) {
  const color = value >= 80 ? '#22c55e' : value >= 65 ? '#f59e0b' : '#6b7280'
  return (
    <div className="flex items-center gap-1">
      <div className="w-16 bg-border rounded-full h-1.5">
        <div className="h-1.5 rounded-full" style={{ width: `${value}%`, background: color }} />
      </div>
      <span className="text-xs text-gray-400 w-6">{value}</span>
    </div>
  )
}

export default function TeamRoster() {
  const { id } = useParams()
  const [team, setTeam] = useState(null)
  const [tab, setTab] = useState('roster')

  useEffect(() => {
    api.getTeam(id).then(setTeam).catch(console.error)
  }, [id])

  if (!team) return <div className="p-8 text-gray-400">로딩 중...</div>

  const sorted = [...team.players].sort((a, b) => b.overall - a.overall)

  return (
    <div className="max-w-6xl mx-auto p-4">
      {/* Team header */}
      <div className="flex items-center gap-4 mb-6">
        <div
          className="w-12 h-12 rounded-full flex items-center justify-center text-xl font-bold text-white"
          style={{ background: team.primary_color }}
        >
          {team.name[0]}
        </div>
        <div>
          <h1 className="text-2xl font-bold text-white">{team.name}</h1>
          <p className="text-gray-400 text-sm">{team.arena} · {team.wins}승 {team.losses}패</p>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex gap-2 mb-4 border-b border-border pb-2">
        {['roster', 'stats'].map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={`px-4 py-1.5 rounded text-sm font-medium transition-colors ${
              tab === t ? 'bg-accent text-white' : 'text-gray-400 hover:text-white'
            }`}
          >
            {t === 'roster' ? '로스터' : '시즌 통계'}
          </button>
        ))}
      </div>

      {tab === 'roster' && (
        <div className="bg-card border border-border rounded-lg overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-border text-gray-400 text-xs">
                <th className="text-left px-3 py-2">#</th>
                <th className="text-left px-3 py-2">선수명</th>
                <th className="text-left px-3 py-2">포지션</th>
                <th className="text-right px-3 py-2">나이</th>
                <th className="text-right px-3 py-2">Overall</th>
                <th className="px-3 py-2">골밑</th>
                <th className="px-3 py-2">중거리</th>
                <th className="px-3 py-2">3점</th>
                <th className="px-3 py-2">핸들링</th>
                <th className="px-3 py-2">수비</th>
                <th className="px-3 py-2">리바운드</th>
              </tr>
            </thead>
            <tbody>
              {sorted.map((p) => (
                <tr key={p.id} className="border-t border-border hover:bg-border transition-colors">
                  <td className="px-3 py-2 text-gray-500">{p.jersey_number}</td>
                  <td className="px-3 py-2 font-medium text-white">{p.name}</td>
                  <td className="px-3 py-2">
                    <span
                      className="px-1.5 py-0.5 rounded text-xs font-bold text-white"
                      style={{ background: POS_COLOR[p.position] }}
                    >
                      {p.position}
                    </span>
                  </td>
                  <td className="px-3 py-2 text-right text-gray-400">{p.age}</td>
                  <td className="px-3 py-2 text-right">
                    <span className={`font-bold ${p.overall >= 80 ? 'text-yellow-400' : p.overall >= 70 ? 'text-green-400' : 'text-gray-300'}`}>
                      {p.overall}
                    </span>
                  </td>
                  <td className="px-3 py-2"><AttrBar value={p.inside} /></td>
                  <td className="px-3 py-2"><AttrBar value={p.mid_range} /></td>
                  <td className="px-3 py-2"><AttrBar value={p.three_pt} /></td>
                  <td className="px-3 py-2"><AttrBar value={p.ball_handling} /></td>
                  <td className="px-3 py-2"><AttrBar value={p.defense} /></td>
                  <td className="px-3 py-2"><AttrBar value={p.rebound} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'stats' && (
        <div className="bg-card border border-border rounded-lg overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-border text-gray-400 text-xs">
                <th className="text-left px-3 py-2">선수명</th>
                <th className="text-right px-3 py-2">경기</th>
                <th className="text-right px-3 py-2">득점</th>
                <th className="text-right px-3 py-2">리바운드</th>
                <th className="text-right px-3 py-2">어시스트</th>
                <th className="text-right px-3 py-2">스틸</th>
                <th className="text-right px-3 py-2">블록</th>
                <th className="text-right px-3 py-2">FG%</th>
                <th className="text-right px-3 py-2">3P%</th>
              </tr>
            </thead>
            <tbody>
              {[...sorted].sort((a, b) => b.pts_avg - a.pts_avg).map((p) => (
                <tr key={p.id} className="border-t border-border hover:bg-border transition-colors">
                  <td className="px-3 py-2 font-medium text-white">{p.name}</td>
                  <td className="px-3 py-2 text-right text-gray-400">{p.games_played}</td>
                  <td className="px-3 py-2 text-right font-semibold text-accent">{p.pts_avg.toFixed(1)}</td>
                  <td className="px-3 py-2 text-right text-gray-300">{p.reb_avg.toFixed(1)}</td>
                  <td className="px-3 py-2 text-right text-gray-300">{p.ast_avg.toFixed(1)}</td>
                  <td className="px-3 py-2 text-right text-gray-300">{p.stl_avg.toFixed(1)}</td>
                  <td className="px-3 py-2 text-right text-gray-300">{p.blk_avg.toFixed(1)}</td>
                  <td className="px-3 py-2 text-right text-gray-300">
                    {p.fg_pct > 0 ? (p.fg_pct * 100).toFixed(1) + '%' : '-'}
                  </td>
                  <td className="px-3 py-2 text-right text-gray-300">
                    {p.three_pct > 0 ? (p.three_pct * 100).toFixed(1) + '%' : '-'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
