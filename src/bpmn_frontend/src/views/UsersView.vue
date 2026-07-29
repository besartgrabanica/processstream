<template>
  <div class="app-layout">
    <Sidebar />
    <div class="users-content">
      <div class="content-header">
        <h1 class="content-title">Users</h1>
        <v-btn color="primary" variant="elevated" @click="openInviteDialog">
          Invite user
        </v-btn>
      </div>

      <div v-if="isLoading" class="state-container">
        <v-progress-circular indeterminate color="primary" size="40" />
      </div>

      <template v-else>
        <div class="section-card">
          <div class="section-header">
            <v-icon icon="mdi-account-multiple-outline" size="18" class="section-icon" />
            <span class="section-title">Users</span>
            <span class="count-badge">{{ users.length }}</span>
          </div>
          <table class="data-table">
            <thead>
              <tr>
                <th>Username</th>
                <th>Role</th>
                <th>Status</th>
                <th>Created</th>
                <th class="text-end">Actions</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="user in users" :key="user.id">
                <td>
                  <div class="user-cell">
                    <div class="avatar-circle">{{ initials(user.name) }}</div>
                    <div class="user-cell-text">
                      <div class="user-name">
                        {{ user.name }}
                        <span v-if="user.id === authState.user?.id" class="tag-chip tag-chip--accent">you</span>
                      </div>
                      <div class="user-email">{{ user.email }}</div>
                    </div>
                  </div>
                </td>
                <td>
                  <span class="role-badge" :class="`role-badge--${user.role}`">
                    {{ user.role }}
                  </span>
                </td>
                <td>
                  <span class="status-label">
                    <span
                      class="status-dot"
                      :class="user.is_active ? 'status-dot--active' : 'status-dot--inactive'"
                    />
                    {{ user.is_active ? 'Active' : 'Deactivated' }}
                  </span>
                </td>
                <td class="text-muted">{{ formatDate(user.created_at) }}</td>
                <td class="text-end">
                  <div v-if="canManage(user)" class="row-actions">
                    <v-btn
                      variant="outlined"
                      size="small"
                      color="default"
                      class="edit-button"
                      @click="openEditDialog(user)"
                    >
                      Edit
                    </v-btn>
                    <v-tooltip text="Delete user" location="bottom">
                      <template v-slot:activator="{ props }">
                        <v-btn
                          v-bind="props"
                          icon="mdi-trash-can-outline"
                          variant="text"
                          size="small"
                          color="error"
                          @click="confirmDeleteUser(user)"
                        />
                      </template>
                    </v-tooltip>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <div v-if="pendingInvitations.length > 0" class="section-card">
          <div class="section-header">
            <v-icon icon="mdi-email-fast-outline" size="18" class="section-icon" />
            <span class="section-title">Pending Invitations</span>
            <span class="count-badge">{{ pendingInvitations.length }}</span>
          </div>
          <table class="data-table">
            <thead>
              <tr>
                <th>Email</th>
                <th>Role</th>
                <th>Expires</th>
                <th class="text-end">Actions</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="invitation in pendingInvitations" :key="invitation.id">
                <td>{{ invitation.email }}</td>
                <td>
                  <span class="role-badge" :class="`role-badge--${invitation.role}`">
                    {{ invitation.role }}
                  </span>
                </td>
                <td class="text-muted">{{ formatDate(invitation.expires_at) }}</td>
                <td class="text-end">
                  <v-tooltip text="Delete invitation" location="bottom">
                    <template v-slot:activator="{ props }">
                      <v-btn
                        v-bind="props"
                        @click="confirmDeleteInvitation(invitation)"
                        icon="mdi-trash-can-outline"
                        variant="text"
                        size="small"
                        color="error"
                      />
                    </template>
                  </v-tooltip>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <div class="section-card">
          <div class="section-header">
            <v-icon icon="mdi-shield-check-outline" size="18" class="section-icon" />
            <span class="section-title">Role Reference</span>
          </div>
          <div class="role-reference-body">
            <div v-for="item in roleReference" :key="item.role" class="role-ref-item">
              <span class="role-badge" :class="`role-badge--${item.role}`">{{ item.role }}</span>
              <span class="role-ref-text">{{ item.description }}</span>
            </div>
          </div>
        </div>
      </template>
    </div>

    <v-dialog v-model="showInviteDialog" max-width="480">
      <v-card>
        <v-card-title class="text-h5 pa-4">Invite user</v-card-title>
        <v-card-text class="pa-4">
          <v-text-field
            v-model="inviteEmail"
            label="Email"
            type="email"
            variant="outlined"
            density="comfortable"
            class="mb-3"
            autofocus
          />
          <v-select
            v-model="inviteRole"
            label="Role"
            :items="assignableRoles"
            variant="outlined"
            density="comfortable"
          />

          <v-alert v-if="inviteError" type="error" variant="tonal" class="mt-2">
            {{ inviteError }}
          </v-alert>

          <div v-if="lastInviteUrl" class="invite-link-box">
            <p class="invite-link-label">
              {{ lastInviteEmailConfigured ? 'Email sent. Backup link:' : 'Email not configured — share this link:' }}
            </p>
            <v-text-field
              :model-value="lastInviteUrl"
              readonly
              variant="outlined"
              density="compact"
              hide-details
            >
              <template v-slot:append-inner>
                <v-btn icon="mdi-content-copy" size="small" variant="text" @click="copyInviteLink" />
              </template>
            </v-text-field>
          </div>
        </v-card-text>
        <v-card-actions class="pa-4">
          <v-spacer />
          <v-btn variant="text" @click="showInviteDialog = false">Close</v-btn>
          <v-btn
            color="primary"
            variant="elevated"
            :disabled="!inviteEmail.trim() || !inviteRole || isInviting"
            :loading="isInviting"
            @click="submitInvite"
          >
            Send invite
          </v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>

    <v-dialog v-model="showEditDialog" max-width="420">
      <v-card>
        <v-card-title class="text-h6 pa-4">Edit user</v-card-title>
        <v-card-text class="pa-4">
          <p class="edit-target-label">{{ editTarget?.name }} · {{ editTarget?.email }}</p>
          <v-select
            v-model="editRole"
            label="Role"
            :items="editRoleOptions"
            variant="outlined"
            density="comfortable"
            class="mb-3"
          />
          <v-switch
            v-model="editIsActive"
            :label="editIsActive ? 'Active' : 'Deactivated'"
            color="primary"
            density="comfortable"
            hide-details
          />
        </v-card-text>
        <v-card-actions class="pa-4">
          <v-spacer />
          <v-btn variant="text" @click="showEditDialog = false" :disabled="isSavingEdit">Cancel</v-btn>
          <v-btn
            color="primary"
            variant="elevated"
            :loading="isSavingEdit"
            @click="submitEditUser"
          >
            Save
          </v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>

    <v-dialog v-model="showDeleteDialog" max-width="420">
      <v-card>
        <v-card-title class="text-h6 pa-4">Delete user</v-card-title>
        <v-card-text class="pa-4">
          <p>
            Are you sure you want to permanently delete
            "{{ deleteTarget?.name }}" ({{ deleteTarget?.email }})?
          </p>
          <p class="delete-warning">
            This cannot be undone. If you just want to revoke access, use
            Deactivate in the Edit dialog instead.
          </p>
        </v-card-text>
        <v-card-actions class="pa-4">
          <v-spacer />
          <v-btn variant="text" @click="showDeleteDialog = false" :disabled="isDeletingUser">Cancel</v-btn>
          <v-btn
            color="error"
            variant="elevated"
            :loading="isDeletingUser"
            @click="performDeleteUser"
          >
            Delete permanently
          </v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>

    <v-dialog v-model="showDeleteInvitationDialog" max-width="420">
      <v-card>
        <v-card-title class="text-h6 pa-4">Delete invitation</v-card-title>
        <v-card-text class="pa-4">
          <p>
            Are you sure you want to delete the pending invitation for
            "{{ deleteInvitationTarget?.email }}"?
          </p>
          <p class="delete-warning">
            They won't be able to use the invite link anymore. You can always
            send a new invite later.
          </p>
        </v-card-text>
        <v-card-actions class="pa-4">
          <v-spacer />
          <v-btn variant="text" @click="showDeleteInvitationDialog = false" :disabled="isDeletingInvitation">Cancel</v-btn>
          <v-btn
            color="error"
            variant="elevated"
            :loading="isDeletingInvitation"
            @click="performDeleteInvitation"
          >
            Delete invitation
          </v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>

    <v-snackbar v-model="snackbar.show" :color="snackbar.color" :timeout="3000">
      {{ snackbar.text }}
    </v-snackbar>
  </div>
</template>

<script>
import Sidebar from '../components/Sidebar.vue';
import { authState, ROLE_LEVEL } from '../utils/auth';
import {
  listUsers,
  getAssignableRoles,
  updateUser,
  deleteUser,
  sendInvite,
  listPendingInvitations,
  revokeInvitation,
} from '../utils/users';

export default {
  name: 'UsersView',
  components: {
    Sidebar,
  },
  data() {
    return {
      authState,
      users: [],
      pendingInvitations: [],
      isLoading: true,
      assignableRoles: [],
      showInviteDialog: false,
      inviteEmail: '',
      inviteRole: null,
      isInviting: false,
      inviteError: '',
      lastInviteUrl: '',
      lastInviteEmailConfigured: false,
      editTarget: null,
      editRole: null,
      editIsActive: true,
      showEditDialog: false,
      isSavingEdit: false,
      deleteTarget: null,
      showDeleteDialog: false,
      isDeletingUser: false,
      deleteInvitationTarget: null,
      showDeleteInvitationDialog: false,
      isDeletingInvitation: false,
      roleReference: [
        { role: 'viewer', description: 'Read-only access. Cannot make any changes.' },
        { role: 'editor', description: 'Full access to create, edit, save, and delete BPMN diagrams.' },
        { role: 'admin', description: 'Editor, plus can invite and manage viewers and editors.' },
        { role: 'superadmin', description: 'Admin, plus can manage admins and configure the AI model.' },
      ],
      snackbar: {
        show: false,
        text: '',
        color: 'success',
      },
    };
  },
  computed: {
    editRoleOptions() {
      if (!this.editTarget) return [];
      return Array.from(new Set([this.editTarget.role, ...this.assignableRoles]));
    },
  },
  mounted() {
    this.fetchUsers();
    this.fetchPendingInvitations();
    this.fetchAssignableRoles();
  },
  methods: {
    showSnackbar(text, color = 'success') {
      this.snackbar.text = text;
      this.snackbar.color = color;
      this.snackbar.show = true;
    },
    initials(name) {
      return (name || '?').trim().charAt(0).toUpperCase();
    },
    formatDate(isoString) {
      return new Date(isoString).toLocaleDateString(undefined, {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
      });
    },
    async fetchUsers() {
      this.isLoading = true;
      try {
        this.users = await listUsers();
      } catch (error) {
        console.error('Failed to load users:', error);
        this.showSnackbar('Failed to load users', 'error');
      } finally {
        this.isLoading = false;
      }
    },
    async fetchPendingInvitations() {
      try {
        this.pendingInvitations = await listPendingInvitations();
      } catch (error) {
        console.error('Failed to load pending invitations:', error);
      }
    },
    async fetchAssignableRoles() {
      try {
        this.assignableRoles = await getAssignableRoles();
      } catch (error) {
        console.error('Failed to load assignable roles:', error);
      }
    },
    canManage(user) {
      if (!authState.user) return false;
      if (user.id === authState.user.id) return false;
      if (user.role === 'superadmin') return false;
      if (
        authState.user.role === 'admin' &&
        ROLE_LEVEL[user.role] >= ROLE_LEVEL.admin
      ) {
        return false;
      }
      return true;
    },
    openInviteDialog() {
      this.inviteEmail = '';
      this.inviteRole = this.assignableRoles[0] || null;
      this.inviteError = '';
      this.lastInviteUrl = '';
      this.showInviteDialog = true;
    },
    async submitInvite() {
      if (!this.inviteEmail.trim() || !this.inviteRole) return;

      this.isInviting = true;
      this.inviteError = '';

      try {
        const result = await sendInvite(this.inviteEmail.trim(), this.inviteRole);
        this.lastInviteUrl = result.invite_url;
        this.lastInviteEmailConfigured = result.email_configured;
        this.showSnackbar('Invitation sent');
        this.fetchPendingInvitations();
      } catch (error) {
        this.inviteError = error?.message || 'Failed to send invite';
      } finally {
        this.isInviting = false;
      }
    },
    async copyInviteLink() {
      try {
        await navigator.clipboard.writeText(this.lastInviteUrl);
        this.showSnackbar('Link copied to clipboard');
      } catch (error) {
        console.error('Failed to copy link:', error);
      }
    },
    openEditDialog(user) {
      this.editTarget = user;
      this.editRole = user.role;
      this.editIsActive = user.is_active;
      this.showEditDialog = true;
    },
    async submitEditUser() {
      this.isSavingEdit = true;
      try {
        const updated = await updateUser(this.editTarget.id, {
          role: this.editRole,
          isActive: this.editIsActive,
        });
        const index = this.users.findIndex((u) => u.id === this.editTarget.id);
        if (index !== -1) this.users[index] = updated;
        this.showSnackbar('User updated');
        this.showEditDialog = false;
      } catch (error) {
        console.error('Failed to update user:', error);
        this.showSnackbar(error?.message || 'Failed to update user', 'error');
      } finally {
        this.isSavingEdit = false;
      }
    },
    confirmDeleteUser(user) {
      this.deleteTarget = user;
      this.showDeleteDialog = true;
    },
    async performDeleteUser() {
      this.isDeletingUser = true;
      try {
        await deleteUser(this.deleteTarget.id);
        this.users = this.users.filter((u) => u.id !== this.deleteTarget.id);
        this.showSnackbar('User deleted');
        this.showDeleteDialog = false;
      } catch (error) {
        console.error('Failed to delete user:', error);
        this.showSnackbar(error?.message || 'Failed to delete user', 'error');
      } finally {
        this.isDeletingUser = false;
        this.deleteTarget = null;
      }
    },
    confirmDeleteInvitation(invitation) {
      this.deleteInvitationTarget = invitation;
      this.showDeleteInvitationDialog = true;
    },
    async performDeleteInvitation() {
      this.isDeletingInvitation = true;
      try {
        await revokeInvitation(this.deleteInvitationTarget.id);
        this.pendingInvitations = this.pendingInvitations.filter(
          (i) => i.id !== this.deleteInvitationTarget.id
        );
        this.showSnackbar('Invitation deleted');
        this.showDeleteInvitationDialog = false;
      } catch (error) {
        console.error('Failed to delete invitation:', error);
        this.showSnackbar(error?.message || 'Failed to delete invitation', 'error');
      } finally {
        this.isDeletingInvitation = false;
        this.deleteInvitationTarget = null;
      }
    },
  },
};
</script>

<style scoped>
.app-layout {
  display: flex;
  flex-direction: row;
  height: 100vh;
  background-color: var(--ps-background);
  overflow: hidden;
}

.users-content {
  flex: 1;
  min-width: 0;
  padding: 32px;
  overflow-y: auto;
}

.content-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 24px;
  max-width: 960px;
}

.content-title {
  font-family: 'Outfit', sans-serif;
  font-weight: 700;
  font-size: 1.5rem;
  color: var(--ps-foreground);
  margin: 0;
}

.state-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  padding: 64px 0;
}

/* Section cards */
.section-card {
  max-width: 960px;
  background-color: var(--ps-card);
  border: 1px solid var(--ps-border);
  border-radius: var(--ps-radius);
  box-shadow: var(--ps-shadow-card);
  overflow: hidden;
  margin-bottom: 24px;
}

.section-header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 14px 20px;
  border-bottom: 1px solid var(--ps-border);
}

.section-icon {
  color: var(--ps-muted);
}

.section-title {
  font-family: 'Outfit', sans-serif;
  font-weight: 600;
  font-size: 0.9rem;
  color: var(--ps-foreground);
}

.count-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 20px;
  height: 20px;
  padding: 0 6px;
  border-radius: 999px;
  background: var(--ps-muted-bg);
  color: var(--ps-muted);
  font-size: 0.72rem;
  font-weight: 700;
}

.data-table {
  width: 100%;
  border-collapse: collapse;
}

.data-table thead tr {
  background: var(--ps-muted-bg);
}

.data-table th {
  text-align: left;
  padding: 10px 20px;
  font-size: 0.7rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--ps-muted);
  border-bottom: 1px solid var(--ps-border);
}

.data-table td {
  padding: 10px 20px;
  border-bottom: 1px solid var(--ps-border);
  font-size: 0.875rem;
  vertical-align: middle;
}

.data-table tbody tr:last-child td {
  border-bottom: none;
}

.text-end {
  text-align: right;
}

.text-muted {
  color: var(--ps-muted);
}

.user-cell {
  display: flex;
  align-items: center;
  gap: 10px;
}

.avatar-circle {
  width: 36px;
  height: 36px;
  border-radius: 8px;
  background-color: var(--ps-primary);
  color: #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  font-size: 0.9rem;
  flex-shrink: 0;
}

.user-cell-text {
  min-width: 0;
}

.user-name {
  font-family: 'Outfit', sans-serif;
  font-weight: 600;
  color: var(--ps-foreground);
  display: flex;
  align-items: center;
  gap: 6px;
}

.user-email {
  font-size: 0.78rem;
  color: var(--ps-muted);
}

.row-actions {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 4px;
}

.edit-button {
  text-transform: none;
  letter-spacing: normal;
}

/* Tag chips (e.g. "you") */
.tag-chip {
  display: inline-block;
  padding: 1px 8px;
  border-radius: 999px;
  font-size: 0.62rem;
  font-weight: 600;
  border: 1px solid var(--ps-border);
  color: var(--ps-muted);
  background: transparent;
}

.tag-chip--accent {
  color: var(--ps-primary);
  border-color: var(--ps-primary);
}

/* Role badges: muted outline, bolder toward the accent as privilege rises */
.role-badge {
  display: inline-block;
  padding: 2px 10px;
  border-radius: 999px;
  font-size: 0.72rem;
  font-weight: 600;
  text-transform: capitalize;
  border: 1px solid var(--ps-border);
  background: transparent;
  color: var(--ps-muted);
  white-space: nowrap;
}

.role-badge--editor {
  color: var(--ps-foreground);
}

.role-badge--admin {
  color: var(--ps-primary);
  border-color: var(--ps-primary);
}

.role-badge--superadmin {
  background: var(--ps-primary);
  color: #ffffff;
  border-color: var(--ps-primary);
}

/* Status dot + label */
.status-label {
  font-size: 0.75rem;
  font-weight: 600;
  color: var(--ps-muted);
  display: inline-flex;
  align-items: center;
}

.status-dot {
  display: inline-block;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  margin-right: 6px;
  flex-shrink: 0;
}

.status-dot--active {
  background: #16a34a;
}

.status-dot--inactive {
  background: var(--ps-muted);
}

.invite-link-box {
  margin-top: 16px;
}

.invite-link-label {
  font-size: 0.8rem;
  color: var(--ps-muted);
  margin: 0 0 6px;
}

.edit-target-label {
  font-size: 0.8rem;
  color: var(--ps-muted);
  margin: 0 0 16px;
}

.delete-warning {
  font-size: 0.8rem;
  color: var(--ps-muted);
  margin: 8px 0 0;
}

/* Role reference legend */
.role-reference-body {
  padding: 16px 20px;
  display: flex;
  flex-wrap: wrap;
  gap: 14px 28px;
}

.role-ref-item {
  display: flex;
  align-items: center;
  gap: 10px;
  flex: 1 1 260px;
}

.role-ref-text {
  font-size: 0.8rem;
  color: var(--ps-muted);
}
</style>
