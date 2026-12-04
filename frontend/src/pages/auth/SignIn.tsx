import { useEffect, useState, type FormEvent } from "react";
import { Link, Navigate, useNavigate, useSearchParams } from "react-router";
import AuthLayout from "./AuthLayout";
import FormField from "../../components/FormField";
import { useAuth } from "../../context/AuthContext";
import { getConfig, login, startGoogle } from "../../auth";
import { ApiError } from "../../api";

const GOOGLE_ERROR = "Google sign-in didn't work. If this is your first time here, ask the owner to invite your email.";

export default function SignIn() {
  const { me, refreshMe } = useAuth();
  const navigate = useNavigate();
  const [params] = useSearchParams();

  const [googleEnabled, setGoogleEnabled] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [needsVerify, setNeedsVerify] = useState(false);

  // Only a path on this site is allowed, so "next" cannot send the user elsewhere.
  const next = params.get("next") ?? "";
  const isLocalPath =
    next.startsWith("/") && !next.startsWith("//") && !next.includes("\\") && !next.startsWith("/sign-in");
  const nextPath = isLocalPath ? next : "/";

  useEffect(() => {
    getConfig()
      .then((config) => {
        const providers: { id: string }[] = config.data?.socialaccount?.providers ?? [];
        setGoogleEnabled(providers.some((p) => p.id === "google"));
      })
      .catch(() => setGoogleEnabled(false));
  }, []);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setSaving(true);
    setError("");
    setNeedsVerify(false);
    try {
      const result = await login(email, password);
      if (result.status === 200) {
        await refreshMe();
        navigate(nextPath);
        return;
      }
      const flows: { id: string; is_pending?: boolean }[] = result.data?.flows ?? [];
      if (flows.some((f) => f.id === "verify_email" && f.is_pending)) {
        setNeedsVerify(true);
      } else {
        setError("Sign in failed. Please try again.");
      }
    } catch (e) {
      // 409 means the session is already signed in (for example after a network blip), so just continue.
      if (e instanceof ApiError && e.status === 409) {
        await refreshMe();
        navigate(nextPath);
        return;
      }
      setError(e instanceof ApiError ? e.message : "Sign in failed. Please try again.");
    }
    setSaving(false);
  }

  if (me) return <Navigate to={nextPath} replace />;

  return (
    <AuthLayout>
      <h1 className="h4 mb-1">Sign in</h1>
      <p className="text-muted-jt mb-3">Welcome back. Continue to your tracker.</p>

      {params.has("error") && <div className="alert alert-danger" role="alert">{GOOGLE_ERROR}</div>}
      {needsVerify && <div className="alert alert-info">Check your inbox to verify your email, then sign in.</div>}

      {googleEnabled && (
        <>
          <button type="button" className="btn btn-outline-secondary w-100" onClick={() => startGoogle("login")}>
            Continue with Google
          </button>
          <div className="auth-or">or</div>
        </>
      )}

      <form onSubmit={submit}>
        <FormField label="Email" name="email">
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
        <FormField label="Password" name="password">
          <input
            id="password"
            type="password"
            className="form-control"
            autoComplete="current-password"
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
        </FormField>
        {error && <div className="text-danger mb-3" role="alert">{error}</div>}
        <button type="submit" className="btn btn-primary w-100" disabled={saving}>
          Sign in
        </button>
      </form>

      <div className="d-flex justify-content-between mt-3" style={{ fontSize: 13 }}>
        <Link to="/forgot-password">Forgot password?</Link>
        <Link to="/sign-up">New here? Create an account</Link>
      </div>
    </AuthLayout>
  );
}
