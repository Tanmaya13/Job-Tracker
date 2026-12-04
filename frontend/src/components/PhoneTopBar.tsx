import { useState } from "react";
import { Search, X } from "lucide-react";
import GlobalSearch from "./GlobalSearch";
import UserMenu from "./UserMenu";

// Phone top bar (hidden at lg and up by CSS). The search icon turns the bar into a full-width search box.
export default function PhoneTopBar({ title }: { title: string }) {
  const [searching, setSearching] = useState(false);

  if (searching) {
    return (
      <header className="phone-topbar">
        <div className="flex-grow-1">
          <GlobalSearch autoFocus onDone={() => setSearching(false)} />
        </div>
        <button type="button" className="icon-btn" aria-label="Close search" onClick={() => setSearching(false)}>
          <X size={16} aria-hidden="true" />
        </button>
      </header>
    );
  }

  return (
    <header className="phone-topbar">
      <span className="logo-tile">JT</span>
      <span className="phone-title">{title}</span>
      <button type="button" className="icon-btn" aria-label="Open search" onClick={() => setSearching(true)}>
        <Search size={16} aria-hidden="true" />
      </button>
      <UserMenu drop="down" />
    </header>
  );
}
