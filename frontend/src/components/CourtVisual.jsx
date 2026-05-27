import { useEffect, useState } from 'react'

const ZONE_POSITIONS = {
  paint:   { x: 155, y: 200, rx: 45, ry: 80, label: '골밑' },
  elbow:   { x: 118, y: 155, rx: 22, ry: 18, label: '엘보우' },
  mid:     { x: 200, y: 140, rx: 30, ry: 22, label: '중거리' },
  corner3: { x: 60,  y: 230, rx: 28, ry: 18, label: '코너 3점' },
  top3:    { x: 200, y: 60,  rx: 32, ry: 18, label: '정면 3점' },
  ft:      { x: 200, y: 165, rx: 25, ry: 16, label: '자유투' },
}

const EVENT_COLOR = {
  '2pt_made':  '#22c55e',
  '3pt_made':  '#22c55e',
  'ft_made':   '#22c55e',
  '2pt_missed':'#ef4444',
  '3pt_missed':'#ef4444',
  'ft_missed': '#ef4444',
  'turnover':  '#f97316',
  'steal':     '#f97316',
  'block':     '#a855f7',
  'off_reb':   '#3b82f6',
  'def_reb':   '#6b7280',
}

export default function CourtVisual({ activeZone, eventType, attackerName, defenderName }) {
  const [key, setKey] = useState(0)

  useEffect(() => {
    setKey(k => k + 1)
  }, [activeZone, eventType, attackerName])

  const zoneColor = EVENT_COLOR[eventType] || '#6b7280'
  const activePos = ZONE_POSITIONS[activeZone]

  return (
    <div className="flex flex-col items-center">
      <svg
        viewBox="0 0 400 310"
        className="w-full max-w-md"
        style={{ background: '#c17f3a', borderRadius: 8 }}
      >
        {/* Court outline */}
        <rect x="10" y="10" width="380" height="290" rx="4" fill="#c8893e" stroke="#a0652a" strokeWidth="3" />

        {/* Half court line */}
        <line x1="10" y1="155" x2="390" y2="155" stroke="#a0652a" strokeWidth="2" strokeDasharray="6,4" />

        {/* 3-point arc (top half) */}
        <path
          d="M 30 290 L 30 200 A 170 170 0 0 1 370 200 L 370 290"
          fill="none" stroke="#a0652a" strokeWidth="2"
        />

        {/* Paint / key */}
        <rect x="130" y="155" width="140" height="135" fill="#b8793a" stroke="#a0652a" strokeWidth="2" />

        {/* Free throw circle */}
        <ellipse cx="200" cy="165" rx="45" ry="30" fill="none" stroke="#a0652a" strokeWidth="2" />

        {/* Free throw line */}
        <line x1="130" y1="165" x2="270" y2="165" stroke="#a0652a" strokeWidth="2" />

        {/* Basket */}
        <circle cx="200" cy="285" r="6" fill="none" stroke="#ff4400" strokeWidth="3" />
        <line x1="200" y1="285" x2="200" y2="275" stroke="#888" strokeWidth="2" />

        {/* Restricted area arc */}
        <path d="M 170 285 A 30 20 0 0 1 230 285" fill="none" stroke="#a0652a" strokeWidth="2" />

        {/* Zone highlights */}
        {Object.entries(ZONE_POSITIONS).map(([zone, pos]) => {
          const isActive = zone === activeZone
          return (
            <ellipse
              key={`${zone}-${key}`}
              cx={pos.x}
              cy={pos.y}
              rx={pos.rx}
              ry={pos.ry}
              fill={isActive ? zoneColor : 'transparent'}
              fillOpacity={isActive ? 0.45 : 0}
              stroke={isActive ? zoneColor : '#ffffff22'}
              strokeWidth={isActive ? 2 : 1}
              className={isActive ? 'animate-zone' : ''}
            />
          )
        })}

        {/* Active zone label */}
        {activePos && (
          <text
            x={activePos.x}
            y={activePos.y + 4}
            textAnchor="middle"
            fill="white"
            fontSize="10"
            fontWeight="bold"
            style={{ textShadow: '0 1px 2px black' }}
          >
            {activePos.label}
          </text>
        )}

        {/* Player name near active zone */}
        {attackerName && activePos && (
          <text
            x={activePos.x}
            y={activePos.y - activePos.ry - 6}
            textAnchor="middle"
            fill={zoneColor}
            fontSize="9"
            fontWeight="bold"
          >
            {attackerName}
          </text>
        )}
      </svg>

      {/* Legend */}
      <div className="flex gap-3 mt-2 text-xs">
        {[['#22c55e', '성공'], ['#ef4444', '실패/미스'], ['#f97316', '턴오버'], ['#a855f7', '블록']].map(
          ([color, label]) => (
            <div key={label} className="flex items-center gap-1">
              <div className="w-3 h-3 rounded-full" style={{ background: color }} />
              <span className="text-gray-400">{label}</span>
            </div>
          )
        )}
      </div>
    </div>
  )
}
