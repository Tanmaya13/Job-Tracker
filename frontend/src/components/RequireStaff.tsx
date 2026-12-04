import { Outlet } from "react-router";
import { useAuth } from "../context/AuthContext";
import NotFound from "./NotFound";

// Shows the 404 page (not "forbidden") so the page's existence doesn't leak.
export default function RequireStaff() {
  const { me } = useAuth();
  return me?.is_staff ? <Outlet /> : <NotFound />;
}
