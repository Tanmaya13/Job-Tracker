import { cloneElement, isValidElement, type ReactElement, type ReactNode } from "react";

type Described = { "aria-describedby"?: string };
type Props = { label: string; name: string; error?: string[]; children: ReactNode };

// The child input should use id={name} so the label points at it.
// When there is an error, the input is also linked to it (aria-describedby), so screen readers read it.
export default function FormField({ label, name, error, children }: Props) {
  const hasError = error !== undefined && error.length > 0;
  const errorId = `${name}-error`;
  const input = hasError && isValidElement(children) ? cloneElement(children as ReactElement<Described>, { "aria-describedby": errorId }) : children;

  return (
    <div className="mb-3">
      <label htmlFor={name} className="form-label">
        {label}
      </label>
      {input}
      {hasError && (
        <div id={errorId} className="invalid-feedback d-block" role="alert">
          {error[0]}
        </div>
      )}
    </div>
  );
}
