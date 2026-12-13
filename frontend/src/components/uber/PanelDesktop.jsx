import { Compass, Navigation, PlusCircle, User } from 'lucide-react'

export default function PanelDesktop({
  activeTab,
  onChangeTab,
  unreadNotifs = 0,
  topOffset = 96,
  children,
}) {
  const tabs = [
    { id: 'explorar', label: 'Explorar', Icon: Compass },
    { id: 'publicar', label: 'Publicar', Icon: PlusCircle },
    { id: 'en_curso', label: 'En Curso', Icon: Navigation },
    { id: 'perfil', label: 'Perfil', Icon: User },
  ]

  return (
    <aside
      style={{ top: `${Math.max(84, topOffset)}px` }}
      className="pointer-events-auto absolute bottom-5 left-5 z-[500] hidden w-[420px] flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white/95 shadow-2xl backdrop-blur-md transition-[top] duration-200 md:flex"
    >
      <div className="grid grid-cols-4 border-b border-slate-200 bg-slate-50 p-1.5">
        {tabs.map(({ id, label, Icon }) => (
          <button
            key={id}
            type="button"
            onClick={() => onChangeTab(id)}
            className={`relative flex items-center justify-center gap-1.5 rounded-xl py-2.5 text-xs font-extrabold transition ${
              activeTab === id
                ? 'bg-slate-900 text-white shadow-sm'
                : 'text-slate-600 hover:bg-white'
            }`}
          >
            <Icon className="h-3.5 w-3.5" />
            <span>{label}</span>
            {id === 'perfil' && unreadNotifs > 0 && (
              <span className="ml-0.5 inline-flex h-4 min-w-[16px] items-center justify-center rounded-full bg-rose-600 px-1 text-[10px] font-extrabold text-white">
                {unreadNotifs}
              </span>
            )}
          </button>
        ))}
      </div>

      <div className="flex-1 overflow-y-auto p-4">{children}</div>
    </aside>
  )
}
