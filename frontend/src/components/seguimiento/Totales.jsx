export default function Totales({ totales }) {
  return (
    <dl className="ml-auto grid w-full max-w-xs grid-cols-2 gap-1 font-mono text-sm">
      <dt>Base</dt>
      <dd className="text-right">S/ {totales.base}</dd>
      <dt>IGV</dt>
      <dd className="text-right">S/ {totales.igv}</dd>
      {totales.costo_revision !== undefined && (
        <>
          <dt>Costo de revisión</dt>
          <dd className="text-right">S/ {totales.costo_revision}</dd>
        </>
      )}
      <dt className="border-t-2 border-foreground pt-1 text-base">Total</dt>
      <dd className="border-t-2 border-foreground pt-1 text-right text-base">S/ {totales.total}</dd>
    </dl>
  )
}
