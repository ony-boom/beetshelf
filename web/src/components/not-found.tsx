import { Link } from '@tanstack/react-router'

export function NotFound() {
  return (
    <div className="space-y-2 py-12 text-center">
      <p className="text-lg font-medium">Nothing here</p>
      <p className="text-sm text-muted-foreground">
        It may have been removed from the library.{' '}
        <Link to="/" className="underline underline-offset-4">
          Back to albums
        </Link>
      </p>
    </div>
  )
}
