/** What every failed API call throws, whatever the generated types say. */
export class ApiError extends Error {
  override name = 'ApiError'

  constructor(
    // None when no response came back.
    readonly status: number | undefined,
    body: unknown,
  ) {
    super(
      detail(body) ??
        (status === undefined
          ? 'The server could not be reached'
          : `The server answered ${status}`),
    )
  }
}

function detail(body: unknown) {
  if (typeof body === 'object' && body !== null && 'detail' in body) {
    if (typeof body.detail === 'string') return body.detail
  }
  return undefined
}

/** Whether trying again could change the answer. */
export function retryable(error: unknown) {
  return !(error instanceof ApiError && error.status !== undefined && error.status < 500)
}
