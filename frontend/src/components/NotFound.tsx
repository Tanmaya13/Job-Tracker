import { Link } from "react-router";
import { useTitle } from "../useTitle";

// Used for unknown URLs, staff-only pages and detail pages whose API call answers 404.
export default function NotFound() {
  useTitle("Page not found");
  return (
    <div className="p-5 text-center">
      <h1 className="h4">Page not found</h1>
      <p className="text-muted-jt">The page you are looking for does not exist.</p>
      <Link to="/" className="btn btn-primary">
        Go to dashboard
      </Link>
    </div>
  );
}
