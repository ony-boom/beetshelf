import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { createFileRoute, Link, redirect, useLocation } from '@tanstack/react-router'
import { cn } from 'cn'
import { useEffect, useState, type ReactNode } from 'react'

import { listAlbumsOptions } from '@/client/@tanstack/react-query.gen'
import { Cover } from '@/components/cover'
import { Button, buttonVariants } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { ApiError } from '@/lib/api'

const PAGE_SIZE = 60

type Search = { q?: string; page?: number }

const albumsQuery = ({ q = '', page = 1 }: Search) =>
  listAlbumsOptions({ query: { q, offset: (page - 1) * PAGE_SIZE, limit: PAGE_SIZE } })

export const Route = createFileRoute('/')({
  validateSearch: (search: Record<string, unknown>): Search => ({
    // The URL's values are parsed as JSON, so ?q=2017 comes as a number.
    q:
      (typeof search.q === 'string' && search.q) || typeof search.q === 'number'
        ? String(search.q)
        : undefined,
    page:
      typeof search.page === 'number' && Number.isInteger(search.page) && search.page > 1
        ? search.page
        : undefined,
  }),
  loaderDeps: ({ search }) => search,
  loader: async ({ context, deps }) => {
    // Errors show under the search box, not as a page error.
    const data = await context.queryClient.query(albumsQuery(deps)).catch(() => undefined)
    // Past the end, as from an old link to a library that has since shrunk.
    const last = data && Math.max(1, Math.ceil(data.total / PAGE_SIZE))
    if (last && (deps.page ?? 1) > last) {
      throw redirect({
        to: '/',
        search: { ...deps, page: last > 1 ? last : undefined },
        replace: true,
      })
    }
  },
  component: Albums,
})

function Albums() {
  const search = Route.useSearch()
  const { data, error, isPlaceholderData } = useQuery({
    ...albumsQuery(search),
    placeholderData: keepPreviousData,
  })

  return (
    <div className="space-y-6">
      <SearchBox />
      {error && (
        <p className="text-sm text-destructive">
          {error instanceof ApiError && error.status === 400
            ? error.message
            : `Couldn't load albums: ${error instanceof Error ? error.message : 'unknown error'}`}
        </p>
      )}
      {data &&
        (data.total === 0 ? (
          <p className="text-muted-foreground">
            {search.q ? 'No albums match.' : 'The library has no albums yet.'}
          </p>
        ) : (
          <>
            <ul
              className={cn(
                'grid grid-cols-2 gap-x-4 gap-y-6 transition-opacity sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6',
                isPlaceholderData && 'opacity-60',
              )}
            >
              {data.albums.map((album) => (
                <li key={album.id}>
                  <Link
                    to="/albums/$albumId"
                    params={{ albumId: album.id }}
                    className="group block space-y-2"
                  >
                    <Cover album={album} className="transition-opacity group-hover:opacity-80" />
                    <div className="text-sm leading-snug">
                      <p className="truncate font-medium">{album.album || 'Untitled'}</p>
                      <p className="truncate text-muted-foreground">
                        {album.albumartist}
                        {album.year && ` · ${album.year}`}
                      </p>
                    </div>
                  </Link>
                </li>
              ))}
            </ul>
            <Pager page={search.page ?? 1} total={data.total} />
          </>
        ))}
    </div>
  )
}

function SearchBox() {
  // The location changes as a navigation starts; the route's search, only
  // once its loader is done, which would undo what was typed meanwhile.
  const q = useLocation({ select: (location) => location.search.q }) ?? ''
  const navigate = Route.useNavigate()
  const [value, setValue] = useState(q)

  // Follow back and forward, without undoing what's being typed.
  const [seen, setSeen] = useState(q)
  if (q !== seen) {
    setSeen(q)
    if (q !== value.trim()) setValue(q)
  }

  useEffect(() => {
    const next = value.trim()
    const timer = setTimeout(() => {
      if (next !== q) void navigate({ search: { q: next || undefined }, replace: true })
    }, 250)
    return () => clearTimeout(timer)
  }, [value, q, navigate])

  return (
    <Input
      type="search"
      value={value}
      onChange={(event) => setValue(event.target.value)}
      placeholder="Search, or a beets query: albumartist:bts year:2015..2018"
      aria-label="Search albums"
      autoFocus
    />
  )
}

function Pager({ page, total }: { page: number; total: number }) {
  const pages = Math.ceil(total / PAGE_SIZE)
  const first = (page - 1) * PAGE_SIZE + 1
  const last = Math.min(page * PAGE_SIZE, total)
  return (
    <nav className="flex items-center justify-between text-sm text-muted-foreground">
      <span>
        {pages > 1 && `${first.toLocaleString()}–${last.toLocaleString()} of `}
        {total.toLocaleString()} albums
      </span>
      {pages > 1 && (
        <div className="flex gap-2">
          <PageLink page={page - 1} disabled={page <= 1}>
            Previous
          </PageLink>
          <PageLink page={page + 1} disabled={page >= pages}>
            Next
          </PageLink>
        </div>
      )}
    </nav>
  )
}

function PageLink({
  page,
  disabled,
  children,
}: {
  page: number
  disabled: boolean
  children: ReactNode
}) {
  if (disabled) {
    return (
      <Button variant="outline" size="sm" disabled>
        {children}
      </Button>
    )
  }
  return (
    <Link
      from={Route.fullPath}
      search={(prev) => ({ ...prev, page: page > 1 ? page : undefined })}
      className={buttonVariants({ variant: 'outline', size: 'sm' })}
    >
      {children}
    </Link>
  )
}
