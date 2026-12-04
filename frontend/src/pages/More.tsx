import { Link } from "react-router";
import { BadgeIndianRupee, LogOut, Settings, ShieldCheck, User, Users } from "lucide-react";
import PageHeader from "../components/PageHeader";
import { useAuth } from "../context/AuthContext";
import { useTitle } from "../useTitle";

// Phone-only page for the links that don't fit in the tab bar.
export default function More() {
  useTitle("More");
  const { me, signOut } = useAuth();

  async function onSignOut() {
    // signOut clears the user even when the request fails, so a network error is safe to ignore.
    await signOut().catch(() => {});
  }

  return (
    <>
      <PageHeader title="More" />
      <div className="list-group">
        <Link to="/contacts" className="list-group-item list-group-item-action">
          <Users size={16} aria-hidden="true" /> Contacts
        </Link>
        <Link to="/offers" className="list-group-item list-group-item-action">
          <BadgeIndianRupee size={16} aria-hidden="true" /> Offers
        </Link>
        <Link to="/settings" className="list-group-item list-group-item-action">
          <Settings size={16} aria-hidden="true" /> Settings
        </Link>
        <Link to="/account" className="list-group-item list-group-item-action">
          <User size={16} aria-hidden="true" /> Account
        </Link>
        {me?.is_staff && (
          <Link to="/invites" className="list-group-item list-group-item-action">
            <ShieldCheck size={16} aria-hidden="true" /> Invites
          </Link>
        )}
        <button type="button" className="list-group-item list-group-item-action" onClick={onSignOut}>
          <LogOut size={16} aria-hidden="true" /> Sign out
        </button>
      </div>
    </>
  );
}
