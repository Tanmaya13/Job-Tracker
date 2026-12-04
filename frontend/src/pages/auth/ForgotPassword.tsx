import { useState, type FormEvent } from "react";
import { Link } from "react-router";
import AuthLayout from "./AuthLayout";
import FormField from "../../components/FormField";
import { requestPasswordReset } from "../../auth";

export default function ForgotPassword() {
  const [email, setEmail] = useState("");
  const [saving, setSaving] = useState(false);
  const [sent, setSent] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setSaving(true);
    try {
      await requestPasswordReset(email);
    } catch {
      // Show the same message either way, so we never reveal whether the account exists.
    }
    setSent(true);
    setSaving(false);
  }

  return (
    <AuthLayout>
      <h1 className="h4 mb-3">Forgot password</h1>
      {sent ? (
        <p>If that email has an account, a reset link is on its way.</p>
      ) : (
        <form onSubmit={submit}>
          <FormField label="Email" name="email">
            <input
              id="email"
              type="email"
              className="form-control"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </FormField>
          <button type="submit" className="btn btn-primary w-100" disabled={saving}>
            Send reset link
          </button>
        </form>
      )}
      <div className="mt-3" style={{ fontSize: 13 }}>
        <Link to="/sign-in">Back to sign in</Link>
      </div>
    </AuthLayout>
  );
}
