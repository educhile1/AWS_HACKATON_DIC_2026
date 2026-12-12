import { ChevronDown, ChevronUp, Compass, PlusCircle, User, Wrench } from 'lucide-react'

export default function BottomSheetMovil({
  activeTab,
  onChangeTab,
  sheetSize,
  onCycleSheet,
  onExpandFromCollapsed,
  unreadNotifs = 0,
  children,
}) {
  const tabs = [
    { id: 'explorar', label: 'Explorar', Icon: Compass },
    { id: 'publicar', label: 'Publicar', Icon: PlusCircle },
    { id: 'en_curso', label: 'En Curso', Icon: Wrench },
    { id: 'perfil', label: 'Mi Perfil', Icon: User },
  ]

  return (
    <>
      <div
        className={`pointer-events-auto absolute inset-x-0 bottom-16 z-[500] flex flex-col rounded-t-3xl border-t border-slate-200 bg-white shadow-2xl transition-all duration-300 md:hidden ${
          sheetSize === 'collapsed' ? 'h-16' : sheetSize === 'mid' ? 'h-[48vh]' : 'h-[76vh]'
        }`}
      >
        <button
          type="button"
          onClick={onCycleSheet}
          className="flex w-full flex-col items-center justify-center py-2"
          aria-label="Cambiar altura del panel"
        >
          <span className="h-1.5 w-12 rounded-full bg-slate-300" />
          <span className="mt-1 flex items-center gap-1 text-xs font-bold text-slate-600">
            {sheetSize === 'collapsed' ? (
              <>
                <ChevronUp className="h-3.5 w-3.5" /> Deslizar para ver barrio
              </>
            ) : (
              <>
                <ChevronDown className="h-3.5 w-3.5" /> Ajustar vista mapa
              </>
            )}
          </span>
        </button>

        {sheetSize !== 'collapsed' && (
          <div className="flex-1 overflow-y-auto px-4 pb-4">{children}</div>
        )}
      </div>

      <nav
        aria-label="Navegación principal móvil"
        className="pointer-events-auto absolute inset-x-0 bottom-0 z-[600] grid h-16 grid-cols-4 border-t border-slate-200 bg-white md:hidden"
      >
        {tabs.map(({ id, label, Icon }) => (
          <button
            key={id}
            type="button"
            onClick={() => {
              onChangeTab(id)
              onExpandFromCollapsed()
            }}
            className={`relative flex min-h-[48px] flex-col items-center justify-center gap-0.5 text-xs font-extrabold ${
              activeTab === id ? 'text-slate-900' : 'text-slate-600'
            }`}
          >
            <Icon className="h-5 w-5" />
            <span>{label}</span>
            {id === 'perfil' && unreadNotifs > 0 && (
              <span className="absolute right-5 top-1.5 inline-flex h-4 min-w-[16px] items-center justify-center rounded-full bg-rose-600 px-1 text-[10px] font-extrabold text-white">
                {unreadNotifs}
              </span>
            )}
          </button>
        ))}
      </nav>
    </>
  )
}
