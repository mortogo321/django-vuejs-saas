import { flushPromises, mount } from "@vue/test-utils";
import { expect, it, vi } from "vitest";
import TeamPage from "../src/TeamPage.vue";
import { press, refusal, startBackend } from "./helpers";

const ann = { id: "m1", username: "ann", role: "owner" };
const bob = { id: "m2", username: "bob", role: "member" };
const cid = { id: "m3", username: "cid", role: "member" };

const blue = { id: "blue", name: "Blue", role: "owner" };
const blueDetails = { ...blue, invite_code: "first", members: [ann, bob, cid] };

const red = { id: "red", name: "Red", role: "member" };
const redDetails = {
  ...red,
  invite_code: null,
  members: [{ ...bob, role: "owner" }, { ...ann, role: "member" }, cid],
};

/** Ann owns the team Blue, and is a member of the team Red. */
async function open(answers: Record<string, unknown>) {
  const requests = startBackend(answers);
  const page = mount(TeamPage, {
    props: { username: "ann" },
    attachTo: document.body,
  });
  await flushPromises();
  requests.length = 0;
  return { page, requests };
}

type Page = Awaited<ReturnType<typeof open>>["page"];

function members(page: Page) {
  return page
    .findAll("li")
    .map((row) => row.findAll("span, button").map((part) => part.text()));
}

function linkIn(page: Page) {
  const input = page.find<HTMLInputElement>("input[aria-label='Invite link']");
  return input.exists() ? input.element.value : undefined;
}

function answerQuestions(answer: boolean) {
  const confirm = vi.fn((_question: string) => answer);
  vi.stubGlobal("confirm", confirm);
  return confirm;
}

it("shows the owner the invite link, and buttons to remove the others", async () => {
  const { page } = await open({
    "GET /api/teams/": [blue],
    "GET /api/teams/blue/": blueDetails,
  });
  expect(page.get("h1").text()).toBe("Blue");
  expect(page.find("select").exists()).toBe(false);
  expect(members(page)).toEqual([
    ["ann", "owner"],
    ["bob", "member", "Remove"],
    ["cid", "member", "Remove"],
  ]);
  expect(linkIn(page)).toBe("http://localhost:3000/#invite=first");
});

it("shows members no invite link, and a button to leave", async () => {
  const { page } = await open({
    "GET /api/teams/": [red],
    "GET /api/teams/red/": redDetails,
  });
  expect(members(page)).toEqual([
    ["bob", "owner"],
    ["ann", "member", "Leave"],
    ["cid", "member"],
  ]);
  expect(linkIn(page)).toBeUndefined();
});

it("removes a member after a question, and shows the new invite link", async () => {
  const answers: Record<string, unknown> = {
    "GET /api/teams/": [blue],
    "GET /api/teams/blue/": blueDetails,
    "DELETE /api/teams/blue/members/m2/": undefined,
  };
  const { page, requests } = await open(answers);

  const question = answerQuestions(false);
  await press(page, "Remove");
  expect(question).toHaveBeenCalledExactlyOnceWith(
    "Remove bob from the team Blue? This also changes the invite link.",
  );
  expect(requests).toEqual([]);

  answerQuestions(true);
  answers["GET /api/teams/blue/"] = {
    ...blueDetails,
    invite_code: "second",
    members: [ann, cid],
  };
  await press(page, "Remove");
  expect(requests[0]).toEqual(["DELETE /api/teams/blue/members/m2/"]);
  expect(members(page)).toEqual([
    ["ann", "owner"],
    ["cid", "member", "Remove"],
  ]);
  expect(linkIn(page)).toBe("http://localhost:3000/#invite=second");
});

it("leaves the last team, and then offers to create one", async () => {
  const answers: Record<string, unknown> = {
    "GET /api/teams/": [red],
    "GET /api/teams/red/": redDetails,
    "DELETE /api/teams/red/members/m1/": undefined,
  };
  const { page, requests } = await open(answers);

  const question = answerQuestions(true);
  answers["GET /api/teams/"] = [];
  await press(page, "Leave");
  expect(question).toHaveBeenCalledExactlyOnceWith("Leave the team Red?");
  expect(requests).toEqual([
    ["DELETE /api/teams/red/members/m1/"],
    ["GET /api/teams/"],
  ]);
  expect(page.find("h1").exists()).toBe(false);
  expect(page.text()).toContain("You are not in a team yet.");
});

it("copies the invite link, and replaces it", async () => {
  const answers: Record<string, unknown> = {
    "GET /api/teams/": [blue],
    "GET /api/teams/blue/": blueDetails,
    "POST /api/teams/blue/invite-code/": undefined,
  };
  const { page, requests } = await open(answers);

  await press(page, "Copy the link");
  expect(await navigator.clipboard.readText()).toBe(
    "http://localhost:3000/#invite=first",
  );
  expect(page.text()).toContain("Copied");

  answers["GET /api/teams/blue/"] = { ...blueDetails, invite_code: "second" };
  await press(page, "Replace it with a new one");
  expect(requests[0]).toEqual(["POST /api/teams/blue/invite-code/"]);
  expect(linkIn(page)).toBe("http://localhost:3000/#invite=second");
  expect(page.text()).not.toContain("Copied");
});

it("switches to another team", async () => {
  const answers: Record<string, unknown> = {
    "GET /api/teams/": [blue, red],
    "GET /api/teams/blue/": blueDetails,
    "GET /api/teams/red/": redDetails,
    "POST /api/teams/red/switch/": undefined,
  };
  const { page, requests } = await open(answers);
  expect(page.findAll("option").map((option) => option.text())).toEqual([
    "Blue",
    "Red",
  ]);

  answers["GET /api/teams/"] = [red, blue];
  await page.get("select").setValue("red");
  await flushPromises();
  expect(requests[0]).toEqual(["POST /api/teams/red/switch/"]);
  expect(page.get("h1").text()).toBe("Red");
});

it("shows an error together with the state on the server", async () => {
  const answers: Record<string, unknown> = {
    "GET /api/teams/": [blue, red],
    "GET /api/teams/blue/": blueDetails,
    "POST /api/teams/red/switch/": refusal(404, {
      detail: "You are not in this team.",
    }),
  };
  const { page } = await open(answers);
  await page.get("select").setValue("red");
  await flushPromises();
  expect(page.get("[role=alert]").text()).toBe("You are not in this team.");
  expect(page.get("h1").text()).toBe("Blue");
  expect(page.get("select").element.value).toBe("blue");

  answers["POST /api/teams/red/switch/"] = undefined;
  await page.get("select").setValue("red");
  await flushPromises();
  expect(page.find("[role=alert]").exists()).toBe(false);
});

it("creates a team", async () => {
  const answers: Record<string, unknown> = {
    "GET /api/teams/": [],
    "GET /api/teams/blue/": blueDetails,
    "POST /api/teams/": blue,
  };
  const { page, requests } = await open(answers);
  const name = page.get<HTMLInputElement>(
    "input[aria-label='Name of the new team']",
  );

  await name.setValue("Blue");
  answers["GET /api/teams/"] = [blue];
  await press(page, "Create");
  expect(requests[0]).toEqual(["POST /api/teams/", { name: "Blue" }]);
  expect(page.get("h1").text()).toBe("Blue");
  expect(name.element.value).toBe("");
});

it("joins a team with the link, also when it opens in the same tab", async () => {
  const answers: Record<string, unknown> = {
    "GET /api/teams/": [],
    "GET /api/teams/red/": redDetails,
    "POST /api/teams/join/": red,
  };
  const { page, requests } = await open(answers);
  expect(page.text()).not.toContain("invited you");

  location.hash = "#invite=secret";
  await vi.waitFor(() => expect(page.text()).toContain("invited you"));
  answers["GET /api/teams/"] = [red];
  await press(page, "Join the team");
  expect(requests[0]).toEqual([
    "POST /api/teams/join/",
    { invite_code: "secret" },
  ]);
  expect(page.get("h1").text()).toBe("Red");
  expect(page.text()).not.toContain("invited you");
  expect(location.href).toBe("http://localhost:3000/");
});

it("forgets an invite that the user does not want", async () => {
  location.hash = "#invite=secret";
  const { page, requests } = await open({ "GET /api/teams/": [] });
  await press(page, "No, thanks");
  expect(page.text()).not.toContain("invited you");
  expect(location.href).toBe("http://localhost:3000/");
  expect(requests).toEqual([]);
});
