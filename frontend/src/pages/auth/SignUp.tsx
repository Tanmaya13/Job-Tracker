import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router";
import AuthLayout from "./AuthLayout";
import FormField from "../../components/FormField";
import { signup } from "../../auth";
import { ApiError } from "../../api";

export default function SignUp() {
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [saving, setSaving] = useState(false);
  const [errors, setErrors] = useState<Record<string, string[]>>({});

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (password !== confirm) {
      setErrors({ confirm: ["Passwords do not match."] });
      return;
    }
    setSaving(true);
    setErrors({});
    try {
      const result = await signup(email, password);
      const flows: { id: string; is_pending?: boolean }[] = result.data?.flows ?? [];
      if (flows.some((f) => f.id === "verify_email" && f.is_pending)) {
        navigate("/verify-email");
        return;
      }
      setErrors({ form: ["Sign up did not finish. Please try again."] });
    } catch (e) {
      if (e instanceof ApiError) {
        // Errors without a field (param) go under the form.
        setErrors(Object.keys(e.fieldErrors).length > 0 ? e.fieldErrors : { form: [e.message] });
      } else {
        setErrors({ form: ["Sign up failed. Please try again."] });
      }
    }
    setSaving(false);
  }

  return (
    <AuthLayout>
      <h1 className="h4 mb-1">Create your account</h1>
      <p className="text-muted-jt mb-3">Access is by invitation.</p>
      <form onSubmit={submit}>
        <FormField label="Email" name="email" error={errors.email}>
          <input
            id="email"
            type="email"
            className="form-control"
            autoComplete="username"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </FormField>
        <FormField label="Password" name="password" error={errors.password}>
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
          Create account
        </button>
      </form>
      <div className="mt-3" style={{ fontSize: 13 }}>
        <Link to="/sign-in">Already have an account? Sign in</Link>
      </div>
    </AuthLayout>
  );
}
