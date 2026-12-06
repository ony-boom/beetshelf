import { useSuspenseQuery } from '@tanstack/react-query'
import { createFileRoute, notFound } from '@tanstack/react-router'

import { getAlbumOptions } from '@/client/@tanstack/react-query.gen'
import { Cover } from '@/components/cover'
import { Badge } from '@/components/ui/badge'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { ApiError } from '@/lib/api'

const albumQuery = (id: number) => getAlbumOptions({ path: { album_id: id } })

export const Route = createFileRoute('/albums/$albumId')({
  params: {
    parse: ({ albumId }) => ({ albumId: Number(albumId) }),
    stringify: ({ albumId }) => ({ albumId: String(albumId) }),
  },
  loader: async ({ context, params }) => {
    if (!Number.isInteger(params.albumId)) throw notFound()
    try {
      return await context.queryClient.query({ ...albumQuery(params.albumId), staleTime: 'static' })
    } catch (error) {
      if (error instanceof ApiError && error.status === 404) throw notFound()
      throw error
    }
  },
  component: Album,
})

function Album() {
  const { albumId } = Route.useParams()
  const { data: album } = useSuspenseQuery(albumQuery(albumId))
  const discs = new Set(album.items.map((track) => track.disc)).size > 1
  // A genre can repeat an album type, as "soundtrack" does.
  const tags = [...new Set([...album.albumtypes, ...album.genres])]

  return (
    <div className="space-y-8">
      <header className="flex flex-col gap-6 sm:flex-row sm:items-end">
        <Cover album={album} className="w-48 shrink-0 shadow-sm" />
        <div className="min-w-0 space-y-2">
          <h1 className="text-2xl font-semibold text-balance">{album.album || 'Untitled'}</h1>
          <p className="text-lg">{album.albumartist}</p>
          <p className="text-sm text-muted-foreground">
            {[album.year, album.label, album.country].filter(Boolean).join(' · ')}
          </p>
          {tags.length > 0 && (
            <div className="flex flex-wrap gap-1">
              {tags.map((tag) => (
                <Badge key={tag} variant="secondary">
                  {tag}
                </Badge>
              ))}
            </div>
          )}
          {album.mb_albumid && (
            <a
              href={`https://musicbrainz.org/release/${album.mb_albumid}`}
              target="_blank"
              rel="noreferrer"
              className="inline-block text-sm text-muted-foreground underline-offset-4 hover:underline"
            >
              MusicBrainz
            </a>
          )}
        </div>
      </header>

      <Table>
        <TableHeader>
          <TableRow>
            <TableHead className="w-12 text-right">#</TableHead>
            <TableHead>Title</TableHead>
            <TableHead className="hidden sm:table-cell">Format</TableHead>
            <TableHead className="w-16 text-right">Length</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {album.items.map((track) => (
            <TableRow key={track.id}>
              <TableCell className="text-right text-muted-foreground tabular-nums">
                {discs ? `${track.disc}.${track.track}` : track.track}
              </TableCell>
              <TableCell className="whitespace-normal">
                <div className="font-medium">{track.title}</div>
                {track.artist !== album.albumartist && (
                  <div className="text-muted-foreground">{track.artist}</div>
                )}
              </TableCell>
              <TableCell className="hidden text-muted-foreground sm:table-cell">
                {track.format}
                {track.bitrate > 0 && ` · ${Math.round(track.bitrate / 1000)} kbps`}
              </TableCell>
              <TableCell className="text-right text-muted-foreground tabular-nums">
                {duration(track.length)}
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>

      {album.path && (
        <p className="font-mono text-xs break-all text-muted-foreground">{album.path}</p>
      )}
    </div>
  )
}

function duration(seconds: number) {
  const s = Math.round(seconds)
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`
}
