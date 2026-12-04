import { Dropdown } from "react-bootstrap";
import { Link } from "react-router";
import { useAuth } from "../context/AuthContext";

// "Asha Rao" -> "AR"; one word -> its first two letters.
function initialsOf(name: string): string {
  const words = name.trim().split(/\s+/);
  if (words.length === 1) return words[0].slice(0, 2).toUpperCase();
  return (words[0][0] + words[words.length - 1][0]).toUpperCase();
}

// Avatar button with Account and Sign out. Used by the sidebar and the phone top bar.
export default function UserMenu({ showName = false, drop = "up" }: { showName?: boolean; drop?: "up" | "down" }) {
  const { me, signOut } = useAuth();
  const name = me?.name || me?.email || "";
  const initials = initialsOf(name);

  async function onSignOut() {
    // signOut clears the user even when the request fails, so a network error is safe to ignore.
    await signOut().catch(() => {});
  }

  return (
    <Dropdown drop={drop}>
      <Dropdown.Toggle as="button" type="button" className="user-toggle" aria-label="Account menu">
        <span className="avatar">{initials}</span>
        {showName && <span className="user-name">{name}</span>}
      </Dropdown.Toggle>
      <Dropdown.Menu>
        <Dropdown.Item as={Link} to="/account">
          Account
        </Dropdown.Item>
        <Dropdown.Item as="button" type="button" onClick={onSignOut}>
          Sign out
        </Dropdown.Item>
      </Dropdown.Menu>
    </Dropdown>
  );
}
