import { useRef, useCallback } from "react"

const TIMEOUT_MS = 300_000 // 5 min (6 agents + rate limit delays)

/**
 * Parses an SSE stream response and dispatches events via callbacks.
 *
 * Returns a `startStream` function that accepts fetch url + options
 * and calls back with parsed events.
 *
 * @param {Object} callbacks
 * @param {(sessionId: string) => void} callbacks.onInit
 * @param {(agent: string) => void} callbacks.onAgentStarted
 * @param {(event: Object) => void} callbacks.onEvent
 * @param {(data: Object) => void} callbacks.onComplete
 * @param {(message: string) => void} callbacks.onError
 */
export default function useSSEStream({ onInit, onAgentStarted, onEvent, onComplete, onError }) {
  const controllerRef = useRef(null)

  const abort = useCallback(() => {
    controllerRef.current?.abort()
  }, [])

  const startStream = useCallback(async (url, fetchOptions = {}) => {
    controllerRef.current?.abort()

    const controller = new AbortController()
    controllerRef.current = controller
    const timeoutId = setTimeout(() => controller.abort(), TIMEOUT_MS)

    try {
      const res = await fetch(url, {
        ...fetchOptions,
        signal: controller.signal,
      })

      if (!res.ok) {
        const detail = await res.json().catch(() => ({}))
        throw new Error(detail.detail || `Server error: ${res.status}`)
      }

      if (!res.body) {
        throw new Error("Streaming not supported by this browser")
      }

      const reader = res.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ""
      let receivedCompletion = false

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split("\n\n")
        buffer = lines.pop() || ""

        for (const line of lines) {
          const dataLine = line.replace(/^data: /, "").trim()
          if (!dataLine) continue

          try {
            const event = JSON.parse(dataLine)

            if (event.status === "init") {
              onInit?.(event.data?.session_id)
              continue
            }

            if (event.status === "started") {
              onAgentStarted?.(event.agent)
            }

            if (event.status === "completed" && event.agent === "pipeline") {
              receivedCompletion = true
              onComplete?.(event.data)
            }

            if (event.status === "error") {
              onError?.(event.message)
              return
            }

            onEvent?.(event)
          } catch {
            // skip malformed SSE frames
          }
        }
      }

      if (!receivedCompletion) {
        onError?.("Connection closed unexpectedly. Please try again.")
      }
    } catch (err) {
      const message = err.name === "AbortError"
        ? "Analysis timed out. The server may be overloaded — please try again."
        : err.message
      onError?.(message)
    } finally {
      clearTimeout(timeoutId)
    }
  }, [onInit, onAgentStarted, onEvent, onComplete, onError])

  return { startStream, abort }
}
