import { Navigate, Outlet, useLocation } from "react-router";
import { useAuth } from "../context/AuthContext";

export default function RequireAuth() {
  const { me, loading, justSignedOut } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="d-flex justify-content-center align-items-center vh-100">
        <div className="spinner-border text-primary" role="status">
          <span className="visually-hidden">Loading</span>
        </div>
      </div>
    );
  }
  if (!me) {
    // After an explicit Sign out the user goes to plain /sign-in; otherwise they come back here after signing in.
    const next = justSignedOut ? "" : "?next=" + encodeURIComponent(location.pathname + location.search);
    return <Navigate to={"/sign-in" + next} replace />;
  }
  return <Outlet />;
}
