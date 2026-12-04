import { useState } from "react";
import { Outlet } from "react-router";
import { Plus } from "lucide-react";
import { SetTitleContext } from "../useTitle";
import BottomTabs from "./BottomTabs";
import PhoneTopBar from "./PhoneTopBar";
import QuickAddModal from "./QuickAddModal";
import Sidebar from "./Sidebar";
import TopBar from "./TopBar";

// What pages get from `useOutletContext`.
export type LayoutOutletContext = { openQuickAdd: () => void };

// The frame around every signed-in page. Both the desktop and the phone navigation
// are rendered; CSS (app.scss) shows one of them depending on the screen width.
export default function Layout() {
  const [title, setTitle] = useState("");
  const [quickAddOpen, setQuickAddOpen] = useState(false);

  return (
    <SetTitleContext.Provider value={setTitle}>
      <div className="app-shell">
        <Sidebar />
        <div className="app-body">
          <TopBar onNew={() => setQuickAddOpen(true)} />
          <PhoneTopBar title={title} />
          <main className="app-main">
            <Outlet context={{ openQuickAdd: () => setQuickAddOpen(true) }} />
          </main>
        </div>
        <BottomTabs />
        <button
          type="button"
          className="fab"
          aria-label="Quick add application"
          onClick={() => setQuickAddOpen(true)}
        >
          <Plus size={24} aria-hidden="true" />
        </button>
        <QuickAddModal show={quickAddOpen} onClose={() => setQuickAddOpen(false)} />
      </div>
    </SetTitleContext.Provider>
  );
}
