import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from "react";

export type ToastOptions = {
  kind?: "success" | "error" | "info";
  action?: { label: string; onClick: () => void };
  durationMs?: number;
};
export type ShowToast = (message: string, options?: ToastOptions) => void;

type ToastItem = { id: number; message: string; options: ToastOptions };

const ToastContext = createContext<{ showToast: ShowToast } | null>(null);

export function useToast() {
  const value = useContext(ToastContext);
  if (!value) throw new Error("useToast must be used inside ToastProvider");
  return value;
}

// One toast. It closes itself after a few seconds (longer when it has a button).
function ToastView({ toast, onClose }: { toast: ToastItem; onClose: (id: number) => void }) {
  const { message, options } = toast;
  const durationMs = options.durationMs ?? (options.action ? 8000 : 4000);

  useEffect(() => {
    const timer = setTimeout(() => onClose(toast.id), durationMs);
    return () => clearTimeout(timer);
  }, [toast.id, durationMs, onClose]);

  const kind = options.kind ?? "info";
  const colour = kind === "error" ? "text-bg-danger" : kind === "success" ? "text-bg-success" : "text-bg-dark";

  return (
    <div className={`toast show align-items-center border-0 ${colour}`} role={kind === "error" ? "alert" : "status"}>
      <div className="d-flex align-items-center">
        <div className="toast-body flex-grow-1">{message}</div>
        {options.action && (
          <button
            type="button"
            className="btn btn-sm btn-light me-2"
            onClick={() => {
              options.action?.onClick();
              onClose(toast.id);
            }}
          >
            {options.action.label}
          </button>
        )}
        <button
          type="button"
          className="btn-close btn-close-white me-2"
          aria-label="Dismiss"
          onClick={() => onClose(toast.id)}
        />
      </div>
    </div>
  );
}

// Wraps the app. Also draws the toast area, bottom-centre (above the tab bar on phones, see app.scss).
export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<ToastItem[]>([]);
  const nextId = useRef(1);

  const close = useCallback((id: number) => {
    setToasts((list) => list.filter((t) => t.id !== id));
  }, []);

  const showToast = useCallback<ShowToast>((message, options = {}) => {
    const id = nextId.current++;
    setToasts((list) => [...list, { id, message, options }]);
  }, []);

  return (
    <ToastContext.Provider value={{ showToast }}>
      {children}
      <div className="toast-area">
        {toasts.map((t) => (
          <ToastView key={t.id} toast={t} onClose={close} />
        ))}
      </div>
    </ToastContext.Provider>
  );
}
