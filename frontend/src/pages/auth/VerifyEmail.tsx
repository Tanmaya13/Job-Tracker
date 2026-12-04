import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router";
import AuthLayout from "./AuthLayout";
import { useAuth } from "../../context/AuthContext";
import { verifyEmail } from "../../auth";

// "/verify-email" (no key) is the "check your inbox" page after sign-up.
// "/verify-email/:key" is the link from the email.
export default function VerifyEmail() {
  const { key } = useParams();
  const { refreshMe } = useAuth();
  const navigate = useNavigate();
  const [state, setState] = useState<"working" | "verified" | "invalid">("working");
  const started = useRef(false);

  useEffect(() => {
    // A key can be used only once, so guard against React running this effect twice.
    if (!key || started.current) return;
    started.current = true;
    verifyEmail(key)
      .then(async (result) => {
        if (result.meta?.is_authenticated) {
          await refreshMe();
          navigate("/");
        } else {
          setState("verified");
        }
      })
      .catch(() => setState("invalid"));
  }, [key, refreshMe, navigate]);

  let content;
  if (!key) {
    content = (
      <>
        <h1 className="h4 mb-2">Check your inbox</h1>
        <p>We sent you a link to verify your email. Open it, then sign in.</p>
      </>
    );
  } else if (state === "working") {
    content = <p>Verifying your email...</p>;
  } else if (state === "verified") {
    content = (
      <>
        <p>Email verified. You can sign in now.</p>
        <Link to="/sign-in" className="btn btn-primary">
          Sign in
        </Link>
      </>
    );
  } else {
    content = (
      <>
        <p>This link is invalid or has expired.</p>
        <Link to="/sign-in">Back to sign in</Link>
      </>
    );
  }

  return <AuthLayout>{content}</AuthLayout>;
}
