import { BrowserRouter, Routes, Route } from 'react-router-dom'
import Navbar from './components/Navbar'
import Dashboard from './pages/Dashboard'
import Standings from './pages/Standings'
import Schedule from './pages/Schedule'
import TeamRoster from './pages/TeamRoster'
import MatchView from './pages/MatchView'

export default function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen" style={{ background: '#1a1a2e' }}>
        <Navbar />
        <main className="pb-8">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/standings" element={<Standings />} />
            <Route path="/schedule" element={<Schedule />} />
            <Route path="/teams/:id" element={<TeamRoster />} />
            <Route path="/games/:id" element={<MatchView />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  )
}
