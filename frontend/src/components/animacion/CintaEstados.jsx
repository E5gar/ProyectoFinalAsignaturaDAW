import { ESTADOS, ESTADOS_ABIERTOS } from '@/utils/estados'

function Tramo() {
  return (
    <ul className="flex shrink-0">
      {ESTADOS_ABIERTOS.map((estado) => (
        <li key={estado} className="whitespace-nowrap px-12">{ESTADOS[estado].nombre}</li>
      ))}
    </ul>
  )
}

export default function CintaEstados() {
  return (
    <div
      aria-hidden="true"
      className="mt-8 overflow-hidden border-y-[0.8px] py-2 font-mono text-xs uppercase tracking-[0.12em] text-muted-foreground"
    >
      <div className="flex w-max animate-[cinta_45s_linear_infinite] hover:[animation-play-state:paused] motion-reduce:animate-none">
        <Tramo />
        <Tramo />
      </div>
    </div>
  )
}
