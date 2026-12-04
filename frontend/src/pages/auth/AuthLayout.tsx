import type { ReactNode } from "react";
import { Check, Lock } from "lucide-react";

const FEATURES = [
  { icon: Check, text: "Pipeline board and reminders" },
  { icon: Check, text: "Response and callback rates" },
  { icon: Lock, text: "Your data is private to you" },
];

// Split screen. Below the lg breakpoint the left side shrinks to a dark header
// (brand and heading only); the story text is hidden by CSS.
export default function AuthLayout({ children }: { children: ReactNode }) {
  return (
    <div className="auth-page">
      <div className="auth-left">
        <div className="d-flex align-items-center gap-2 fw-semibold">
          <span className="logo-tile">JT</span>
          Jobs Tracker
        </div>
        <h2 className="auth-heading">Run your job switch like a project.</h2>
        <div className="auth-story">
          <p style={{ color: "#B6BFD6", fontSize: 13 }} className="mb-3">
            Every application, interview and follow-up in one place, with your notice period counting down beside it.
          </p>
          {FEATURES.map(({ icon: Icon, text }) => (
            <div key={text} className="d-flex align-items-center gap-2 mb-2" style={{ fontSize: 13 }}>
              <Icon size={16} color="#8FA7DD" aria-hidden="true" />
              {text}
            </div>
          ))}
        </div>
      </div>
      <div className="auth-right">
        <div className="auth-form">{children}</div>
      </div>
    </div>
  );
}
