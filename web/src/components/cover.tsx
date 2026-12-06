import { cn } from 'cn'
import { DiscAlbum } from 'lucide-react'
import { useState } from 'react'

import type { AlbumSummary } from '@/client'

export function Cover({
  album,
  className,
}: {
  album: Pick<AlbumSummary, 'id' | 'art_version'>
  className?: string
}) {
  // A version can come from a track that turns out to embed no cover.
  const [missing, setMissing] = useState<string | null>(null)
  const version = album.art_version
  return (
    <div className={cn('aspect-square overflow-hidden rounded-md bg-muted', className)}>
      {version == null || version === missing ? (
        <div className="flex size-full items-center justify-center text-muted-foreground/50">
          <DiscAlbum className="size-1/3" strokeWidth={1} />
        </div>
      ) : (
        <img
          src={`/api/albums/${album.id}/art?v=${version}`}
          alt=""
          loading="lazy"
          decoding="async"
          onError={() => setMissing(version)}
          className="size-full object-cover"
        />
      )}
    </div>
  )
}
