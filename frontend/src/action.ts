import { ref } from "vue";

/** Runs the requests of a component. It can turn off its buttons meanwhile, and show the error. */
export function useAction() {
  const busy = ref(false);
  const error = ref("");

  async function run(action: () => Promise<unknown>): Promise<void> {
    busy.value = true;
    error.value = "";
    try {
      await action();
    } catch (reason) {
      error.value = reason instanceof Error ? reason.message : String(reason);
    } finally {
      busy.value = false;
    }
  }

  return { busy, error, run };
}
