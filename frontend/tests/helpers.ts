import {
  enableAutoUnmount,
  flushPromises,
  type VueWrapper,
} from "@vue/test-utils";
import { afterEach, beforeEach, vi } from "vitest";

enableAutoUnmount(afterEach);

beforeEach(() => {
  history.replaceState(null, "", "/");
});

afterEach(() => {
  vi.unstubAllGlobals();
});

/**
 * Stands in for the backend. The keys are requests like "GET /api/teams/". The values are the
 * answers: data, nothing for a 204, or a Response for an error. A test can change them meanwhile.
 *
 * Returns the requests of the page: first the request itself, and then its data, if it has any.
 */
export function startBackend(answers: Record<string, unknown>) {
  const requests: unknown[][] = [];
  vi.stubGlobal(
    "fetch",
    async (path: string, { method, body }: RequestInit) => {
      const request = `${method} ${path}`;
      requests.push(body ? [request, JSON.parse(String(body))] : [request]);
      if (!(request in answers))
        throw new Error(`The test has no answer for ${request}`);
      const answer = answers[request];
      if (answer instanceof Response) return answer.clone();
      return answer === undefined
        ? new Response(null, { status: 204 })
        : Response.json(answer);
    },
  );
  return requests;
}

/** An error like those of the API. */
export function refusal(status: number, reasons: object) {
  return Response.json(reasons, { status });
}

/** Clicks the button with this text, and waits until the page has changed. */
export async function press(page: VueWrapper, text: string) {
  const button = page.findAll("button").find((found) => found.text() === text);
  if (!button) throw new Error(`The page has no button "${text}"`);
  await button.trigger("click");
  await flushPromises();
}
