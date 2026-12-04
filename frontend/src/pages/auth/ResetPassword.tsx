import { useState, type FormEvent } from "react";
import { Link, useParams } from "react-router";
import AuthLayout from "./AuthLayout";
import FormField from "../../components/FormField";
import { resetPassword } from "../../auth";
import { ApiError } from "../../api";

export default function ResetPassword() {
  const { key = "" } = useParams();
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [saving, setSaving] = useState(false);
  const [errors, setErrors] = useState<Record<string, string[]>>({});
  const [done, setDone] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (password !== confirm) {
      setErrors({ confirm: ["Passwords do not match."] });
      return;
    }
    setSaving(true);
    setErrors({});
    try {
      await resetPassword(key, password);
      setDone(true);
    } catch (e) {
      if (e instanceof ApiError) {
        // Errors for fields this page does not draw (such as an expired link) go under the form.
        setErrors(e.fieldErrors.password ? e.fieldErrors : { form: [e.message] });
      } else {
        setErrors({ form: ["Could not change the password. Please try again."] });
      }
    }
    setSaving(false);
  }

  return (
    <AuthLayout>
      <h1 className="h4 mb-3">Choose a new password</h1>
      {done ? (
        <>
          <p>Password changed. Sign in with your new password.</p>
          <Link to="/sign-in" className="btn btn-primary">
            Sign in
          </Link>
        </>
      ) : (
        <form onSubmit={submit}>
          <FormField label="New password" name="password" error={errors.password}>
            <input
              id="password"
              type="password"
              className="form-control"
              autoComplete="new-password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </FormField>
          <FormField label="Confirm password" name="confirm" error={errors.confirm}>
            <input
              id="confirm"
              type="password"
              className="form-control"
              autoComplete="new-password"
              required
              value={confirm}
              onChange={(e) => setConfirm(e.target.value)}
            />
          </FormField>
          {errors.form && <div className="text-danger mb-3" role="alert">{errors.form[0]}</div>}
          <button type="submit" className="btn btn-primary w-100" disabled={saving}>
            Change password
          </button>
        </form>
      )}
    </AuthLayout>
  );
}
