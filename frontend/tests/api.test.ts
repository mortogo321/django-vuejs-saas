import { afterEach, expect, it, vi } from "vitest";
import { api } from "../src/api";

afterEach(() => {
  vi.unstubAllGlobals();
});

function answerWith(answer: Response) {
  const fetch = vi.fn(async (_path: string, _init: RequestInit) => answer);
  vi.stubGlobal("fetch", fetch);
  return fetch;
}

it("sends JSON with the CSRF token, and returns the answer", async () => {
  // biome-ignore lint/suspicious/noDocumentCookie: The Cookie Store API needs HTTPS
  document.cookie = "not-the-csrftoken=wrong";
  // biome-ignore lint/suspicious/noDocumentCookie: The Cookie Store API needs HTTPS
  document.cookie = "csrftoken=right";
  const fetch = answerWith(Response.json({ id: "1" }, { status: 201 }));

  expect(await api("POST", "teams/", { name: "Blue" })).toEqual({ id: "1" });
  expect(fetch).toHaveBeenCalledExactlyOnceWith("/api/teams/", {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-CSRFToken": "right" },
    body: '{"name":"Blue"}',
  });
});

it("returns nothing when the answer is empty", async () => {
  answerWith(new Response(null, { status: 204 }));
  expect(await api("DELETE", "session/")).toBeUndefined();
});

it.each([
  [
    "a reason",
    Response.json({ detail: "You are not in this team." }, { status: 404 }),
    "You are not in this team.",
  ],
  [
    "reasons for several fields",
    Response.json(
      {
        username: ["This user name is taken."],
        password: ["Too short.", "Too common."],
      },
      { status: 400 },
    ),
    "This user name is taken. Too short. Too common.",
  ],
  [
    "no JSON",
    new Response("<h1>Bad Gateway</h1>", { status: 502 }),
    "The server has a problem (502). Try again later.",
  ],
])("explains an error with %s", async (_name, answer, message) => {
  answerWith(answer);
  await expect(api("GET", "teams/")).rejects.toThrow(new Error(message));
});
