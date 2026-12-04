import { useRef, useState, type FormEvent } from "react";
import { Modal } from "react-bootstrap";
import { Download } from "lucide-react";
import { api, ApiError, errorMessage } from "../api";
import { changePassword, disconnectProvider, listProviders, startGoogle } from "../auth";
import ConfirmDialog from "../components/ConfirmDialog";
import FormField from "../components/FormField";
import PageHeader from "../components/PageHeader";
import { GENERIC_ERROR } from "../constants";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { useLoad } from "../useLoad";
import { useTitle } from "../useTitle";

type Errors = Record<string, string[]>;
type Provider = { uid: string; display: string; provider: { id: string; name: string } };

function PasswordCard() {
  const { refreshMe } = useAuth();
  const { showToast } = useToast();
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [confirm, setConfirm] = useState("");
  const [errors, setErrors] = useState<Errors>({});
  const [saving, setSaving] = useState(false);
  const savingRef = useRef(false);

  async function save(event: FormEvent) {
    event.preventDefault();
    if (savingRef.current) return;
    if (next !== confirm) {
      setErrors({ confirm: ["The two passwords do not match."] });
      return;
    }
    savingRef.current = true;
    setSaving(true);
    setErrors({});
    try {
      const result = await changePassword(current, next);
      if (result.status !== 200) {
        // The session has ended: RequireAuth sends the user to sign-in.
        await refreshMe();
        savingRef.current = false;
        setSaving(false);
        return;
      }
      showToast("Password changed.", { kind: "success" });
      setCurrent("");
      setNext("");
      setConfirm("");
    } catch (e) {
      if (e instanceof ApiError) {
        setErrors(e.fieldErrors);
        // Show the message too when no field is named.
        if (Object.keys(e.fieldErrors).length === 0) showToast(e.message, { kind: "error" });
      } else {
        showToast(GENERIC_ERROR, { kind: "error" });
      }
    }
    savingRef.current = false;
    setSaving(false);
  }

  return (
    <section className="dash-card p-3 mb-3">
      <h2 className="h6">Password</h2>
      <form onSubmit={save}>
        <FormField label="Current password (leave blank if you only use Google)" name="current_password" error={errors.current_password}>
          <input
            id="current_password"
            type="password"
            autoComplete="current-password"
            className="form-control"
            value={current}
            onChange={(e) => setCurrent(e.target.value)}
          />
        </FormField>
        <FormField label="New password" name="new_password" error={errors.new_password}>
          <input
            id="new_password"
            type="password"
            autoComplete="new-password"
            className="form-control"
            value={next}
            onChange={(e) => setNext(e.target.value)}
          />
        </FormField>
        <FormField label="Confirm new password" name="confirm" error={errors.confirm}>
          <input
            id="confirm"
            type="password"
            autoComplete="new-password"
            className="form-control"
            value={confirm}
            onChange={(e) => setConfirm(e.target.value)}
          />
        </FormField>
        <button type="submit" className="btn btn-primary" disabled={saving}>
          Change password
        </button>
      </form>
    </section>
  );
}

function GoogleCard() {
  const { showToast } = useToast();
  const { refreshMe } = useAuth();
  const { data, error, reload } = useLoad(async () => {
    const result = await listProviders();
    if (result.status !== 200) {
      await refreshMe(); // the session has ended: RequireAuth sends the user to sign-in
      return [];
    }
    return result.data as Provider[];
  }, []);
  const [disconnecting, setDisconnecting] = useState<Provider | null>(null);
  const [busy, setBusy] = useState(false);
  const busyRef = useRef(false);

  async function disconnect() {
    if (!disconnecting || busyRef.current) return;
    busyRef.current = true;
    setBusy(true);
    try {
      const result = await disconnectProvider(disconnecting.provider.id, disconnecting.uid);
      if (result.status === 200) {
        showToast("Google account disconnected.", { kind: "success" });
        reload();
      } else {
        await refreshMe(); // the session has ended: RequireAuth sends the user to sign-in
      }
    } catch (e) {
      showToast(errorMessage(e),{ kind: "error" });
    }
    busyRef.current = false;
    setBusy(false);
    setDisconnecting(null);
  }

  return (
    <section className="dash-card p-3 mb-3">
      <h2 className="h6">Google</h2>
      {error && (
        <p>
          {error.message}{" "}
          <button type="button" className="btn btn-link p-0 align-baseline" onClick={reload}>
            Try again
          </button>
        </p>
      )}
      {data && data.length === 0 && <p className="text-muted-jt">No Google account connected.</p>}
      {data && (
        <ul className="list-unstyled">
          {data.map((p) => (
            <li key={p.uid} className="d-flex justify-content-between align-items-center py-1">
              <span>{p.display}</span>
              <button type="button" className="btn btn-sm btn-outline-danger" onClick={() => setDisconnecting(p)}>
                Disconnect
              </button>
            </li>
          ))}
        </ul>
      )}
      <button type="button" className="btn btn-outline-primary" onClick={() => startGoogle("connect")}>
        Connect Google
      </button>
      <ConfirmDialog
        show={disconnecting !== null}
        title="Disconnect Google?"
        body="You will no longer be able to sign in with this Google account."
        confirmLabel="Disconnect"
        busy={busy}
        onConfirm={disconnect}
        onCancel={() => setDisconnecting(null)}
      />
    </section>
  );
}

function DeleteAccount() {
  const { me, signOut } = useAuth();
  const { showToast } = useToast();
  const [open, setOpen] = useState(false);
  const [typed, setTyped] = useState("");
  const [busy, setBusy] = useState(false);
  const busyRef = useRef(false);

  const matches = typed.trim().toLowerCase() === (me?.email ?? "").trim().toLowerCase();

  function close() {
    if (busyRef.current) return; // cannot be dismissed while deleting
    setOpen(false);
    setTyped("");
  }

  async function remove() {
    if (!matches || busyRef.current) return;
    busyRef.current = true;
    setBusy(true);
    try {
      await api.post("account/delete", { confirm_email: typed.trim().toLowerCase() });
    } catch (e) {
      showToast(errorMessage(e),{ kind: "error" });
      busyRef.current = false;
      setBusy(false);
      return;
    }
    // The account is gone. signOut clears "me" so the user lands on a plain /sign-in.
    try {
      await signOut();
    } catch {
      // ignore: the session is already gone
    }
    showToast("Your account and data were deleted.", { kind: "success" });
  }

  return (
    <section className="dash-card p-3 mb-3 border-danger">
      <h2 className="h6 text-danger">Danger zone</h2>
      <p className="text-muted-jt">Deleting your account removes all your applications, contacts, reminders and resumes. This cannot be undone.</p>
      <button type="button" className="btn btn-danger" onClick={() => setOpen(true)}>
        Delete my account
      </button>
      <Modal show={open} onHide={close} centered>
        <Modal.Header closeButton>
          <Modal.Title as="h2" className="h5">
            Delete my account
          </Modal.Title>
        </Modal.Header>
        <Modal.Body>
          <FormField label="Type your email to confirm" name="confirm_email">
            <input id="confirm_email" className="form-control" value={typed} onChange={(e) => setTyped(e.target.value)} />
          </FormField>
          <p className="text-muted-jt mb-0">
            Type <strong>{me?.email}</strong> to delete your account and all your data.
          </p>
        </Modal.Body>
        <Modal.Footer>
          <button type="button" className="btn btn-outline-secondary" disabled={busy} onClick={close}>
            Cancel
          </button>
          <button type="button" className="btn btn-danger" disabled={!matches || busy} onClick={remove}>
            Delete account permanently
          </button>
        </Modal.Footer>
      </Modal>
    </section>
  );
}

export default function Account() {
  useTitle("Account");
  const { me } = useAuth();
  return (
    <>
      <PageHeader title="Account" />
      <section className="dash-card p-3 mb-3">
        <h2 className="h6">Profile</h2>
        <p className="mb-1">
          <span className="text-muted-jt">Email:</span> {me?.email}
        </p>
        <p className="mb-0">
          <span className="text-muted-jt">Name:</span> {me?.name || "Not set"}
        </p>
      </section>
      <PasswordCard />
      <GoogleCard />
      <section className="dash-card p-3 mb-3">
        <h2 className="h6">Your data</h2>
        <a href="/api/v1/account/export" download className="btn btn-outline-primary">
          <Download size={16} aria-hidden="true" /> Download my data
        </a>
      </section>
      <DeleteAccount />
    </>
  );
}
