import { Label } from '@/components/ui/label'

export default function Campo({ id, etiqueta, error, children }) {
  return (
    <div className="grid content-start gap-2">
      <Label htmlFor={id} className="font-mono text-xs uppercase tracking-[0.12em] text-muted-foreground">
        {etiqueta}
      </Label>
      {children}
      {error && <p className="text-sm text-acento-texto">{[error].flat()[0]}</p>}
    </div>
  )
}
