export interface Session {
  /** Empty for a visitor */
  username: string;
}

export interface Team {
  id: string;
  name: string;
  /** What the user is in this team */
  role: "owner" | "member";
}

export interface Member {
  id: string;
  username: string;
  role: Team["role"];
}

export interface TeamDetails extends Team {
  /** Only the owner gets it */
  invite_code: string | null;
  members: Member[];
}

/** Sends a request to the API. If it fails, the error has a message for the user. */
export async function api<T = void>(
  method: "GET" | "POST" | "DELETE",
  path: string,
  data?: object,
): Promise<T> {
  const response = await fetch(`/api/${path}`, {
    method,
    headers: {
      "Content-Type": "application/json",
      "X-CSRFToken": csrfToken(),
    },
    body: data && JSON.stringify(data),
  });
  if (!response.ok) throw new Error(await explain(response));
  const answer = response.status === 204 ? undefined : await response.json();
  // SAFETY: The interfaces above describe the answers, see /api/docs/
  return answer as T;
}

/** Django sets this cookie, and wants to see it again in a header. Other websites cannot read it. */
function csrfToken(): string {
  return /(?:^|; )csrftoken=([^;]*)/.exec(document.cookie)?.[1] ?? "";
}

/** The API puts its reasons into "detail", or into a list for each field. */
async function explain(response: Response): Promise<string> {
  const answer: unknown = await response.json().catch(() => null);
  const reasons = answer ? Object.values(answer).flat() : [];
  return (
    reasons.join(" ") ||
    `The server has a problem (${response.status}). Try again later.`
  );
}
