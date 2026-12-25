<script setup lang="ts">
import { onMounted, ref } from "vue";
import { useAction } from "./action";
import { api, type Session } from "./api";
import LoginForm from "./LoginForm.vue";
import TeamPage from "./TeamPage.vue";

const { busy, error, run } = useAction();
const session = ref<Session>();

onMounted(() =>
  run(async () => {
    session.value = await api<Session>("GET", "session/");
  }),
);

function logOut() {
  return run(async () => {
    await api("DELETE", "session/");
    session.value = { username: "" };
  });
}
</script>

<template>
  <header>
    <strong>Django Vue SaaS</strong>
    <template v-if="session?.username">
      <span class="user">{{ session.username }}</span>
      <button type="button" :disabled="busy" @click="logOut">Log out</button>
    </template>
  </header>

  <main>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <template v-if="session">
      <TeamPage v-if="session.username" :username="session.username" />
      <LoginForm v-else @login="session = $event" />
    </template>
    <p v-else-if="busy">Loading…</p>
  </main>

  <footer>
    <a href="/api/docs/">API documentation</a>
    <a href="/admin/">Admin pages</a>
  </footer>
</template>
