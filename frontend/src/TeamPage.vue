<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { useAction } from "./action";
import { api, type Member, type Team, type TeamDetails } from "./api";
import { inviteLink, useInvite } from "./invite";

const { username } = defineProps<{ username: string }>();

const { busy, error, run } = useAction();
const invite = useInvite();
const teams = ref<Team[]>();
const team = ref<TeamDetails>();
const newName = ref("");
const copied = ref(false);

onMounted(() => run(load));

async function load() {
  const list = await api<Team[]>("GET", "teams/");
  // The first one is the active team
  const [active] = list;
  team.value = active && (await api<TeamDetails>("GET", `teams/${active.id}/`));
  teams.value = list;
  copied.value = false;
}

/** Shows the new state afterwards, also after an error: somebody else may have changed the team. */
function change(action: () => Promise<unknown>) {
  return run(() => action().finally(load));
}

const activeId = computed({
  get: () => team.value?.id,
  set: (id) => change(() => api("POST", `teams/${id}/switch/`)),
});

function create() {
  return change(async () => {
    await api("POST", "teams/", { name: newName.value });
    newName.value = "";
  });
}

function join() {
  return change(async () => {
    await api("POST", "teams/join/", { invite_code: invite.code.value });
    invite.forget();
  });
}

function remove({ id: teamId, name }: Team, member: Member) {
  const question =
    member.username === username
      ? `Leave the team ${name}?`
      : `Remove ${member.username} from the team ${name}? This also changes the invite link.`;
  if (!confirm(question)) return;
  return change(() => api("DELETE", `teams/${teamId}/members/${member.id}/`));
}

function copy(code: string) {
  return run(async () => {
    await navigator.clipboard.writeText(inviteLink(code));
    copied.value = true;
  });
}
</script>

<template>
  <p v-if="error" class="error" role="alert">{{ error }}</p>

  <section v-if="invite.code.value" class="card">
    <h2>Somebody invited you to a team</h2>
    <div class="row">
      <button type="button" class="primary" :disabled="busy" @click="join">
        Join the team
      </button>
      <button type="button" @click="invite.forget">No, thanks</button>
    </div>
  </section>

  <template v-if="team">
    <div class="row title">
      <h1>{{ team.name }}</h1>
      <label v-if="teams && teams.length > 1">
        Switch team
        <select v-model="activeId" :disabled="busy">
          <option v-for="{ id, name } in teams" :key="id" :value="id">
            {{ name }}
          </option>
        </select>
      </label>
    </div>

    <section class="card">
      <h2>Members</h2>
      <ul>
        <li v-for="member in team.members" :key="member.id" class="row">
          <span>{{ member.username }}</span>
          <span class="role">{{ member.role }}</span>
          <button
            v-if="member.role === 'member' && (team.role === 'owner' || member.username === username)"
            type="button"
            class="danger"
            :disabled="busy"
            @click="remove(team, member)"
          >
            {{ member.username === username ? "Leave" : "Remove" }}
          </button>
        </li>
      </ul>
    </section>

    <section v-if="team.invite_code" class="card">
      <h2>Invite people</h2>
      <p>Everybody with this link can join the team.</p>
      <input :value="inviteLink(team.invite_code)" aria-label="Invite link" readonly />
      <div class="row">
        <button type="button" @click="copy(team.invite_code)">
          {{ copied ? "Copied" : "Copy the link" }}
        </button>
        <button
          type="button"
          :disabled="busy"
          @click="change(() => api('POST', `teams/${activeId}/invite-code/`))"
        >
          Replace it with a new one
        </button>
      </div>
    </section>
  </template>

  <form v-if="teams" class="card" @submit.prevent="create">
    <h2>Create a team</h2>
    <p v-if="!team">
      You are not in a team yet. Create one, or ask somebody for an invite link.
    </p>
    <div class="row">
      <input
        v-model="newName"
        aria-label="Name of the new team"
        placeholder="Name"
        maxlength="100"
        required
      />
      <button class="primary" :disabled="busy">Create</button>
    </div>
  </form>
</template>
