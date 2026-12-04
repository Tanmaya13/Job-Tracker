import type { NavigateFunction } from "react-router";
import { api, errorMessage } from "./api";
import type { ShowToast } from "./context/ToastContext";
import { followUpDueAt } from "./format";
import type { ApplicationCreated } from "./types";

type FollowUp = { applicationId: number; title: string; dueAt: string };

// Shows "Add follow-up reminder in 10 days?". If the user presses Add, the reminder is created.
// Pages pass `onAdded` to refresh their data (and the overdue badge).
export function offerFollowUp(showToast: ShowToast, followUp: FollowUp, onAdded?: () => void) {
  async function addReminder() {
    try {
      await api.post("reminder", {
        application_id: followUp.applicationId,
        title: followUp.title,
        due_at: followUp.dueAt,
      });
      showToast("Reminder added", { kind: "success" });
      onAdded?.();
    } catch (e) {
      showToast(errorMessage(e), { kind: "error" });
    }
  }
  showToast("Add follow-up reminder in 10 days?", { action: { label: "Add", onClick: addReminder } });
}

// After a new application is created: offer the follow-up if the server says so.
// When the user presses Add, refresh the overdue badge, and reload the application page if they are still on it.
export function offerFollowUpAfterCreate(
  showToast: ShowToast,
  navigate: NavigateFunction,
  refreshMe: () => Promise<void>,
  created: ApplicationCreated,
) {
  if (!created.offer_follow_up) return;
  const path = `/applications/${created.data.id}`;
  offerFollowUp(
    showToast,
    {
      applicationId: created.data.id,
      title: "Follow up · " + created.data.company.name,
      dueAt: followUpDueAt(),
    },
    () => {
      refreshMe().catch(() => {});
      // Going to the same page again makes it reload and show the new reminder.
      if (window.location.pathname === path) navigate(path, { replace: true });
    },
  );
}
