<script setup lang="ts">
import { ref } from "vue";
import { useAction } from "./action";
import { api, type Session } from "./api";
import { useInvite } from "./invite";

const emit = defineEmits<{ login: [session: Session] }>();

const { busy, error, run } = useAction();
const { code: inviteCode } = useInvite();
const isNew = ref(false);
const username = ref("");
const password = ref("");

function submit() {
  return run(async () => {
    const session = await api<Session>(
      "POST",
      isNew.value ? "users/" : "session/",
      { username: username.value, password: password.value },
    );
    emit("login", session);
  });
}

function toggle() {
  isNew.value = !isNew.value;
  error.value = "";
}
</script>

<template>
  <form class="card login" @submit.prevent="submit">
    <h1>{{ isNew ? "Create an account" : "Log in" }}</h1>
    <p v-if="inviteCode">
      Somebody invited you to a team. Log in or create an account to join it.
    </p>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <label>
      User name
      <input
        v-model="username"
        name="username"
        autocomplete="username"
        autocapitalize="none"
        required
      />
    </label>
    <label>
      Password
      <input
        v-model="password"
        name="password"
        type="password"
        :autocomplete="isNew ? 'new-password' : 'current-password'"
        required
      />
    </label>
    <button class="primary" :disabled="busy">
      {{ isNew ? "Create account" : "Log in" }}
    </button>
    <p>
      {{ isNew ? "Do you have an account?" : "Are you new here?" }}
      <button type="button" class="link" @click="toggle">
        {{ isNew ? "Log in" : "Create an account" }}
      </button>
    </p>
  </form>
</template>
