import { onMounted, onUnmounted, ref } from "vue";

/** Browsers keep the part after the # to themselves, so the code gets into no server log. */
export function inviteLink(code: string): string {
  return `${location.origin}/#invite=${code}`;
}

function readCode(): string {
  return new URLSearchParams(location.hash.slice(1)).get("invite") ?? "";
}

/** The code of the invite link in the address bar, or nothing. */
export function useInvite() {
  const code = ref(readCode());

  function update() {
    code.value = readCode();
  }

  // Opening a link in the same tab changes only the hash, and does not load the page again
  onMounted(() => addEventListener("hashchange", update));
  onUnmounted(() => removeEventListener("hashchange", update));

  function forget() {
    history.replaceState(null, "", location.pathname);
    update();
  }

  return { code, forget };
}
