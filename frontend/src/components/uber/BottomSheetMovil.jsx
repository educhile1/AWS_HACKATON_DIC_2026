import { useRef } from 'react'
import { ChevronDown, ChevronUp, Compass, Map as MapIcon, PlusCircle, User, Wrench } from 'lucide-react'

export default function BottomSheetMovil({
  activeTab,
  onChangeTab,
  sheetSize,
  onSetSheetSize,
  onCycleSheet,
  onExpandFromCollapsed,
  headerHeight = 110,
  unreadNotifs = 0,
  children,
}) {
  const touchStartY = useRef(null)

  const tabs = [
    { id: 'explorar', label: 'Explorar', Icon: Compass },
    { id: 'publicar', label: 'Publicar', Icon: PlusCircle },
    { id: 'en_curso', label: 'En Curso', Icon: Wrench },
    { id: 'perfil', label: 'Perfil', Icon: User },
  ]

  const handleTouchStart = (e) => {
    touchStartY.current = e.touches?.[0]?.clientY ?? null
  }

  const handleTouchEnd = (e) => {
    if (touchStartY.current == null || !onSetSheetSize) return
    const endY = e.changedTouches?.[0]?.clientY ?? touchStartY.current
    const delta = endY - touchStartY.current
    touchStartY.current = null
    if (Math.abs(delta) < 28) return
    if (delta < 0) {
      // Swipe hacia arriba: expandir
      if (sheetSize === 'collapsed') onSetSheetSize('mid')
      else if (sheetSize === 'mid') onSetSheetSize('full')
    } else {
      // Swipe hacia abajo: contraer para ver el mapa
      if (sheetSize === 'full') onSetSheetSize('mid')
      else if (sheetSize === 'mid') onSetSheetSize('collapsed')
    }
  }

  const desiredHeight =
    sheetSize === 'collapsed'
      ? '52px'
      : sheetSize === 'mid'
        ? '44dvh'
        : `calc(100dvh - ${Math.max(118, headerHeight + 76)}px)`

  const maxAllowedHeight = `calc(100dvh - ${Math.max(118, headerHeight + 76)}px)`

  return (
    <>
      <div
        style={{
          height: desiredHeight,
          maxHeight: maxAllowedHeight,
        }}
        className="pointer-events-auto fixed inset-x-0 bottom-[64px] z-[500] flex flex-col rounded-t-3xl border-t border-slate-200 bg-white shadow-[0_-8px_30px_rgba(15,23,42,0.16)] transition-[height,max-height] duration-300 md:hidden"
      >
        {/* Barra táctil de arrastre + botón rápido Ver Mapa / Subir */}
        <div
          onTouchStart={handleTouchStart}
          onTouchEnd={handleTouchEnd}
          className="flex shrink-0 select-none items-center justify-between gap-2 px-4 py-2"
        >
          <button
            type="button"
            onClick={onCycleSheet}
            aria-label="Cambiar altura del panel"
            className="flex flex-1 flex-col items-center justify-center py-0.5"
          >
            <span className="h-1.5 w-11 rounded-full bg-slate-300" />
            <span className="mt-1 inline-flex items-center gap-1 text-[11px] font-extrabold text-slate-600">
              {sheetSize === 'collapsed' ? (
                <>
                  <ChevronUp className="h-3.5 w-3.5 text-emerald-600" />
                  Subir panel
                </>
              ) : sheetSize === 'mid' ? (
                <>
                  <ChevronUp className="h-3.5 w-3.5 text-slate-500" />
                  Expandir lista
                </>
              ) : (
                <>
                  <ChevronDown className="h-3.5 w-3.5 text-slate-500" />
                  Bajar panel
                </>
              )}
            </span>
          </button>

          {onSetSheetSize && sheetSize !== 'collapsed' && (
            <button
              type="button"
              onClick={() => onSetSheetSize('collapsed')}
              className="inline-flex shrink-0 items-center gap-1 rounded-full border border-slate-200 bg-slate-100 px-2.5 py-1 text-[11px] font-extrabold text-slate-800 active:scale-95"
            >
              <MapIcon className="h-3 w-3 text-emerald-700" />
              Mapa
            </button>
          )}
        </div>

        {sheetSize !== 'collapsed' && (
          <div className="flex-1 overflow-y-auto overscroll-contain px-3.5 pb-5 pt-0.5">
            {children}
          </div>
        )}
      </div>

      {/* Barra inferior fija siempre visible por encima de la barra del navegador móvil */}
      <nav
        aria-label="Navegación principal móvil"
        className="pointer-events-auto fixed inset-x-0 bottom-0 z-[600] grid h-16 grid-cols-4 border-t border-slate-200 bg-white/95 pb-[env(safe-area-inset-bottom)] shadow-[0_-2px_12px_rgba(15,23,42,0.08)] backdrop-blur-md md:hidden"
      >
        {tabs.map(({ id, label, Icon }) => {
          const active = activeTab === id
          return (
            <button
              key={id}
              type="button"
              onClick={() => {
                onChangeTab(id)
                onExpandFromCollapsed()
              }}
              className={`relative flex min-h-[48px] flex-col items-center justify-center gap-0.5 text-[11px] font-extrabold transition ${
                active ? 'text-slate-950' : 'text-slate-500'
              }`}
            >
              {active && (
                <span className="absolute inset-x-4 top-0 h-0.5 rounded-full bg-emerald-600" />
              )}
              <span
                className={`flex h-7 w-11 items-center justify-center rounded-full transition ${
                  active ? 'bg-emerald-50 text-emerald-700' : ''
                }`}
              >
                <Icon className="h-5 w-5" />
              </span>
              <span>{label}</span>
              {id === 'perfil' && unreadNotifs > 0 && (
                <span className="absolute right-4 top-1 inline-flex h-4 min-w-[16px] items-center justify-center rounded-full bg-rose-600 px-1 text-[10px] font-extrabold text-white ring-2 ring-white">
                  {unreadNotifs}
                </span>
              )}
            </button>
          )
        })}
      </nav>
    </>
  )
}
