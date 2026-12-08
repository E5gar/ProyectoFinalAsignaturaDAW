import { useState } from 'react'
import CatalogoAdmin from '@/components/catalogos/CatalogoAdmin'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { CATALOGOS } from '@/utils/catalogos'

const ETIQUETA = 'font-mono text-xs uppercase tracking-[0.12em] text-muted-foreground'

export default function Catalogos() {
  const [clave, setClave] = useState(CATALOGOS[0].clave)

  return (
    <>
      <p className={ETIQUETA}>Administración</p>
      <h1 className="mt-2 text-[clamp(2.5rem,6vw,4.5rem)] font-semibold leading-[1.02] tracking-[-0.02em]">
        Catálogos del taller
      </h1>

      <Tabs value={clave} onValueChange={setClave} className="mt-8">
        <TabsList variant="line" className="w-full flex-wrap justify-start gap-y-3 group-data-horizontal/tabs:h-auto">
          {CATALOGOS.map(({ clave: valor, titulo }) => (
            <TabsTrigger
              key={valor}
              value={valor}
              className="h-8 flex-none px-3 font-mono text-xs uppercase tracking-[0.12em]"
            >
              {titulo}
            </TabsTrigger>
          ))}
        </TabsList>
        {CATALOGOS.map((definicion) => (
          <TabsContent key={definicion.clave} value={definicion.clave} className="mt-6 text-base">
            <CatalogoAdmin definicion={definicion} />
          </TabsContent>
        ))}
      </Tabs>
    </>
  )
}
