import { cn } from 'cn'
import { DiscAlbum } from 'lucide-react'

import type { AlbumSummary } from '@/client'

export function Cover({
  album,
  className,
}: {
  album: Pick<AlbumSummary, 'id' | 'art_version'>
  className?: string
}) {
  return (
    <div className={cn('aspect-square overflow-hidden rounded-md bg-muted', className)}>
      {album.art_version == null ? (
        <div className="flex size-full items-center justify-center text-muted-foreground/50">
          <DiscAlbum className="size-1/3" strokeWidth={1} />
        </div>
      ) : (
        <img
          src={`/api/albums/${album.id}/art?v=${album.art_version}`}
          alt=""
          loading="lazy"
          decoding="async"
          className="size-full object-cover"
        />
      )}
    </div>
  )
}
