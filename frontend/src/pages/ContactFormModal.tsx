import { useRef, useState, type FormEvent } from "react";
import { Modal } from "react-bootstrap";
import { api, ApiError } from "../api";
import FormField from "../components/FormField";
import { GENERIC_ERROR } from "../constants";
import { CONTACT_ROLES } from "../status";
import type { Contact, Saved } from "../types";

type Props = {
  show: boolean;
  contact?: Contact; // given = edit (PUT), missing = create (POST)
  defaultCompany?: string; // pre-fills Company when creating
  onSaved: (contact: Contact) => void;
  onClose: () => void;
};

function startValues(contact: Contact | undefined, defaultCompany: string | undefined) {
  return {
    name: contact?.name ?? "",
    role: contact?.role ?? "other",
    company_name: contact ? (contact.company?.name ?? "") : (defaultCompany ?? ""),
    email: contact?.email ?? "",
    phone: contact?.phone ?? "",
    linkedin_url: contact?.linkedin_url ?? "",
    notes: contact?.notes ?? "",
  };
}

// The form lives in its own component so it starts fresh each time the modal opens.
function ContactForm({ contact, defaultCompany, onSaved, onClose }: Omit<Props, "show">) {
  const [values, setValues] = useState(startValues(contact, defaultCompany));
  const [saving, setSaving] = useState(false);
  const sending = useRef(false); // stops a double tap before the button shows as disabled
  const [message, setMessage] = useState("");
  const [fieldErrors, setFieldErrors] = useState<Record<string, string[]>>({});

  function bind(key: keyof typeof values) {
    return { value: values[key], onChange: (e: { target: { value: string } }) => setValues({ ...values, [key]: e.target.value }) };
  }
  const errorsFor = (field: string) => (Array.isArray(fieldErrors[field]) ? fieldErrors[field] : undefined);

  async function save(event: FormEvent) {
    event.preventDefault();
    if (sending.current) return;
    sending.current = true;
    setSaving(true);
    setMessage("");
    setFieldErrors({});
    const body = {
      ...values,
      name: values.name.trim(),
      company_name: values.company_name.trim(),
      email: values.email.trim(),
      phone: values.phone.trim(),
      linkedin_url: values.linkedin_url.trim(),
    };
    try {
      const result = contact
        ? await api.put<Saved<Contact>>(`contact/${contact.id}`, body)
        : await api.post<Saved<Contact>>("contact", body);
      onSaved(result.data);
    } catch (e) {
      if (e instanceof ApiError) {
        setMessage(e.message);
        setFieldErrors(e.fieldErrors);
      } else {
        setMessage(GENERIC_ERROR);
      }
      sending.current = false;
      setSaving(false);
    }
  }

  return (
    <form onSubmit={save} noValidate>
      <Modal.Body>
        {message && (
          <div className="alert alert-danger" role="alert">
            {message}
          </div>
        )}
        <FormField label="Name" name="contact_name" error={errorsFor("name")}>
          <input id="contact_name" className="form-control" required {...bind("name")} />
        </FormField>
        <FormField label="Role" name="contact_role" error={errorsFor("role")}>
          <select id="contact_role" className="form-select" {...bind("role")}>
            {Object.entries(CONTACT_ROLES).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </FormField>
        <FormField label="Company" name="contact_company" error={errorsFor("company_name")}>
          <input id="contact_company" className="form-control" {...bind("company_name")} />
        </FormField>
        <FormField label="Email" name="contact_email" error={errorsFor("email")}>
          <input id="contact_email" type="email" className="form-control" {...bind("email")} />
        </FormField>
        <FormField label="Phone" name="contact_phone" error={errorsFor("phone")}>
          <input id="contact_phone" className="form-control" {...bind("phone")} />
        </FormField>
        <FormField label="LinkedIn" name="contact_linkedin" error={errorsFor("linkedin_url")}>
          <input id="contact_linkedin" type="url" className="form-control" {...bind("linkedin_url")} />
        </FormField>
        <FormField label="Notes" name="contact_notes" error={errorsFor("notes")}>
          <textarea id="contact_notes" className="form-control" rows={3} {...bind("notes")} />
        </FormField>
      </Modal.Body>
      <Modal.Footer>
        <button type="button" className="btn btn-outline-secondary" onClick={onClose}>
          Cancel
        </button>
        <button type="submit" className="btn btn-primary" disabled={saving}>
          Save
        </button>
      </Modal.Footer>
    </form>
  );
}

// Create (no `contact`) or edit (with `contact`) a contact. Used on the application detail and the Contacts pages.
export default function ContactFormModal({ show, contact, defaultCompany, onSaved, onClose }: Props) {
  return (
    <Modal show={show} onHide={onClose} centered>
      <Modal.Header closeButton>
        <Modal.Title as="h2" className="h5">
          {contact ? "Edit contact" : "New contact"}
        </Modal.Title>
      </Modal.Header>
      <ContactForm contact={contact} defaultCompany={defaultCompany} onSaved={onSaved} onClose={onClose} />
    </Modal>
  );
}
