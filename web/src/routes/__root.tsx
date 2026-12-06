import { useQuery, type QueryClient } from '@tanstack/react-query'
import { createRootRouteWithContext, Link, Outlet } from '@tanstack/react-router'

import { getStatusOptions } from '@/client/@tanstack/react-query.gen'

export const Route = createRootRouteWithContext<{ queryClient: QueryClient }>()({
  component: Root,
})

function Root() {
  const { data } = useQuery(getStatusOptions())
  return (
    <div className="min-h-dvh bg-background text-foreground">
      <header className="flex items-baseline justify-between gap-4 border-b px-4 py-3">
        <Link to="/" search={{}} className="font-semibold">
          beetshelf
        </Link>
        {data && (
          <span className="truncate text-sm text-muted-foreground" title={data.library.directory}>
            {data.library.albums.toLocaleString()} albums, {data.library.items.toLocaleString()}{' '}
            tracks
          </span>
        )}
      </header>
      <main className="mx-auto max-w-6xl p-4 sm:p-6">
        <Outlet />
      </main>
    </div>
  )
}
