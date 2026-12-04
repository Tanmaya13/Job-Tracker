import { useRef, useState, type FormEvent } from "react";
import { api, ApiError, errorMessage } from "../api";
import ConfirmDialog from "../components/ConfirmDialog";
import FormField from "../components/FormField";
import PageHeader from "../components/PageHeader";
import Skeleton from "../components/Skeleton";
import { useToast } from "../context/ToastContext";
import { formatDate } from "../format";
import type { Page, Saved } from "../types";
import { useLoad } from "../useLoad";
import { useTitle } from "../useTitle";

type Invite = { id: number; email: string; invited_by: string | null; joined: boolean; created_on: string };
type User = { id: number; email: string; is_active: boolean; date_joined: string; last_login: string | null };

const EMAIL_FAILED_MESSAGE = "Invite added, but the notice email could not be sent.";

export default function Invites() {
  useTitle("Invites");
  const { showToast } = useToast();
  const invites = useLoad(() => api.post<Page<Invite>>("invite/list", { page_size: 200, order_by: "created_on", order_type: "desc" }), []);
  const users = useLoad(() => api.post<Page<User>>("user/list", { page_size: 200, order_by: "email" }), []);

  const [email, setEmail] = useState("");
  const [emailErrors, setEmailErrors] = useState<string[]>([]);
  const [revoking, setRevoking] = useState<Invite | null>(null);
  const [toggling, setToggling] = useState<User | null>(null);
  const [busy, setBusy] = useState(false);
  const busyRef = useRef(false); // one request at a time on this page

  // Runs one API call, shows the backend message, then reloads both lists. Returns true if it worked.
  async function run(call: () => Promise<{ message?: string }>) {
    if (busyRef.current) return false;
    busyRef.current = true;
    setBusy(true);
    let ok = false;
    try {
      const result = await call();
      if (result?.message) {
        showToast(result.message, { kind: result.message === EMAIL_FAILED_MESSAGE ? "info" : "success" });
      }
      invites.reload();
      users.reload();
      ok = true;
    } catch (e) {
      if (e instanceof ApiError && e.fieldErrors.email) setEmailErrors(e.fieldErrors.email);
      showToast(errorMessage(e),{ kind: "error" });
    }
    busyRef.current = false;
    setBusy(false);
    return ok;
  }

  async function add(event: FormEvent) {
    event.preventDefault();
    setEmailErrors([]);
    if (await run(() => api.post<Saved<Invite>>("invite", { email: email.trim() }))) setEmail("");
  }

  function inviteBody() {
    if (invites.error && !invites.data) {
      return (
        <p>
          {invites.error.message}{" "}
          <button type="button" className="btn btn-link p-0 align-baseline" onClick={invites.reload}>
            Try again
          </button>
        </p>
      );
    }
    if (!invites.data) return <Skeleton lines={3} height={24} />;
    if (invites.data.results.length === 0) return <p className="text-muted-jt mb-0">No invites yet.</p>;
    return (
      <div className="table-responsive">
        <table className="dash-table">
          <thead>
            <tr className="text-muted-jt text-start">
              <th>Email</th>
              <th>Invited by</th>
              <th>Joined</th>
              <th>Added</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {invites.data.results.map((i) => (
              <tr key={i.id}>
                <td>{i.email}</td>
                <td>{i.invited_by ?? "-"}</td>
                <td>{i.joined ? "Yes" : "No"}</td>
                <td className="num">{formatDate(i.created_on)}</td>
                <td className="text-end">
                  {!i.joined && (
                    <button
                      type="button"
                      className="btn btn-sm btn-outline-danger"
                      aria-label={`Revoke invite ${i.email}`}
                      disabled={busy}
                      onClick={() => setRevoking(i)}
                    >
                      Revoke
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    );
  }

  function userBody() {
    if (users.error && !users.data) {
      return (
        <p>
          {users.error.message}{" "}
          <button type="button" className="btn btn-link p-0 align-baseline" onClick={users.reload}>
            Try again
          </button>
        </p>
      );
    }
    if (!users.data) return <Skeleton lines={3} height={24} />;
    if (users.data.results.length === 0) return <p className="text-muted-jt mb-0">No users yet.</p>;
    return (
      <div className="table-responsive">
        <table className="dash-table">
          <thead>
            <tr className="text-muted-jt text-start">
              <th>Email</th>
              <th>Joined</th>
              <th>Last sign-in</th>
              <th>Status</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {users.data.results.map((u) => (
              <tr key={u.id}>
                <td>{u.email}</td>
                <td className="num">{formatDate(u.date_joined)}</td>
                <td className="num">{u.last_login ? formatDate(u.last_login) : "Never"}</td>
                <td>{u.is_active ? "Active" : "Deactivated"}</td>
                <td className="text-end">
                  <button
                    type="button"
                    className="btn btn-sm btn-outline-secondary"
                    aria-label={`${u.is_active ? "Deactivate" : "Reactivate"} ${u.email}`}
                    disabled={busy}
                    onClick={() => setToggling(u)}
                  >
                    {u.is_active ? "Deactivate" : "Reactivate"}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    );
  }

  return (
    <>
      <PageHeader title="Invites" />
      <section className="dash-card p-3 mb-3">
        <h2 className="h6">Invite someone</h2>
        <form onSubmit={add} className="d-flex flex-wrap gap-2 align-items-start">
          <FormField label="Email" name="invite_email" error={emailErrors}>
            <input id="invite_email" type="email" className="form-control" value={email} onChange={(e) => setEmail(e.target.value)} />
          </FormField>
          <button type="submit" className="btn btn-primary mt-4" disabled={busy || !email.trim()}>
            Add invite
          </button>
        </form>
      </section>
      <section className="dash-card p-3 mb-3">
        <h2 className="h6">Invites</h2>
        {inviteBody()}
      </section>
      <section className="dash-card p-3 mb-3">
        <h2 className="h6">Users</h2>
        {userBody()}
      </section>
      <ConfirmDialog
        show={revoking !== null}
        title="Revoke invite?"
        body={`Revoke the invite for ${revoking?.email ?? ""}?`}
        confirmLabel="Revoke"
        busy={busy}
        onConfirm={async () => {
          if (revoking) await run(() => api.del(`invite/${revoking.id}`));
          setRevoking(null);
        }}
        onCancel={() => setRevoking(null)}
      />
      <ConfirmDialog
        show={toggling !== null}
        title={toggling?.is_active ? "Deactivate user?" : "Reactivate user?"}
        body={
          toggling?.is_active
            ? `${toggling.email} will not be able to sign in until you reactivate them.`
            : `${toggling?.email ?? ""} will be able to sign in again.`
        }
        confirmLabel={toggling?.is_active ? "Deactivate" : "Reactivate"}
        danger={toggling?.is_active ?? false}
        busy={busy}
        onConfirm={async () => {
          if (toggling) await run(() => api.put(`user/${toggling.id}/active`, { is_active: !toggling.is_active }));
          setToggling(null);
        }}
        onCancel={() => setToggling(null)}
      />
    </>
  );
}
