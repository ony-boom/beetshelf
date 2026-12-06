import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { createRouter, RouterProvider } from '@tanstack/react-router'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'

import { client } from './client/client.gen'
import { NotFound } from './components/not-found'
import { ApiError, retryable } from './lib/api'
import { routeTree } from './routeTree.gen'
import './index.css'

client.interceptors.error.use(
  (error, response: Response | undefined) => new ApiError(response?.status, error),
)

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      // Long enough that what a loader fetched is still fresh when the page mounts.
      staleTime: 30_000,
      retry: (failures, error) => failures < 3 && retryable(error),
    },
  },
})

const router = createRouter({
  routeTree,
  context: { queryClient },
  defaultPreload: 'intent',
  // Loaders fill the query cache; let TanStack Query decide what's stale.
  defaultPreloadStaleTime: 0,
  scrollRestoration: true,
  defaultNotFoundComponent: NotFound,
})

declare module '@tanstack/react-router' {
  interface Register {
    router: typeof router
  }
}

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
    </QueryClientProvider>
  </StrictMode>,
)
