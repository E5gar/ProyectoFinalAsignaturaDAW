import { cn } from '@/lib/utils'

const DESCRIPCION = 'Logo de Mecánica Automotriz Todo Racing'

export default function Logo({ variante = 'nombre', className }) {
  return (
    <>
      <img src={`/img/logo-${variante}-tinta.png`} alt={DESCRIPCION} className={cn('w-auto dark:hidden', className)} />
      <img src={`/img/logo-${variante}-claro.png`} alt={DESCRIPCION} className={cn('hidden w-auto dark:block', className)} />
    </>
  )
}
