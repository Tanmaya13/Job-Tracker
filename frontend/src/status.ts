// Values and labels copy backend/applications/status.py and models.py.

export const STATUSES = [
  { value: "wishlist", label: "Wishlist" },
  { value: "applied", label: "Applied" },
  { value: "screening", label: "Screening" },
  { value: "technical", label: "Technical" },
  { value: "hr_final", label: "HR / Final" },
  { value: "offer", label: "Offer" },
  { value: "accepted", label: "Accepted" },
  { value: "rejected", label: "Rejected" },
  { value: "withdrawn", label: "Withdrawn" },
  { value: "ghosted", label: "Ghosted" },
];

// The happy path, wishlist to accepted.
export const PIPELINE = STATUSES.slice(0, 7).map((s) => s.value);

// The board has one column per status from wishlist to offer.
export const BOARD_COLUMNS = STATUSES.slice(0, 6).map((s) => s.value);

const COLORS: Record<string, { bg: string; fg: string }> = {
  wishlist: { bg: "#F3F4F6", fg: "#4B5160" },
  applied: { bg: "#EEF2FB", fg: "#3559A8" },
  screening: { bg: "#E6F4F8", fg: "#0E6A8A" },
  technical: { bg: "#F6EEF7", fg: "#705574" },
  hr_final: { bg: "#FFF4E5", fg: "#9A5B00" },
  offer: { bg: "#E3F5EA", fg: "#2E7D4F" },
  accepted: { bg: "#2E7D4F", fg: "#FFFFFF" },
  rejected: { bg: "#FDECEC", fg: "#BA1A1A" },
  withdrawn: { bg: "#F3F4F6", fg: "#4B5160" },
  ghosted: { bg: "#EDEDF0", fg: "#4B5160" },
};

export function statusColors(value: string): { bg: string; fg: string } {
  return COLORS[value] ?? COLORS.wishlist;
}

export const SOURCES: Record<string, string> = {
  linkedin: "LinkedIn",
  naukri: "Naukri",
  referral: "Referral",
  careers_page: "Careers page",
  recruiter: "Recruiter",
  other: "Other",
};

export const PRIORITIES: Record<string, string> = { low: "Low", med: "Medium", high: "High" };

export const WORK_MODES: Record<string, string> = { onsite: "Onsite", hybrid: "Hybrid", remote: "Remote" };

export const CONTACT_ROLES: Record<string, string> = {
  recruiter: "Recruiter",
  referrer: "Referrer",
  hiring_manager: "Hiring manager",
  other: "Other",
};

export const INTERVIEW_MODES: Record<string, string> = { phone: "Phone", video: "Video", onsite: "Onsite" };

export const OUTCOMES: Record<string, string> = { pending: "Pending", passed: "Passed", failed: "Failed" };

export const BUYOUTS: Record<string, string> = { yes: "Yes", no: "No", partial: "Partial" };
