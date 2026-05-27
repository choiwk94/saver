import { Link, useLocation } from 'react-router-dom'
import { useEffect, useState } from 'react'
import { api } from '../api'

export default function Navbar() {
  const [season, setSeason] = useState(null)
  const { pathname } = useLocation()

  useEffect(() => {
    api.getSeason().then(setSeason).catch(() => {})
  }, [])

  const link = (to, label) => (
    <Link
      to={to}
      className={`px-3 py-1 rounded text-sm font-medium transition-colors ${
        pathname === to
          ? 'bg-accent text-white'
          : 'text-gray-300 hover:text-white hover:bg-border'
      }`}
    >
      {label}
    </Link>
  )

  return (
    <nav className="bg-card border-b border-border px-4 py-3 flex items-center gap-4 sticky top-0 z-50">
      <div className="flex items-center gap-2 mr-4">
        <span className="text-2xl">🏀</span>
        <span className="font-bold text-accent text-lg">KBL Manager</span>
      </div>
      {link('/', '대시보드')}
      {link('/standings', '순위표')}
      {link('/schedule', '경기 일정')}
      <div className="ml-auto text-xs text-gray-400">
        {season ? `2025-26 시즌 · ${season.current_round}라운드` : ''}
      </div>
    </nav>
  )
}
