import { useSuspenseQuery } from '@tanstack/react-query'
import { createFileRoute } from '@tanstack/react-router'

import { getStatusOptions } from '@/client/@tanstack/react-query.gen'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'

export const Route = createFileRoute('/')({
  loader: ({ context }) =>
    context.queryClient.query({ ...getStatusOptions(), staleTime: 'static' }),
  component: Home,
})

function Home() {
  const { data } = useSuspenseQuery(getStatusOptions())
  return (
    <Card>
      <CardHeader>
        <CardTitle>Library</CardTitle>
        <CardDescription className="font-mono">{data.library.directory}</CardDescription>
      </CardHeader>
      <CardContent className="space-y-1">
        <p>
          {data.library.albums} albums, {data.library.items} tracks
        </p>
        <p className="text-sm text-muted-foreground">
          beetshelf {data.version}, beets {data.beets_version}
        </p>
      </CardContent>
    </Card>
  )
}
