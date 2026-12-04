import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ToastProvider, useToast } from "./ToastContext";

function Demo({ onClick }: { onClick: () => void }) {
  const { showToast } = useToast();
  return <button onClick={() => showToast("Saved a thing", { action: { label: "Undo", onClick } })}>Show</button>;
}

function Quick() {
  const { showToast } = useToast();
  return <button onClick={() => showToast("Gone soon", { durationMs: 50 })}>Show</button>;
}

describe("ToastContext", () => {
  it("action_button_runs_callback_and_closes", async () => {
    const onClick = vi.fn();
    render(
      <ToastProvider>
        <Demo onClick={onClick} />
      </ToastProvider>,
    );
    await userEvent.click(screen.getByRole("button", { name: "Show" }));
    expect(screen.getByText("Saved a thing")).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Undo" }));
    expect(onClick).toHaveBeenCalledTimes(1);
    expect(screen.queryByText("Saved a thing")).not.toBeInTheDocument();
  });

  it("disappears_by_itself_after_the_duration", async () => {
    render(
      <ToastProvider>
        <Quick />
      </ToastProvider>,
    );
    await userEvent.click(screen.getByRole("button", { name: "Show" }));
    expect(screen.getByText("Gone soon")).toBeInTheDocument();
    await vi.waitFor(() => expect(screen.queryByText("Gone soon")).not.toBeInTheDocument());
  });
});
