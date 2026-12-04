import { NavLink } from "react-router";
import { Bell, Ellipsis, House, List, SquareKanban } from "lucide-react";
import OverdueBadge from "./OverdueBadge";

// Phone tab bar, fixed to the bottom (hidden at lg and up by CSS).
export default function BottomTabs() {
  return (
    <nav className="bottom-tabs" aria-label="Main tabs">
      <NavLink to="/" end>
        <House size={20} aria-hidden="true" />
        Home
      </NavLink>
      <NavLink to="/board">
        <SquareKanban size={20} aria-hidden="true" />
        Board
      </NavLink>
      <NavLink to="/applications">
        <List size={20} aria-hidden="true" />
        Apps
      </NavLink>
      <NavLink to="/reminders">
        <Bell size={20} aria-hidden="true" />
        Reminders
        <OverdueBadge />
      </NavLink>
      <NavLink to="/more">
        <Ellipsis size={20} aria-hidden="true" />
        More
      </NavLink>
    </nav>
  );
}
