const BASE = '/api'

async function req(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(err.detail || '요청 실패')
  }
  return res.json()
}

export const api = {
  getSeason: () => req('/season/current'),
  initSeason: () => req('/season/init', { method: 'POST' }),
  getStandings: () => req('/standings'),
  getTeams: () => req('/teams'),
  getTeam: (id) => req(`/teams/${id}`),
  getGames: (params = {}) => {
    const qs = new URLSearchParams(params).toString()
    return req(`/games${qs ? '?' + qs : ''}`)
  },
  getGame: (id) => req(`/games/${id}`),
  simulateGame: (id) => req(`/games/${id}/simulate`, { method: 'POST' }),
  simulateRound: () => req('/games/simulate-round', { method: 'POST' }),
}
