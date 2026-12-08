import BotonTema from '@/components/BotonTema'

export default function App() {
  return (
    <main className="mx-auto min-h-svh max-w-[1224px] px-6 py-12 lg:px-16">
      <p className="font-mono text-xs uppercase tracking-[0.12em] text-muted-foreground">
        Mecánica Automotriz Todo Racing
      </p>
      <h1 className="mt-2 mb-8 text-[clamp(2.5rem,8vw,4.5rem)] font-semibold leading-[1.02] tracking-[-0.02em]">
        Cada auto, bien visto
      </h1>
      <BotonTema />
    </main>
  )
}
