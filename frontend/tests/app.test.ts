import { flushPromises, mount } from "@vue/test-utils";
import { expect, it } from "vitest";
import App from "../src/App.vue";
import { press, startBackend } from "./helpers";

async function open() {
  const page = mount(App, { attachTo: document.body });
  await flushPromises();
  return page;
}

it("shows visitors the login, and users their teams", async () => {
  startBackend({
    "GET /api/session/": { username: "" },
    "POST /api/session/": { username: "ann" },
    "GET /api/teams/": [],
  });
  const page = await open();
  expect(page.get("h1").text()).toBe("Log in");

  await page.get("input[name=username]").setValue("ann");
  await page.get("input[name=password]").setValue("correct horse");
  await press(page, "Log in");
  expect(page.get("header").text()).toContain("ann");
  expect(page.text()).toContain("You are not in a team yet.");
});

it("logs out", async () => {
  const requests = startBackend({
    "GET /api/session/": { username: "ann" },
    "GET /api/teams/": [],
    "DELETE /api/session/": undefined,
  });
  const page = await open();
  await press(page, "Log out");
  expect(requests.at(-1)).toEqual(["DELETE /api/session/"]);
  expect(page.get("h1").text()).toBe("Log in");
  expect(page.get("header").text()).not.toContain("ann");
});

it("says so when the server does not work", async () => {
  startBackend({ "GET /api/session/": new Response("", { status: 502 }) });
  const page = await open();
  expect(page.get("main").text()).toBe(
    "The server has a problem (502). Try again later.",
  );
});
