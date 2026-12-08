import { Toaster as Sonner } from 'sonner'

export function Toaster(props) {
  return (
    <Sonner
      position="bottom-right"
      toastOptions={{
        style: {
          background: 'var(--foreground)',
          color: 'var(--background)',
          border: 'none',
          borderRadius: '2px',
        },
      }}
      {...props}
    />
  )
}
