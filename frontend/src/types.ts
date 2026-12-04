// Hand-written copies of what the API returns (see backend/applications/serializers).

export type Me = { id: number; email: string; name: string; is_staff: boolean; overdue_reminders: number };

export type Page<T> = { count: number; results: T[] };
export type Saved<T> = { message: string; data: T };

export type Application = {
  id: number;
  company: { id: number; name: string };
  role_title: string;
  job_url: string;
  source: string;
  date_applied: string | null;
  status: string;
  status_label: string;
  location: string;
  work_mode: string;
  salary_range: string;
  resume: { id: number; label: string } | null;
  priority: string;
  notes: string;
  contact_ids: number[];
  created_on: string;
  modified_on: string;
};

export type StatusChange = { id: number; from_status: string; to_status: string; changed_at: string };

export type Interview = {
  id: number;
  application_id: number;
  round_name: string;
  scheduled_at: string;
  mode: string;
  interviewers: string;
  questions: string;
  self_rating: number | null;
  outcome: string;
  notes: string;
};

export type Reminder = {
  id: number;
  application: { id: number; company_name: string; role_title: string } | null;
  title: string;
  due_at: string;
  done: boolean;
};

export type Contact = {
  id: number;
  name: string;
  role: string;
  company: { id: number; name: string } | null;
  email: string;
  phone: string;
  linkedin_url: string;
  notes: string;
};

export type ContactDetail = Contact & {
  applications: { id: number; company_name: string; role_title: string; status: string }[];
};

export type Offer = {
  id: number;
  application_id: number;
  fixed_ctc: string | null;
  variable: string | null;
  joining_bonus: string | null;
  esops_other: string;
  buyout: string;
  joining_date: string | null;
  location: string;
  benefits_notes: string;
  decision_deadline: string | null;
  total_ctc: string;
};

export type OfferCompareRow = Offer & {
  company_name: string;
  role_title: string;
  is_best: boolean;
  deadline_state: "soon" | "past" | "ok" | null;
};

export type ApplicationDetail = Application & {
  timeline: StatusChange[];
  interviews: Interview[];
  reminders: Reminder[];
  contacts: Contact[];
  offer: Offer | null;
};

export type HuntSettings = {
  hunt_start_date: string | null;
  resignation_date: string | null;
  notice_period_days: number;
  last_working_day_override: string | null;
};

export type Resume = { id: number; label: string; uploaded_on: string };

export type BoardCard = {
  id: number;
  company_name: string;
  role_title: string;
  source: string;
  priority: string;
  days_in_stage: number;
};
export type Board = { columns: { status: string; label: string; applications: BoardCard[] }[] };

export type StatusChanged = {
  message: string;
  data: Application;
  follow_up: { title: string; due_at: string } | null;
};

export type ApplicationCreated = { message: string; data: Application; offer_follow_up: boolean };

export type SearchRow = { type: "application" | "contact"; id: number; title: string; subtitle: string };

export type Dashboard = {
  greeting: string;
  today_label: string;
  follow_ups_due: number;
  countdown: {
    hunt_start: string | null;
    days_since_hunt: number | null;
    last_working_day: string | null;
    notice_state: "not_resigned" | "serving" | "served";
    days_remaining: number | null;
    working_days_remaining: number | null;
    progress_pct: number;
    total_days: number | null;
  };
  kpis: {
    active: number;
    applied_this_week: number;
    interviews_this_week: number;
    interviews_last_week: number;
    response_rate: number | null;
    response_rate_delta: number | null;
    offers: number;
    next_decision_days: number | null;
  };
  funnel: { status: string; label: string; count: number; avg_days: number | null }[];
  charts: {
    weekly: { week_start: string; applied: number; responses: number }[];
    callback: { source: string; label: string; rate: number | null; applied: number }[];
    breakdown: { key: string; label: string; count: number }[];
  };
  today: {
    kind: "overdue" | "reminder" | "interview" | "quiet";
    title: string;
    when_label: string;
    application_id: number | null;
  }[];
};

export type Invite = {
  id: number;
  email: string;
  invited_by: string | null;
  joined: boolean;
  created_on: string;
};

export type AdminUser = {
  id: number;
  email: string;
  is_active: boolean;
  date_joined: string;
  last_login: string | null;
};
