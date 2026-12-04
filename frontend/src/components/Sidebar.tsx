import { NavLink } from "react-router";
import { Bell, BadgeIndianRupee, LayoutDashboard, List, Settings, ShieldCheck, SquareKanban, Users } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import OverdueBadge from "./OverdueBadge";
import UserMenu from "./UserMenu";

const ICON = 16;

// Desktop navigation (hidden below the lg breakpoint by CSS).
export default function Sidebar() {
  const { me } = useAuth();

  return (
    <nav className="sidebar" aria-label="Main">
      <div className="sidebar-brand">
        <span className="logo-tile">JT</span>
        Jobs Tracker
      </div>

      <div className="sidebar-section">Track</div>
      <NavLink to="/" end className="sidebar-item">
        <LayoutDashboard size={ICON} aria-hidden="true" /> Dashboard
      </NavLink>
      <NavLink to="/board" className="sidebar-item">
        <SquareKanban size={ICON} aria-hidden="true" /> Board
      </NavLink>
      <NavLink to="/applications" className="sidebar-item">
        <List size={ICON} aria-hidden="true" /> Applications
      </NavLink>

      <div className="sidebar-section">People &amp; offers</div>
      <NavLink to="/contacts" className="sidebar-item">
        <Users size={ICON} aria-hidden="true" /> Contacts
      </NavLink>
      <NavLink to="/offers" className="sidebar-item">
        <BadgeIndianRupee size={ICON} aria-hidden="true" /> Offers
      </NavLink>
      <NavLink to="/reminders" className="sidebar-item">
        <Bell size={ICON} aria-hidden="true" /> Reminders <OverdueBadge />
      </NavLink>

      <div className="sidebar-section">More</div>
      <NavLink to="/settings" className="sidebar-item">
        <Settings size={ICON} aria-hidden="true" /> Settings
      </NavLink>
      {me?.is_staff && (
        <NavLink to="/invites" className="sidebar-item">
          <ShieldCheck size={ICON} aria-hidden="true" /> Invites
        </NavLink>
      )}

      <div className="sidebar-user">
        <UserMenu showName />
      </div>
    </nav>
  );
}
