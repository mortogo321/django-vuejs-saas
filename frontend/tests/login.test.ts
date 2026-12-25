import { mount } from "@vue/test-utils";
import { expect, it } from "vitest";
import LoginForm from "../src/LoginForm.vue";
import { press, refusal, startBackend } from "./helpers";

function open() {
  // In the document, because only there a click on the button submits the form
  return mount(LoginForm, { attachTo: document.body });
}

async function fillIn(page: ReturnType<typeof open>) {
  await page.get("input[name=username]").setValue("ann");
  await page.get("input[name=password]").setValue("correct horse");
}

it("logs in", async () => {
  const requests = startBackend({ "POST /api/session/": { username: "ann" } });
  const page = open();
  await fillIn(page);
  await press(page, "Log in");

  expect(requests).toEqual([
    ["POST /api/session/", { username: "ann", password: "correct horse" }],
  ]);
  expect(page.emitted("login")).toEqual([[{ username: "ann" }]]);
});

it("creates an account", async () => {
  const requests = startBackend({ "POST /api/users/": { username: "ann" } });
  const page = open();
  await press(page, "Create an account");
  await fillIn(page);
  await press(page, "Create account");

  expect(requests).toEqual([
    ["POST /api/users/", { username: "ann", password: "correct horse" }],
  ]);
  expect(page.emitted("login")).toEqual([[{ username: "ann" }]]);
});

it("needs a name and a password", async () => {
  const requests = startBackend({});
  await press(open(), "Log in");
  expect(requests).toEqual([]);
});

it("shows why the login failed, until the visitor changes to the other form", async () => {
  startBackend({
    "POST /api/session/": refusal(403, { detail: "Wrong password." }),
  });
  const page = open();
  await fillIn(page);
  await press(page, "Log in");
  expect(page.get("[role=alert]").text()).toBe("Wrong password.");
  expect(page.emitted("login")).toBeUndefined();

  await press(page, "Create an account");
  expect(page.find("[role=alert]").exists()).toBe(false);
});

it("tells visitors with an invite link what to do", async () => {
  expect(open().text()).not.toContain("invited you");
  location.hash = "#invite=secret";
  expect(open().text()).toContain("Somebody invited you to a team.");
});
